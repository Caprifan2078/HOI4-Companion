"""Build standalone game map from the existing committed parsers, without game assets."""
import hashlib
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent


def build():
    def read(name):
        return (ROOT / name).read_text(encoding='utf-8')
    def classic(name):
        raw = read('../src/' + name)
        lines = raw.splitlines()
        exports = [i for i, line in enumerate(lines) if line.startswith('module.exports=')]
        if exports != [len(lines)-1]:
            raise ValueError('Unexpected CommonJS export: ' + name)
        return '\n'.join(lines[:-1])
    worker = '\n'.join([classic('map-import.cjs'), classic('province-bitmap.cjs'), read('state-core.js'), read('victory-points.js'), read('game-map-worker.js')])
    js = '\n'.join(read(n) for n in ('gestures.js','map-search.js','game-map-core.js','game-map-app.js'))
    if '</script' in js.lower():
        raise ValueError('Unsafe inline script terminator')
    template = read('game-map.html')
    if any(template.count(k)!=1 for k in ('@@WORKER@@','@@JS@@')):
        raise ValueError('Invalid template anchors')
    page = template.replace('@@JS@@',js).replace('@@WORKER@@',json.dumps(worker,ensure_ascii=False).replace('<','\\u003c'))
    output = ROOT / 'HOI4_Game_Map_Preview.html'
    output.write_bytes(page.encode('utf-8'))
    print(output.name,hashlib.sha256(output.read_bytes()).hexdigest())


if __name__ == '__main__':
    build()
