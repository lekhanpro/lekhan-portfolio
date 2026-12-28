"""Writes vercel.json. Run it after changing the small script at the top of the pages:
the content security policy names that script by its hash. python3 making/headers.py"""
import base64
import hashlib
import json
import os
import re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
hashes = set()
for name in ('index.html', '404.html'):
    page = open(os.path.join(ROOT, 'site', name), encoding='utf-8').read()
    for script in re.findall(r'<script>(.*?)</script>', page, re.S):
        hashes.add("'sha256-" + base64.b64encode(hashlib.sha256(script.encode()).digest()).decode() + "'")

csp = '; '.join([
    "default-src 'none'", "script-src 'self' " + ' '.join(sorted(hashes)), "style-src 'self'",
    "img-src 'self' data: blob:", "font-src 'self'", "base-uri 'none'", "form-action 'none'", "frame-ancestors 'none'",
])
always = {
    'Content-Security-Policy': csp,
    'X-Content-Type-Options': 'nosniff',
    'X-Frame-Options': 'DENY',
    'X-XSS-Protection': '1; mode=block',
    'Referrer-Policy': 'strict-origin-when-cross-origin',
    'Permissions-Policy': 'geolocation=(), microphone=(), camera=()',
}


def rule(source, headers):
    return {'source': source, 'headers': [{'key': k, 'value': v} for k, v in headers.items()]}


year = {'Cache-Control': 'public, max-age=31536000, immutable'}
config = {
    '$schema': 'https://openapi.vercel.sh/vercel.json',
    'framework': None,
    'installCommand': '',
    'buildCommand': '',
    'outputDirectory': 'site',
    'cleanUrls': True,
    'trailingSlash': False,
    'headers': [
        rule('/(.*)', always),
        rule('/art/(.*)', year),
        rule('/fonts/(.*)', year),
        rule('/(favicon.svg|favicon.ico|apple-touch-icon.png|og.jpg)', {'Cache-Control': 'public, max-age=86400'}),
    ],
}
with open(os.path.join(ROOT, 'vercel.json'), 'w', encoding='utf-8') as f:
    json.dump(config, f, indent=2)
    f.write('\n')
print(csp)
