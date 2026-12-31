"""Bounded local OAuth transport fallback for user-authorized T3 work.

Good: discover models; launch one requested task; watch its exact run.
Bad: bypass a denied native tool, replay an uncertain launch, or print tokens.
Run with uv --no-project, mcp<2, pyyaml, and jsonschema.
"""
import argparse
import asyncio
from datetime import datetime, timedelta, timezone
import ipaddress
import json
import os
from pathlib import Path
import sys
import time
import math
from urllib.parse import urlsplit
import uuid

import jsonschema
import yaml
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

ALLOWED = {
    "orchestrator_capabilities", "t3_environment_read", "t3_project_list",
    "t3_project_read", "t3_thread_launch", "t3_thread_list", "t3_thread_read",
    "t3_thread_search", "t3_thread_wait", "t3_thread_send", "t3_thread_interrupt",
    "t3_worktree_list", "t3_thread_configuration", "t3_thread_transfers",
}
TERMINAL = {"completed", "failed", "cancelled", "interrupted", "rolled_back"}
SECRET_KEYS = {"access_token", "refresh_token", "client_secret", "authorization", "password", "secret", "secretref"}


def validate_url(url):
    """Good: local configured T3 URL. Bad: sending stored OAuth to another host."""
    p = urlsplit(url)
    if p.scheme not in {"http", "https"} or p.username or p.password or p.query or p.fragment:
        raise ValueError("Use a plain local HTTP(S) MCP URL without credentials/query")
    host = p.hostname or ""
    if host != "localhost":
        try:
            loopback = ipaddress.ip_address(host).is_loopback
        except ValueError:
            loopback = False
        if not loopback:
            raise ValueError("Fallback is loopback-only; use native Hermes MCP for remote T3")
    return url


def validate_token_binding(url, tokens, token_mtime, now=None):
    """Fail closed on issuer changes or expiry; never refresh/rebind tokens here."""
    def origin(value):
        p = urlsplit(value)
        return p.scheme, p.hostname, p.port or (443 if p.scheme == "https" else 80)
    issuer = tokens.get("hermes_issuer")
    if not isinstance(issuer, str) or origin(issuer) != origin(url):
        raise ValueError("OAuth issuer binding is missing or differs from the configured local origin; use Hermes login")
    expiry = tokens.get("expires_at")
    if expiry is None and tokens.get("expires_in") is not None:
        expiry = token_mtime + float(tokens["expires_in"])
    if expiry is None or isinstance(expiry, bool) or not math.isfinite(float(expiry)):
        raise ValueError("OAuth expiry is missing or invalid; use native Hermes OAuth")
    if float(expiry) <= (time.time() if now is None else now):
        raise ValueError("Saved OAuth token expired; run hermes mcp test to refresh or hermes mcp login")


def unpack_result(result):
    """Prefer structuredContent; preserve every fallback text block."""
    if result.structuredContent is not None:
        return result.structuredContent
    blocks = [c.text for c in result.content if getattr(c, "type", None) == "text"]
    try:
        parsed = [json.loads(b) for b in blocks]
    except ValueError:
        return {"text": blocks}
    return parsed[0] if len(parsed) == 1 else parsed


def validate_call(tool, args, allow_write):
    """Good: schema-valid scoped call. Bad: implicit write or unspecified launch mode."""
    if tool.name not in ALLOWED:
        raise ValueError("Tool is outside this fallback's scope")
    jsonschema.validate(args, tool.inputSchema)
    read_only = bool(tool.annotations and tool.annotations.readOnlyHint is True)
    if not read_only and not allow_write:
        raise ValueError("This tool is write-capable; task authorization and --allow-write are required")
    if tool.name == "t3_thread_launch":
        if not args.get("runtimeMode") or not args.get("interactionMode"):
            raise ValueError("Launch modes must be explicit")
        selection = args.get("modelSelection") or {}
        if not selection.get("instanceId") or not selection.get("model"):
            raise ValueError("Select an explicit live provider instance and model")
        if bool(args.get("scratch")) == bool(args.get("projectId")):
            raise ValueError("Select exactly one of scratch or projectId")
        if args.get("scratch") and args.get("workspaceStrategy"):
            raise ValueError("Scratch and workspaceStrategy cannot be combined")
        if args.get("projectId") and not args.get("workspaceStrategy"):
            raise ValueError("Project launches require an explicit workspaceStrategy")
        if not isinstance(args.get("message"), str) or not args["message"].strip():
            raise ValueError("This delegation helper requires a self-contained task message")
    if tool.name in {"t3_thread_send", "t3_thread_interrupt"} and not args.get("clientRequestId"):
        raise ValueError("Send/interrupt require a stable clientRequestId")
    if tool.name == "t3_thread_send" and not args.get("mode"):
        raise ValueError("Send mode must be explicit")
    if tool.name == "t3_thread_interrupt" and not args.get("runId"):
        raise ValueError("Interrupt must pin the intended runId")


class MonitoringInterrupted(RuntimeError):
    """Monitoring stopped, not the T3 task. Resume pinned IDs after recovery."""


class LocalT3:
    def __init__(self, session, tools, ledger, token, token_check=None):
        self.session, self.tools, self.ledger, self.token = session, tools, ledger, token
        self.token_check = token_check

    def scrub(self, value):
        if isinstance(value, dict):
            return {k: ("[REDACTED]" if k.lower() in SECRET_KEYS else self.scrub(v)) for k, v in value.items()}
        if isinstance(value, list):
            return [self.scrub(v) for v in value]
        if isinstance(value, str):
            return value.replace(self.token, "[REDACTED]")
        return value

    def record(self, value):
        self.ledger.parent.mkdir(parents=True, exist_ok=True)
        flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND
        fd = os.open(self.ledger, flags, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as f:
            f.write(json.dumps(self.scrub(value), ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())

    async def call(self, name, args, allow_write=False):
        if self.token_check is not None:
            self.token_check()
        tool = self.tools.get(name)
        if tool is None:
            raise ValueError("Requested tool was not discovered live")
        validate_call(tool, args, allow_write)
        operation = str(uuid.uuid4())
        self.record({"at": datetime.now(timezone.utc).isoformat(), "phase": "dispatch", "operationId": operation, "tool": name, "args": args})
        try:
            result = await self.session.call_tool(name, args)
        except Exception as e:
            self.record({"phase": "outcome_uncertain", "operationId": operation, "tool": name, "exceptionType": type(e).__name__})
            raise RuntimeError("Transport failed after dispatch; inspect ledger/target before retrying") from None
        output = {"tool": name, "isError": result.isError, "data": unpack_result(result)}
        self.record({"phase": "response", "operationId": operation, **output})
        if result.isError:
            raise RuntimeError(json.dumps(self.scrub(output), ensure_ascii=False))
        return output

    async def watch(self, thread_id, run_id, seconds, rounds, allow_write):
        """Good: bounded pinned-run monitoring. Bad: interpreting exit 0 as child verification."""
        try:
            return await self._watch(thread_id, run_id, seconds, rounds, allow_write)
        except Exception as e:
            reason = str(e) if isinstance(e, (ValueError, RuntimeError)) else type(e).__name__
            raise MonitoringInterrupted(
                f"Monitoring stopped: {reason}. No T3 cancellation was requested; "
                f"task status is unverified. Recover authorization/transport, then resume "
                f"threadId={thread_id} runId={run_id}; do not relaunch."
            ) from None

    async def _watch(self, thread_id, run_id, seconds, rounds, allow_write):
        if not allow_write:
            raise ValueError("Reading result delivery can acknowledge it; watch needs --allow-write")
        wait = None
        for _ in range(rounds):
            wait = (await self.call("t3_thread_wait", {"threadId": thread_id, "runId": run_id, "timeoutMs": seconds * 1000}, allow_write))["data"]
            if not wait.get("timedOut"):
                break
        items, after = {}, None
        thread = None
        while True:
            args = {"threadId": thread_id, "view": "messages", "limit": 100, "maxCharsPerItem": 12000}
            if after is not None:
                args["afterPosition"] = after
            data = (await self.call("t3_thread_read", args, True))["data"]
            thread = data["thread"]
            for item in data["items"]:
                items[item["itemId"]] = item
            if not data["hasMore"]:
                break
            if data["nextPosition"] == after:
                raise RuntimeError("Thread pagination did not advance")
            after = data["nextPosition"]
        replies = [i for i in items.values() if i["type"] == "assistant_message" and i.get("runId") == run_id]
        final = replies[-1] if replies else None
        if final and final.get("textTruncated"):
            parts = [final.get("text") or ""]
            offset = final.get("nextTextOffset")
            while offset is not None:
                page = (await self.call("t3_thread_read", {"threadId": thread_id, "itemId": final["itemId"], "textOffset": offset, "maxCharsPerItem": 12000}, True))["data"]
                if len(page.get("items", [])) != 1 or page["items"][0]["itemId"] != final["itemId"]:
                    raise RuntimeError("Unexpected item recovery shape")
                part = page["items"][0]
                parts.append(part.get("text") or "")
                nxt = part.get("nextTextOffset")
                if nxt == offset:
                    raise RuntimeError("Text recovery did not advance")
                offset = nxt
            final = dict(final, text="".join(parts), textTruncated=False, nextTextOffset=None)
        output = {"thread": thread, "wait": wait, "finalAssistant": final, "nestedWorkVerified": False}
        # A terminal top-level run is not proof that every child has finished.
        return output, 0 if wait and wait["status"] == "completed" and not wait["timedOut"] else 2


async def run(args):
    home = Path(os.environ.get("HERMES_HOME", str(Path.home() / ".hermes"))).expanduser()
    config = yaml.safe_load((home / "config.yaml").read_text())
    server = config.get("mcp_servers", {}).get(args.server)
    if not server or server.get("enabled", True) is False or server.get("auth") != "oauth":
        raise ValueError("Enabled OAuth T3 server must already be configured")
    url = validate_url(server.get("url", ""))
    token_file = home / "mcp-tokens" / (args.server + ".json")
    if not token_file.is_file():
        raise ValueError("No saved OAuth token; complete hermes mcp login first")
    tokens = json.loads(token_file.read_text())
    validate_token_binding(url, tokens, token_file.stat().st_mtime)
    token = tokens["access_token"]
    if not isinstance(token, str) or not token:
        raise ValueError("Saved OAuth token is invalid")
    async with streamablehttp_client(url, headers={"Authorization": "Bearer " + token}) as streams:
        async with ClientSession(streams[0], streams[1], read_timeout_seconds=timedelta(seconds=930)) as session:
            await session.initialize()
            tools, cursor = {}, None
            while True:
                page = await session.list_tools(cursor=cursor)
                for tool in page.tools:
                    if tool.name in tools:
                        raise ValueError("Duplicate live tool name")
                    tools[tool.name] = tool
                if not page.nextCursor:
                    break
                if page.nextCursor == cursor:
                    raise ValueError("Tool pagination did not advance")
                cursor = page.nextCursor
            client = LocalT3(
                session, tools, home / "t3-delegation/operations.jsonl", token,
                token_check=lambda: validate_token_binding(url, tokens, token_file.stat().st_mtime),
            )
            if args.action == "call":
                if args.args_file:
                    payload = json.loads(Path(args.args_file).read_text())
                else:
                    payload = json.loads(args.payload)
                output = await client.call(args.tool, payload, args.allow_write)
                code = 0
            else:
                output, code = await client.watch(args.thread_id, args.run_id, args.wait_seconds, args.max_waits, args.allow_write)
            print(json.dumps(client.scrub(output), ensure_ascii=False, indent=2))
            return code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", default="t3_code")
    commands = parser.add_subparsers(dest="action", required=True)
    call = commands.add_parser("call")
    call.add_argument("tool", choices=sorted(ALLOWED))
    call.add_argument("payload", nargs="?", default="{}")
    call.add_argument("--args-file")
    call.add_argument("--allow-write", action="store_true")
    watch = commands.add_parser("watch")
    watch.add_argument("--thread-id", required=True)
    watch.add_argument("--run-id", required=True)
    watch.add_argument("--allow-write", action="store_true")
    watch.add_argument("--wait-seconds", type=int, default=240, choices=range(1, 901), metavar="1..900")
    watch.add_argument("--max-waits", type=int, default=12, choices=range(1, 49), metavar="1..48")
    args = parser.parse_args()
    if not args.server or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-" for c in args.server):
        parser.error("Unsafe server name")
    try:
        return asyncio.run(run(args))
    except Exception as e:
        # Never dump HTTP headers, token files, or unfiltered SDK tracebacks.
        message = str(e) if isinstance(e, (ValueError, RuntimeError)) else "Check local OAuth authorization/transport; no operation was retried"
        print(json.dumps({"errorType": type(e).__name__, "message": message}, ensure_ascii=False), file=sys.stderr)
        return 3 if isinstance(e, MonitoringInterrupted) else 1


if __name__ == "__main__":
    raise SystemExit(main())
