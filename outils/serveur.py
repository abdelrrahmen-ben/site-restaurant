#!/usr/bin/env python3
"""Affiche le site sur cet ordinateur, comme Cloudflare Pages : http://localhost:8080

    python3 outils/serveur.py [port]
Applique public/_headers et public/_redirects, et les adresses sans « .html ».
"""
import re, sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

PUBLIC = Path(__file__).resolve().parent.parent / 'public'


def regles():
    out, motif = [], None
    for l in (PUBLIC / '_headers').read_text('utf-8').splitlines():
        if not l.strip() or l.startswith('#'):
            continue
        if l[0] in ' \t':
            n, v = l.strip().split(': ', 1)
            out.append((motif, n, v.replace('; upgrade-insecure-requests', '')))
        else:
            motif = re.compile(re.escape(l.strip()).replace(r'\*', '.*') + '$')
    return out


class S(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(PUBLIC), **k)

    def send_head(self):
        p = urlparse(self.path).path
        for l in (PUBLIC / '_redirects').read_text('utf-8').splitlines():
            x = l.split()
            if len(x) >= 2 and x[0] == p:
                return self.vers(x[1], int(x[2]) if len(x) > 2 else 302)
        if p.endswith('.html'):
            return self.vers(p[:-5], 308)
        f = PUBLIC / p.lstrip('/')
        if p != '/' and not f.is_file():
            if (PUBLIC / (p.lstrip('/') + '.html')).is_file():
                self.path = p + '.html'
            else:
                d = (PUBLIC / '404.html').read_bytes()
                self.send_response(404); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(d))); self.end_headers()
                if self.command == 'GET': self.wfile.write(d)
                return None
        return super().send_head()

    def vers(self, ou, code):
        self.send_response(code); self.send_header('Location', ou); self.send_header('Content-Length', '0'); self.end_headers()

    def end_headers(self):
        for motif, n, v in regles():
            if motif.match(urlparse(self.path).path):
                self.send_header(n, 'no-cache' if n == 'Cache-Control' else v)
        super().end_headers()

    def log_message(self, *a):
        pass


port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
print(f'Site visible sur http://localhost:{port}  (Ctrl + C pour arrêter)')
ThreadingHTTPServer.request_queue_size = 128
try:
    ThreadingHTTPServer(('127.0.0.1', port), S).serve_forever()
except KeyboardInterrupt:
    pass
