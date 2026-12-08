"""Reproducible, standalone atlas from the committed licensed annual data."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def build():
    data = json.loads((ROOT / 'historical-reference.json').read_text(encoding='utf-8'))
    if data['schema'] != 'hoi4-historical-reference-v1' or data['years'] != [1936, 1939]:
        raise ValueError('Unexpected historical dataset')
    if data['source']['license'] != 'CC BY 4.0':
        raise ValueError('Unexpected data license')
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':'), allow_nan=False).replace('<', '\\u003c')
    js = '\n'.join((ROOT / n).read_text(encoding='utf-8') for n in ('atlas-core.js', 'gestures.js', 'atlas-app.js'))
    if '</script' in js.lower():
        raise ValueError('Unsafe inline script terminator')
    template = (ROOT / 'atlas.html').read_text(encoding='utf-8')
    if any(template.count(k) != 1 for k in ('@@DATA@@', '@@JS@@')):
        raise ValueError('Invalid template anchors')
    page = template.replace('@@JS@@', js).replace('@@DATA@@', payload)
    output = ROOT / 'HOI4_Historical_Atlas.html'
    output.write_bytes(page.encode('utf-8'))
    print(output.name, hashlib.sha256(output.read_bytes()).hexdigest())


if __name__ == '__main__':
    build()
