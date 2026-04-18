#!/usr/bin/env python3
"""Simple HTTP server that serves static files and proxies /api/* to backend."""
import sys
import os
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse
import http.client

FRONTEND_DIR = '/root/.openclaw/workspace/projects/traveshare/frontend'
BACKEND_HOST = '127.0.0.1'
BACKEND_PORT = 8000

class ProxyHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=FRONTEND_DIR, **kwargs)

    def do_GET(self):
        if self.path.startswith('/api/'):
            self.proxy_request()
        else:
            super().do_GET()

    def do_POST(self):
        if self.path.startswith('/api/'):
            self.proxy_request()
        else:
            self.send_error(404)

    def do_OPTIONS(self):
        if self.path.startswith('/api/'):
            self.send_response(200)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.end_headers()
        else:
            self.send_error(404)

    def proxy_request(self):
        parsed = urlparse(self.path)
        conn = http.client.HTTPConnection(BACKEND_HOST, BACKEND_PORT)
        headers = {k: v for k, v in self.headers.items() if k.lower() not in ('host', 'connection')}
        if self.command in ('POST', 'PUT'):
            body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
            conn.request(self.command, self.path, body=body, headers=headers)
        else:
            conn.request(self.command, self.path, headers=headers)
        resp = conn.getresponse()
        self.send_response(resp.status)
        for k, v in resp.getheaders():
            if k.lower() not in ('transfer-encoding', 'connection'):
                self.send_header(k, v)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(resp.read())
        conn.close()

    def log_message(self, format, *args):
        print(f"[Proxy] {args[0]}", file=sys.stderr)

if __name__ == '__main__':
    port = 8080
    server = HTTPServer(('0.0.0.0', port), ProxyHandler)
    print(f"Frontend proxy running on http://0.0.0.0:{port}", file=sys.stderr)
    server.serve_forever()
