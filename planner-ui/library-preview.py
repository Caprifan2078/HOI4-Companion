"""Build a separate top-level Planner 0.27 library preview; never change baseline HTML."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE_HASH = '914e561e268c1b1dbf769d00d38ade5f726fd04d2c9d8534e17edfb4fe7aebc7'
OUTPUT = ROOT / 'HOI4_Frontage_Planner_Library_Preview.html'


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Preview integration anchor missing or ambiguous')
    return text.replace(old, new, 1)


def build():
    raw = (ROOT / 'HOI4_Frontage_Planner.html').read_bytes()
    if hashlib.sha256(raw).hexdigest() != BASE_HASH:
        raise ValueError('Unsupported base HTML; build the pinned Planner 0.27 first')
    page = raw.decode('utf-8')
    panel = (ROOT / 'project-panel.html').read_text(encoding='utf-8')
    library = (ROOT / 'library-panel.html').read_text(encoding='utf-8')
    css = (ROOT / 'library.css').read_text(encoding='utf-8')
    page = replace_once(page, '</style></head><body>', css + '</style></head><body>')
    page = replace_once(page, panel, replace_once(panel, '</details>', library + '</details>'))
    app = (ROOT / 'project-app.js').read_text(encoding='utf-8')
    start = 'pending=data;'
    end = "message('Проект проверен. Подтвердите замену.');"
    preview = app[app.index(start):app.index(end)+len(end)]
    extended = replace_once(app, preview, 'stage(data);')
    anchor = '  clear();\n})();'
    hook = '  function discard(){++revision;clear();$(\'projectFile\').value=\'\';message(\'Предварительный просмотр закрыт.\');}\n'
    hook += '  function stage(data){discard();'+preview+'}\n'
    extended = replace_once(extended, anchor, hook + '  clear();\n  mountPlannerLibrary({capture,stage,discard,decode:decodePlannerProject});\n})();')
    page = replace_once(page, app, extended)
    code = (ROOT.parent / 'adapters/planner-library-store.js').read_text(encoding='utf-8') + '\n' + (ROOT / 'library-app.js').read_text(encoding='utf-8')
    if '</script' in code.lower():
        raise ValueError('Unsafe inline script terminator')
    page = replace_once(page, '</script></body></html>', '\n' + code + '\n</script></body></html>')
    page = replace_once(page, 'Тактические расчёты · 0.27', 'Тактические расчёты · 0.27 · Library Preview')
    OUTPUT.write_bytes(page.encode('utf-8'))
    print('Library Preview SHA256', hashlib.sha256(OUTPUT.read_bytes()).hexdigest())


if __name__ == '__main__':
    build()
