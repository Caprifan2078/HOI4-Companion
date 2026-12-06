#!/usr/bin/env python3
"""Validate inline JS and JSON in a local standalone build (no network)."""
import argparse
import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
import shutil
import subprocess
import tempfile


# WHATWG JavaScript MIME type essence list (legacy types still execute).
# https://mimesniff.spec.whatwg.org/#javascript-mime-type
JS_TYPES = frozenset((
    '', 'module', 'application/ecmascript', 'application/javascript',
    'application/x-ecmascript', 'application/x-javascript',
    'text/ecmascript', 'text/javascript', 'text/javascript1.0',
    'text/javascript1.1', 'text/javascript1.2', 'text/javascript1.3',
    'text/javascript1.4', 'text/javascript1.5', 'text/jscript',
    'text/livescript', 'text/x-ecmascript', 'text/x-javascript',
))


class Scripts(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.current = None
        self.scripts = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        if tag == 'script':
            line = self.getpos()[0]
            first = {}
            for name, value in attrs:
                if name in first:
                    self.errors.append(f'line {line}: duplicate script attribute {name!r}')
                else:
                    first[name] = value
            self.current = (first, line, [])

    def handle_startendtag(self, tag, attrs):
        if tag == 'script':
            self.errors.append(f'line {self.getpos()[0]}: self-closing script unsupported')

    def handle_data(self, data):
        if self.current is not None:
            self.current[2].append(data)

    def handle_endtag(self, tag):
        if tag == 'script' and self.current is not None:
            self.scripts.append(self.current)
            self.current = None


def reject_json_constant(value):
    raise ValueError(f'Invalid JSON constant: {value}')


def check(path):
    raw = path.read_bytes()
    parser = Scripts()
    parser.feed(raw.decode('utf-8-sig'))
    parser.close()
    errors = list(parser.errors)
    counts = {'javascript': 0, 'json': 0, 'other': 0}
    if parser.current is not None:
        errors.append('Unclosed script element')
    if not parser.scripts:
        errors.append('No script elements found')
    node = shutil.which('node')
    if not node:
        raise RuntimeError('Node.js is required for syntax checks')
    with tempfile.TemporaryDirectory() as temp:
        for number, (attrs, line, parts) in enumerate(parser.scripts, 1):
            kind = (attrs.get('type') or '').strip().lower()
            label = f"script {number}, line {line}, id={attrs.get('id', '-')!r}"
            source = ''.join(parts)
            if any(name in attrs for name in ('src', 'href', 'xlink:href')):
                counts['other'] += 1
                errors.append(f'{label}: external script not checked in offline build')
            elif kind in ('application/json', 'application/ld+json', 'importmap', 'speculationrules'):
                counts['json'] += 1
                try:
                    json.loads(source, parse_constant=reject_json_constant)
                except ValueError as exc:
                    errors.append(f'{label}: {exc}')
            elif kind in JS_TYPES:
                counts['javascript'] += 1
                file = Path(temp) / ('script.mjs' if kind == 'module' else 'script.js')
                file.write_text(source, encoding='utf-8')
                try:
                    # Node's default .js grammar permits CommonJS return and auto-detects modules.
                    # Compile classic browser scripts without executing them.
                    command = ([node, '--check', str(file)] if kind == 'module' else
                               [node, '-e', "new (require('node:vm').Script)(require('node:fs').readFileSync(process.argv[1], 'utf8'))", str(file)])
                    result = subprocess.run(command, capture_output=True, text=True, timeout=30)
                    if result.returncode:
                        errors.append(f'{label}: {result.stderr[:1200]}')
                except subprocess.TimeoutExpired:
                    errors.append(f'{label}: syntax check timed out')
            else:
                counts['other'] += 1
    return {'file': path.name, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'scripts': len(parser.scripts), 'counts': counts, 'errors': errors}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('html', type=Path)
    args = cli.parse_args()
    report = check(args.html)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return bool(report['errors'])


if __name__ == '__main__':
    raise SystemExit(main())
