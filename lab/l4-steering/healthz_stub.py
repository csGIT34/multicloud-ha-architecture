#!/usr/bin/env python3
"""A stand-in for one region's front end, for steering tests (L4).

Serves the two health signals of the platform contract (§4.4):

    /healthz/serve   200 when this "region" can serve
    /healthz/write   200 when it can also write

and lets a person flip each one while the steering engine watches:

    curl -X POST 'http://HOST:PORT/admin/set?serve=down'
    curl -X POST 'http://HOST:PORT/admin/set?write=down'
    curl -X POST 'http://HOST:PORT/admin/set?serve=up&write=up'
    curl -X POST 'http://HOST:PORT/admin/set?delay=4'      # answer slowly
    curl 'http://HOST:PORT/admin/state'

Every request is logged with its source address and Host header, which shows
where the engine's monitors really come from and what they send.

Run one per test "region", on a lab VM or a spare port:

    ./healthz_stub.py --name azure-eastus2 --port 8443 --cert cert.pem --key key.pem
    ./healthz_stub.py --name aws-use1 --port 8080            # plain HTTP

Standard library only. The admin paths have no authentication: lab use only,
on a network where that is acceptable. Use --admin-from to restrict them.
"""
import argparse
import ipaddress
import json
import ssl
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse


class State:
    """What this pretend region reports. Guarded by a lock: monitors and the
    person flipping switches arrive on different threads."""

    def __init__(self, name):
        self.name = name
        self.serve = True
        self.write = True
        self.delay = 0.0
        self._lock = threading.Lock()

    def snapshot(self):
        with self._lock:
            return {"name": self.name, "serve": self.serve, "write": self.write, "delay": self.delay}

    def update(self, query):
        """Apply ?serve=up|down&write=up|down&delay=seconds. Returns an error
        string, or None."""
        changes = {}
        for key in ("serve", "write"):
            if key in query:
                value = query[key][-1].lower()
                if value not in ("up", "down"):
                    return f"{key} must be up or down"
                changes[key] = value == "up"
        if "delay" in query:
            try:
                changes["delay"] = float(query["delay"][-1])
            except ValueError:
                return "delay must be a number of seconds"
            if not 0 <= changes["delay"] <= 60:
                return "delay must be between 0 and 60"
        unknown = set(query) - {"serve", "write", "delay"}
        if unknown:
            return "unknown setting: " + ", ".join(sorted(unknown))
        with self._lock:
            for key, value in changes.items():
                setattr(self, key, value)
        return None

    def health(self, which):
        """(status, body) for /healthz/<which>. A region that cannot serve
        cannot write either, as in the contract."""
        snap = self.snapshot()
        healthy = snap["serve"] if which == "serve" else snap["serve"] and snap["write"]
        return (200 if healthy else 503), snap


def make_handler(state, admin_networks):
    class Handler(BaseHTTPRequestHandler):
        server_version = "healthz-stub"

        def _send(self, status, payload):
            body = (json.dumps(payload) + "\n").encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _admin_allowed(self):
            source = ipaddress.ip_address(self.client_address[0])
            return any(source in network for network in admin_networks)

        def do_GET(self):
            url = urlparse(self.path)
            if url.path in ("/healthz/serve", "/healthz/write"):
                status, snap = state.health(url.path.rsplit("/", 1)[1])
                if snap["delay"]:
                    time.sleep(snap["delay"])
                self._send(status, snap)
            elif url.path == "/admin/state":
                if not self._admin_allowed():
                    return self._send(403, {"error": "admin not allowed from this address"})
                self._send(200, state.snapshot())
            else:
                # Anything else answers with the region's name, so a client
                # that followed the steered answer can see where it landed.
                self._send(200, {"region": state.name, "host": self.headers.get("Host", "")})

        def do_POST(self):
            url = urlparse(self.path)
            if url.path != "/admin/set":
                return self._send(404, {"error": "not found"})
            if not self._admin_allowed():
                return self._send(403, {"error": "admin not allowed from this address"})
            error = state.update(parse_qs(url.query))
            if error:
                return self._send(400, {"error": error})
            self._send(200, state.snapshot())

        def log_message(self, fmt, *args):
            sys.stderr.write(
                "%s %s from=%s host=%s %s\n"
                % (
                    time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                    state.name,
                    self.client_address[0],
                    self.headers.get("Host", "-") if hasattr(self, "headers") and self.headers else "-",
                    fmt % args,
                )
            )

    return Handler


def main():
    parser = argparse.ArgumentParser(description="Health-check stub for steering tests.")
    parser.add_argument("--name", required=True, help="what this region is called in the logs and answers")
    parser.add_argument("--bind", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--cert", help="certificate file; with --key, serve HTTPS")
    parser.add_argument("--key")
    parser.add_argument(
        "--admin-from",
        action="append",
        default=[],
        metavar="CIDR",
        help="network allowed to use /admin (repeatable). Default: loopback only",
    )
    args = parser.parse_args()
    if bool(args.cert) != bool(args.key):
        parser.error("--cert and --key go together")

    networks = [ipaddress.ip_network(n) for n in (args.admin_from or ["127.0.0.0/8", "::1/128"])]
    server = ThreadingHTTPServer((args.bind, args.port), make_handler(State(args.name), networks))
    if args.cert:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(args.cert, args.key)
        server.socket = context.wrap_socket(server.socket, server_side=True)
    scheme = "https" if args.cert else "http"
    print(f"{args.name}: {scheme}://{args.bind}:{args.port}  admin from {', '.join(map(str, networks))}", file=sys.stderr)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
