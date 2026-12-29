#!/usr/bin/env python3
"""Serve the RC hovercraft's phone page on a desktop with a host build of the web API (no board needed).

Usage: python3 firmware/host-tests/serve_page.py [port] [build dir]
Builds host-tests/api_server.cpp with g++ into the build dir (default ./build), then serves http://127.0.0.1:<port>/
(default 8080). The page is taken from rc_hovercraft/web_page.h; /cmd and /state go to the same logic that runs on
the board. Test paths: /host/pack?mv=6500 sets the simulated pack, /host/out shows the three pulse widths. Nothing
spins: the craft only exists in memory. Copyright (c) 2026 Hawkridge, MIT.
"""
import os
import re
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "rc_hovercraft")
GETS = ("/cmd", "/state", "/host/pack", "/host/out")


def build(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    exe = os.path.join(out_dir, "api_server")
    subprocess.run(["g++", "-std=c++11", "-Wall", "-Wextra", "-Werror", "-O1", "-I" + SRC, "-o", exe,
                    os.path.join(HERE, "api_server.cpp")], check=True)
    return exe


def page():
    text = open(os.path.join(SRC, "web_page.h"), encoding="utf-8").read()
    return re.search(r'R"HTML\((.*)\)HTML"', text, re.S).group(1).encode("utf-8")


class Api:
    def __init__(self, exe):
        self.p = subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self.lock = threading.Lock()

    def call(self, path, query):
        with self.lock:
            self.p.stdin.write("%s\t%s\n" % (path, query.replace("\n", " ").replace("\t", " ")))
            self.p.stdin.flush()
            code, body = self.p.stdout.readline().rstrip("\n").split("\t", 1)
            return int(code), body


def make_handler(api, html):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def reply(self, code, ctype, data):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            u = urlsplit(self.path)
            if u.path == "/":
                return self.reply(200, "text/html", html)
            if u.path in GETS:
                code, body = api.call(u.path, u.query)
                return self.reply(code, "application/json", body.encode())
            return self.reply(404, "text/plain", b"not found")

    return H


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "build")
    api = Api(build(out))
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(api, page()))
    print("page at http://127.0.0.1:%d/ (Ctrl+C to stop)" % port, flush=True)
    try:
        srv.serve_forever()
    finally:
        api.p.kill()


if __name__ == "__main__":
    main()
