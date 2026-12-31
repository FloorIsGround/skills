#!/usr/bin/env python3
"""serve_reports.py — LAN static report server with HTTP Basic Auth + no listings.

Copy and adapt: change ROOT/PORT, and supply the passphrase via a systemd
EnvironmentFile (mode 0600), NOT in this file. Refuses to start without it.
Traversal is neutralized by SimpleHTTPRequestHandler's path translation.
Stdlib only.
"""

import base64
import hmac
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = "/var/lib/fleet-reports"  # <-- adapt: only this tree is ever served
REALM = "Fleet Reports"      # <-- adapt
PORT = 8930                  # <-- adapt

PASS = os.environ.get("REPORTS_PASS", "")
if not PASS:
    sys.exit("REPORTS_PASS is not set; refusing to start without a passphrase")


def authorized(auth_header):
    if not auth_header or not auth_header.startswith("Basic "):
        return False
    try:
        _, _, pw = base64.b64decode(auth_header[6:]).decode().partition(":")
    except Exception:
        return False
    return hmac.compare_digest(pw, PASS)


class ReportsHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def _require_auth(self):
        if authorized(self.headers.get("Authorization")):
            return True
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="%s"' % REALM)
        self.send_header("Content-Length", "0")
        self.end_headers()
        return False

    def list_directory(self, path):
        # No auto directory listings — only explicit files.
        self.send_error(403, "Directory listing disabled")
        return None

    def do_GET(self):
        if self._require_auth():
            super().do_GET()

    def do_HEAD(self):
        if self._require_auth():
            super().do_HEAD()

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", PORT), ReportsHandler)
    server.daemon_threads = True
    print("serving %s on :%d (basic auth required)" % (ROOT, PORT), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
