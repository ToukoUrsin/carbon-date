import sys, json
from playwright.sync_api import sync_playwright
base = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8080'
pages = [('home', '/'), ('persona', '/r/GithubRealFan/ninja-trader-8'), ('report-red', '/r/example/backdated-portfolio'), ('report-green', '/r/typicode/json-server'), ('method', '/method'), ('cand', '/r/example/backdated-portfolio?view=candidate')]
with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h, tag in [(1440, 900, 'd'), (390, 844, 'm')]:
        ctx = b.new_context(viewport={'width': w, 'height': h})
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        for name, path in pages:
            pg.goto(base + path, wait_until='networkidle'); pg.wait_for_timeout(3500)
            pg.screenshot(path='dev/shots/%s-%s.png' % (name, tag), full_page=True)
        print(tag, 'errors', json.dumps(errs))
        ctx.close()
    b.close()
