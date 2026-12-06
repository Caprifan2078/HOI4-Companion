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
        manifest = make_manifest(raw, shells, bodies, meta)
        (workspace / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    except Exception:
        shutil.rmtree(workspace)
        raise
    return manifest


def make_manifest(raw, shells, bodies, meta):
    return {'schema': 1, 'source_sha256': digest(raw), 'source_bytes': len(raw),
            'shells': [digest(x) for x in shells],
            'scripts': [dict(m, sha256=digest(b)) for m, b in zip(meta, bodies)]}


def valid_digest(value):
    return isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value) is not None


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'Duplicate manifest key: {key}')
        result[key] = value
    return result


def read_manifest(workspace):
    path = workspace / 'manifest.json'
    if workspace.is_symlink() or path.is_symlink() or not path.is_file() or path.stat().st_size > 2*1024*1024:
        raise ValueError('Unsafe manifest')
    manifest = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_object)
    if not isinstance(manifest, dict) or set(manifest) != {'schema', 'source_sha256', 'source_bytes', 'shells', 'scripts'}:
        raise ValueError('Invalid manifest')
    if (type(manifest['schema']) is not int or manifest['schema'] != 1
            or type(manifest['source_bytes']) is not int or not 0 < manifest['source_bytes'] <= MAX_BYTES
            or not valid_digest(manifest['source_sha256'])):
        raise ValueError('Invalid manifest source')
    records, hashes = manifest['scripts'], manifest['shells']
    if (not isinstance(records, list) or not isinstance(hashes, list)
            or not 1 <= len(records) <= MAX_SCRIPTS or len(hashes) != len(records)+1
            or not all(valid_digest(h) for h in hashes)):
        raise ValueError('Invalid manifest parts')
    for record in records:
        if (not isinstance(record, dict) or set(record) != {'id', 'type', 'src', 'sha256'}
                or not valid_digest(record['sha256']) or not isinstance(record['type'], str)
                or any(record[k] is not None and not isinstance(record[k], str) for k in ('id', 'src'))):
            raise ValueError('Invalid script record')
    return manifest


def load_part(workspace, folder, index, remaining=MAX_BYTES):
    directory = workspace / folder
    path = directory / f'{index:04d}.part'
    if directory.is_symlink() or path.is_symlink() or not path.is_file():
        raise ValueError(f'Unsafe or missing part: {folder}/{index}')
    if path.stat().st_size > remaining:
        raise ValueError('Part exceeds remaining bundle limit')
    with path.open('rb') as handle:
        data = handle.read(remaining + 1)
    if len(data) > remaining:
        raise ValueError('Part exceeds remaining bundle limit')
    return data


def build(workspace, output, allow_edits=False, *, base=None, edits=None):
    workspace, output = Path(workspace), Path(output)
    if (edits is not None and base is None) or (base is not None and allow_edits):
        raise ValueError('Pinned edits require --base and cannot use --allow-edits')
    manifest = read_manifest(workspace)
    records, hashes = manifest['scripts'], manifest['shells']
    if base is not None:
        base = Path(base)
        if not base.is_file() or base.stat().st_size > MAX_BYTES:
            raise ValueError('Invalid original bundle')
        with base.open('rb') as handle:
            original = handle.read(MAX_BYTES + 1)
        original_shells, original_bodies, original_meta = partition(original)
        if make_manifest(original, original_shells, original_bodies, original_meta) != manifest:
            raise ValueError('Manifest does not match the original bundle')
        edits = {} if edits is None else edits
        if not isinstance(edits, dict) or any(type(i) is not int or not 0 <= i < len(records)
                or not valid_digest(h) or h == records[i]['sha256'] for i, h in edits.items()):
            raise ValueError('Invalid or unchanged pinned edit')
        del original, original_shells, original_bodies, original_meta
    shells, bodies, changed = [], [], []
    total = 0
    for i, expected in enumerate(hashes):
        data = load_part(workspace, 'shell', i, MAX_BYTES - total)
        if digest(data) != expected:
            raise ValueError(f'Shell {i} modified')
        shells.append(data); total += len(data)
        if total > MAX_BYTES:
            raise ValueError('Bundle exceeds limit')
    for i, record in enumerate(records):
        data = load_part(workspace, 'scripts', i, MAX_BYTES - total)
        actual = digest(data)
        if actual != record['sha256']:
            if edits is not None:
                if edits.get(i) != actual:
                    raise ValueError(f'Script {i} change not pinned')
            elif not allow_edits:
                raise ValueError(f'Script {i} modified; use --allow-edits explicitly')
            changed.append(i)

        bodies.append(data); total += len(data)
        if total > MAX_BYTES:
            raise ValueError('Bundle exceeds limit')
    if edits is not None and set(changed) != set(edits):
        raise ValueError('Pinned edit missing')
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
    p.add_argument('--base', type=Path, help='Verify against the original HTML')
    p.add_argument('--edit-script', action='append', metavar='INDEX:SHA256', help='Pin an exact changed script (zero-based)')
    args = parser.parse_args()
    if args.command == 'split':
        result = split(args.source, args.workspace)
        result = {'scripts': len(result['scripts']), 'sha256': result['source_sha256']}
    else:
        edits = None
        if args.edit_script is not None:
            edits = {}
            for item in args.edit_script:
                index, sep, sha = item.partition(':')
                if not sep or not re.fullmatch(r'[0-9]{1,4}', index) or int(index) in edits or not valid_digest(sha):
                    parser.error('Invalid or duplicate --edit-script INDEX:SHA256')
                edits[int(index)] = sha
        result = build(args.workspace, args.output, args.allow_edits, base=args.base, edits=edits)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
