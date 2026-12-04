#!/usr/bin/env python3
"""Local-only, byte-preserving split/rebuild of a standalone UTF-8 HTML file."""
import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import tempfile
import os
import shutil

MAX_BYTES = 100 * 1024 * 1024
MAX_SCRIPTS = 4096


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Scanner(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.starts = [0] + [m.end() for m in re.finditer('\n', source)]
        self.blocks = []
        self.current = None

    def absolute_position(self):
        line, column = self.getpos()
        return self.starts[line - 1] + column

    def handle_starttag(self, tag, attrs):
        if tag == 'script':
            if self.current is not None:
                raise ValueError('Nested script')
            self.current = (self.absolute_position() + len(self.get_starttag_text()), dict(attrs))

    def handle_startendtag(self, tag, attrs):
        if tag == 'script':
            raise ValueError('Self-closing script unsupported')

    def handle_endtag(self, tag):
        if tag == 'script':
            if self.current is None:
                raise ValueError('Unexpected script closing tag')
            start, attrs = self.current
            self.blocks.append((start, self.absolute_position(), attrs))
            self.current = None


def partition(raw):
    if len(raw) > MAX_BYTES:
        raise ValueError('Bundle exceeds limit')
    source = raw.decode('utf-8')
    parser = Scanner(source)
    parser.feed(source)
    parser.close()
    if parser.current is not None or not 1 <= len(parser.blocks) <= MAX_SCRIPTS:
        raise ValueError('Unclosed or invalid script count')
    shells, bodies, meta = [], [], []
    last = 0
    for start, end, attrs in parser.blocks:
        shells.append(source[last:start].encode('utf-8'))
        bodies.append(source[start:end].encode('utf-8'))
        meta.append({'id': attrs.get('id'), 'type': attrs.get('type') or '', 'src': attrs.get('src')})
        last = end
    shells.append(source[last:].encode('utf-8'))
    return shells, bodies, meta


def split(source, workspace):
    source, workspace = Path(source), Path(workspace)
    if source.stat().st_size > MAX_BYTES:
        raise ValueError('Bundle exceeds limit')
    raw = source.read_bytes()
    shells, bodies, meta = partition(raw)
    workspace.mkdir(parents=False, exist_ok=False)
    try:
        (workspace / 'shell').mkdir()
        (workspace / 'scripts').mkdir()
        for i, data in enumerate(shells):
            (workspace / 'shell' / f'{i:04d}.part').write_bytes(data)
        for i, data in enumerate(bodies):
            (workspace / 'scripts' / f'{i:04d}.part').write_bytes(data)
        manifest = {'schema': 1, 'source_sha256': digest(raw), 'source_bytes': len(raw),
                    'shells': [digest(x) for x in shells],
                    'scripts': [dict(m, sha256=digest(b)) for m,b in zip(meta,bodies)]}
        (workspace / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    except Exception:
        shutil.rmtree(workspace)
        raise
    return manifest


def load_part(workspace, folder, index):
    directory = workspace / folder
    path = directory / f'{index:04d}.part'
    if directory.is_symlink() or path.is_symlink() or not path.is_file():
        raise ValueError(f'Unsafe or missing part: {folder}/{index}')
    if path.stat().st_size > MAX_BYTES:
        raise ValueError('Part exceeds limit')
    return path.read_bytes()


def build(workspace, output, allow_edits=False):
    workspace, output = Path(workspace), Path(output)
    manifest_path = workspace / 'manifest.json'
    if manifest_path.is_symlink() or manifest_path.stat().st_size > 2*1024*1024:
        raise ValueError('Unsafe manifest')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    records, hashes = manifest['scripts'], manifest['shells']
    if manifest.get('schema') != 1 or not 1 <= len(records) <= MAX_SCRIPTS or len(hashes) != len(records)+1:
        raise ValueError('Invalid manifest')
    shells, bodies, changed = [], [], []
    total = 0
    for i, expected in enumerate(hashes):
        data = load_part(workspace, 'shell', i)
        if digest(data) != expected:
            raise ValueError(f'Shell {i} modified')
        shells.append(data); total += len(data)
        if total > MAX_BYTES:
            raise ValueError('Bundle exceeds limit')
    for i, record in enumerate(records):
        data = load_part(workspace, 'scripts', i)
        if digest(data) != record['sha256']:
            if not allow_edits:
                raise ValueError(f'Script {i} modified; use --allow-edits explicitly')
            changed.append(i)
        bodies.append(data); total += len(data)
        if total > MAX_BYTES:
            raise ValueError('Bundle exceeds limit')
    raw = b''.join(x for i, body in enumerate(bodies) for x in (shells[i], body)) + shells[-1]
    actual_shells, actual_bodies, meta = partition(raw)
    expected_meta = [{k: r[k] for k in ('id','type','src')} for r in records]
    if actual_shells != shells or actual_bodies != bodies or meta != expected_meta:
        raise ValueError('Script boundary or metadata changed')
    if not changed and (digest(raw) != manifest['source_sha256'] or len(raw) != manifest['source_bytes']):
        raise ValueError('Source integrity mismatch')
    # Never overwrite existing output (including symlinks); publish atomically.
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as handle:
        temp = Path(handle.name)
        try:
            handle.write(raw)
        except Exception:
            temp.unlink(missing_ok=True)
            raise
    try:
        os.link(temp, output)
    finally:
        temp.unlink(missing_ok=True)
    return {'bytes': len(raw), 'sha256': digest(raw), 'scripts': len(bodies), 'changed': changed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('split'); p.add_argument('source'); p.add_argument('workspace')
    p = sub.add_parser('build'); p.add_argument('workspace'); p.add_argument('output'); p.add_argument('--allow-edits', action='store_true')
    args = parser.parse_args()
    if args.command == 'split':
        result = split(args.source, args.workspace)
        result = {'scripts': len(result['scripts']), 'sha256': result['source_sha256']}
    else:
        result = build(args.workspace, args.output, args.allow_edits)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
