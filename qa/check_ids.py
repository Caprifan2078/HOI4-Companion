"""Reject duplicate static HTML IDs before browser QA."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import sys

class IdParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []

    def handle_starttag(self, tag, attrs):
        self.ids.extend(v for k, v in attrs if k == 'id' and v)


def duplicates(html):
    parser = IdParser()
    parser.feed(html)
    return sorted(k for k, n in Counter(parser.ids).items() if n > 1), len(parser.ids)


def main(paths):
    assert duplicates('<div id="x"></div><button id="x"></button>') == (['x'], 2)
    assert duplicates('<script>const x = \'<div id="a">\';</script><div id="a"></div>') == ([], 1)
    for path in paths:
        dup, count = duplicates(Path(path).read_text(encoding='utf-8'))
        if dup:
            raise SystemExit(f'{path}: duplicate IDs {dup}')
        print(f'{path}: {count} IDs; no duplicates')

if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit('Usage: check_ids.py HTML [HTML ...]')
    main(sys.argv[1:])
