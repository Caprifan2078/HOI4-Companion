"""Separate three-page preview, never overwrite the existing linked atlas bundle."""
import hashlib
from pathlib import Path
import shutil
ROOT = Path(__file__).resolve().parent
GAME = 'HOI4_Game_Map_Preview.html'
PLANNER = 'HOI4_Frontage_Planner_Library_Preview.html'
ATLAS = 'HOI4_Historical_Atlas.html'
LINK = '<a href="HOI4_Game_Map_Preview.html">Игровая карта</a>'


def insert(raw,anchor,addition):
    page=raw.decode('utf-8')
    if page.count(anchor)!=1 or GAME in page:
        raise ValueError('Missing/ambiguous navigation anchor')
    return page.replace(anchor,anchor+addition,1).encode('utf-8')


def build():
    base=ROOT.parent/'dist-atlas'
    out=ROOT.parent/'dist-game-map'
    out.mkdir(exist_ok=True)
    files={PLANNER:insert((base/PLANNER).read_bytes(),'<a href="HOI4_Historical_Atlas.html">Исторический атлас 1936 / 1939</a>',' · '+LINK),ATLAS:insert((base/ATLAS).read_bytes(),'<a href="HOI4_Frontage_Planner_Library_Preview.html">Планировщик</a>',' · '+LINK),GAME:(ROOT/GAME).read_bytes(),'HISTORICAL_DATA.md':(base/'HISTORICAL_DATA.md').read_bytes()}
    for name,raw in files.items():
        (out/name).write_bytes(raw)
    (out/'SHA256SUMS').write_text(''.join(f'{hashlib.sha256(raw).hexdigest()}  {name}\n' for name,raw in files.items()),encoding='utf-8')
    print((out/'SHA256SUMS').read_text(encoding='utf-8'),end='')


if __name__=='__main__':
    build()
