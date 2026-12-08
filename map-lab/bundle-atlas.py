"""Package the atlas with a copy of the exact pinned Planner Library Preview."""
import hashlib
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parent
BASE_HASH = '3540fe7ff4383baf3545410f0c6c3f337703a6f404b885d421a6600af82753fa'
PLANNER = 'HOI4_Frontage_Planner_Library_Preview.html'
ATLAS = 'HOI4_Historical_Atlas.html'
ANCHOR = '<h1>Планирование фронта и снабжения</h1>'
LINK = '<p><a href="HOI4_Historical_Atlas.html">Исторический атлас 1936 / 1939</a> · годовые контуры, не игровая карта.</p>'


def linked_planner(raw, expected=BASE_HASH):
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('Unsupported Planner Library Preview')
    page = raw.decode('utf-8')
    if page.count(ANCHOR) != 1 or ATLAS in page:
        raise ValueError('Missing or ambiguous atlas integration anchor')
    return page.replace(ANCHOR, ANCHOR + LINK, 1).encode('utf-8')


def build():
    planner = linked_planner((ROOT.parent / 'planner-ui' / PLANNER).read_bytes())
    atlas = ROOT / ATLAS
    if not atlas.is_file():
        raise ValueError('Build the atlas first')
    out = ROOT.parent / 'dist-atlas'
    out.mkdir(exist_ok=True)
    (out / PLANNER).write_bytes(planner)
    shutil.copyfile(atlas, out / ATLAS)
    (out / 'HISTORICAL_DATA.md').write_bytes((ROOT / 'HISTORICAL_DATA.md').read_bytes())
    paths = (PLANNER, ATLAS, 'HISTORICAL_DATA.md')
    (out / 'SHA256SUMS').write_text(''.join(f'{hashlib.sha256((out / n).read_bytes()).hexdigest()}  {n}\n' for n in paths), encoding='utf-8')
    print((out / 'SHA256SUMS').read_text(encoding='utf-8'), end='')


if __name__ == '__main__':
    build()
