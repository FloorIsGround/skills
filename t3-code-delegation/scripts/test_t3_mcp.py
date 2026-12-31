"""Offline tests for the transport fallback; not a substitute for live T3 verification."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock
import t3_mcp


def tool(name="t3_environment_read", read_only=True):
    return SimpleNamespace(name=name, annotations=SimpleNamespace(readOnlyHint=read_only), inputSchema={"type":"object"})


class FallbackTests(unittest.TestCase):
    def test_loopback_only(self):
        self.assertEqual(t3_mcp.validate_url("http://127.0.0.1:3773/mcp"), "http://127.0.0.1:3773/mcp")
        for url in ["http://example.com/mcp", "http://user:password@localhost/mcp", "file:///x", "http://localhost/mcp?token=x"]:
            with self.assertRaises(ValueError):
                t3_mcp.validate_url(url)

    def test_issuer_and_expiry_binding(self):
        url = "http://127.0.0.1:3773/mcp"
        tokens = {"hermes_issuer":"http://127.0.0.1:3773", "expires_at":200}
        t3_mcp.validate_token_binding(url,tokens,0,now=100)
        for invalid in [{},dict(tokens,hermes_issuer="http://127.0.0.1:4000"),dict(tokens,expires_at=99),dict(tokens,expires_at=float("nan"))]:
            with self.assertRaises(ValueError):
                t3_mcp.validate_token_binding(url,invalid,0,now=100)

    def test_default_write_refusal_and_read_acceptance(self):
        t3_mcp.validate_call(tool(), {}, False)
        with self.assertRaises(ValueError):
            t3_mcp.validate_call(tool("t3_thread_read", False), {"threadId":"x"}, False)
        t3_mcp.validate_call(tool("t3_thread_read", False), {"threadId":"x"}, True)

    def test_launch_explicit_binding_and_modes(self):
        t = tool("t3_thread_launch", False)
        args = {"scratch":True,"modelSelection":{"instanceId":"codex","model":"advertised"},"runtimeMode":"full-access","interactionMode":"default","message":"bounded task"}
        t3_mcp.validate_call(t,args,True)
        for key in ["runtimeMode","modelSelection","message"]:
            invalid = dict(args)
            invalid.pop(key)
            with self.assertRaises(ValueError):
                t3_mcp.validate_call(t,invalid,True)
        with self.assertRaises(ValueError):
            t3_mcp.validate_call(t,dict(args,projectId="p"),True)
        with self.assertRaises(ValueError):
            t3_mcp.validate_call(t,dict(args,scratch=False,projectId="p"),True)

    def test_send_requires_stable_request_and_mode(self):
        t = tool("t3_thread_send",False)
        with self.assertRaises(ValueError):
            t3_mcp.validate_call(t,{"threadId":"x","message":"x"},True)
        t3_mcp.validate_call(t,{"threadId":"x","message":"x","clientRequestId":"stable","mode":"queue"},True)

    def test_unpack_preserves_blocks(self):
        r = SimpleNamespace(structuredContent=None,content=[SimpleNamespace(type="text",text='{"a":1}'),SimpleNamespace(type="text",text='{"b":2}')])
        self.assertEqual(t3_mcp.unpack_result(r),[{"a":1},{"b":2}])
        r.structuredContent = {"canonical":True}
        self.assertEqual(t3_mcp.unpack_result(r),{"canonical":True})

    def test_log_scrubs_credentials(self):
        with tempfile.TemporaryDirectory() as directory:
            c = t3_mcp.LocalT3(None,{},Path(directory)/"ledger.jsonl","private-token")
            c.record({"authorization":"Bearer private-token","text":"private-token","safe":"thread:exact%3Aid"})
            text = c.ledger.read_text()
            self.assertNotIn("private-token",text)
            self.assertEqual(json.loads(text)["safe"],"thread:exact%3Aid")


class AsyncTests(unittest.IsolatedAsyncioTestCase):
    async def test_watch_write_hint_pagination_and_text_recovery(self):
        def result(data):
            return SimpleNamespace(isError=False, structuredContent=data, content=[])
        with tempfile.TemporaryDirectory() as directory:
            item = {"itemId":"reply", "type":"assistant_message", "runId":"run:exact%3Aid", "text":"first", "textTruncated":True, "nextTextOffset":5}
            s = SimpleNamespace(call_tool=AsyncMock(side_effect=[
                result({"status":"running", "timedOut":True}),
                result({"status":"completed", "timedOut":False}),
                result({"thread":{"threadId":"thread:exact%3Aid"}, "items":[], "hasMore":True, "nextPosition":4}),
                result({"thread":{"threadId":"thread:exact%3Aid"}, "items":[item], "hasMore":False, "nextPosition":5}),
                result({"items":[dict(item,text="second",textTruncated=False,nextTextOffset=None)]}),
            ]))
            tools = {n:tool(n,False) for n in ["t3_thread_wait","t3_thread_read"]}
            c = t3_mcp.LocalT3(s,tools,Path(directory)/"ledger.jsonl","token-value")
            output, code = await c.watch("thread:exact%3Aid","run:exact%3Aid",1,2,True)
            self.assertEqual(code,0)
            self.assertFalse(output["nestedWorkVerified"])
            self.assertEqual(output["finalAssistant"]["text"],"firstsecond")
            self.assertFalse(output["finalAssistant"]["textTruncated"])
            calls = s.call_tool.await_args_list
            self.assertEqual(len(calls),5)
            self.assertEqual(calls[0].args[1]["runId"],"run:exact%3Aid")
            self.assertEqual(calls[3].args[1]["afterPosition"],4)
            self.assertEqual(calls[4].args[1]["textOffset"],5)

    async def test_watch_expiry_midway_preserves_pinned_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            s = SimpleNamespace(call_tool=AsyncMock(return_value=SimpleNamespace(
                isError=False,structuredContent={"status":"running","timedOut":True},content=[])))
            check = Mock(side_effect=[None,ValueError("Saved OAuth token expired")])
            c = t3_mcp.LocalT3(s,{"t3_thread_wait":tool("t3_thread_wait",False)},Path(directory)/"ledger.jsonl","token-value",token_check=check)
            with self.assertRaises(t3_mcp.MonitoringInterrupted) as error:
                await c.watch("thread:pinned","run:pinned",1,2,True)
            self.assertIn("expired",str(error.exception))
            self.assertIn("threadId=thread:pinned runId=run:pinned",str(error.exception))
            self.assertIn("No T3 cancellation",str(error.exception))
            self.assertEqual(s.call_tool.await_count,1)
            rows=[json.loads(x) for x in c.ledger.read_text().splitlines()]
            self.assertEqual([r["phase"] for r in rows],["dispatch","response"])

    async def test_watch_bounded_timeout_is_not_completion(self):
        with tempfile.TemporaryDirectory() as directory:
            def result(d):
                return SimpleNamespace(isError=False,structuredContent=d,content=[])
            s=SimpleNamespace(call_tool=AsyncMock(side_effect=[
                result({"status":"running","timedOut":True}),
                result({"thread":{"threadId":"t"},"items":[],"hasMore":False}),
            ]))
            c=t3_mcp.LocalT3(s,{n:tool(n,False) for n in ["t3_thread_wait","t3_thread_read"]},Path(directory)/"ledger.jsonl","token-value")
            output, code=await c.watch("t","r",1,1,True)
            self.assertEqual(code,2)
            self.assertIsNone(output["finalAssistant"])
            self.assertEqual(s.call_tool.await_count,2)

    async def test_transport_failure_not_retried(self):
        with tempfile.TemporaryDirectory() as directory:
            s = SimpleNamespace(call_tool=AsyncMock(side_effect=OSError("failure")))
            c = t3_mcp.LocalT3(s,{"t3_environment_read":tool()},Path(directory)/"ledger.jsonl","token-value")
            with self.assertRaises(RuntimeError):
                await c.call("t3_environment_read",{})
            self.assertEqual(s.call_tool.await_count,1)
            rows = [json.loads(x) for x in c.ledger.read_text().splitlines()]
            self.assertEqual([r["phase"] for r in rows],["dispatch","outcome_uncertain"])


if __name__ == "__main__":
    unittest.main()
