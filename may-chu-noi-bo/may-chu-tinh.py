#!/usr/bin/env python3
"""May chu tinh du phong cho Dashboard XLDV-Fiber (khi may chu khong co Node.js).

Chi phuc vu trang va du lieu trong thu muc du-lieu/ (khong co thong bao, quan tri, AI).
Chay:  python3 may-chu-noi-bo/may-chu-tinh.py [--port 8080] [--host 0.0.0.0]
"""
import argparse
import functools
import http.server
import os
import socket
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DENY_TOP = {'api', 'may-chu-noi-bo', 'node_modules', 'test', 'cong-cu'}


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = dict(http.server.SimpleHTTPRequestHandler.extensions_map, **{
        '.js': 'text/javascript; charset=utf-8', '.html': 'text/html; charset=utf-8',
        '.json': 'application/json; charset=utf-8', '.gz': 'application/gzip', '.md': 'text/markdown; charset=utf-8',
        '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    })

    def _allowed(self):
        path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
        parts = [p for p in path.split('/') if p]
        if any(p.startswith('.') or p == '..' or '\\' in p for p in parts):
            return False
        if parts and parts[0] in DENY_TOP:
            return False
        if len(parts) == 1 and parts[0].lower().endswith(('.bat', '.sh', '.ps1', '.env')):
            return False
        return True

    def send_head(self):
        if not self._allowed():
            self.send_error(404, 'Not found')
            return None
        return super().send_head()

    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache')
        super().end_headers()

    def list_directory(self, path):  # khong liet ke thu muc
        self.send_error(404, 'Not found')
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=int(os.environ.get('PORT', 8080)))
    ap.add_argument('--host', default=os.environ.get('HOST', '0.0.0.0'))
    a = ap.parse_args()
    srv = http.server.ThreadingHTTPServer((a.host, a.port), functools.partial(Handler, directory=ROOT))
    print('Dashboard XLDV-Fiber - may chu tinh (Python) dang chay')
    print('  Mo tren may nay: http://localhost:%d/' % a.port)
    try:
        ip = socket.gethostbyname(socket.gethostname())
        print('  Mo tu may khac : http://%s:%d/' % (ip, a.port))
    except OSError:
        pass
    print('Nhan Ctrl+C de dung.')
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    sys.exit(main())
