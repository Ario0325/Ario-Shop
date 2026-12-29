"""Build the storefront asset pipeline outputs.

The CSS sources under ``static/assets/css`` stay hand-written (the design-system
tests read them directly).  This tool derives the delivery artefacts from them:

* ``static/assets/css/ario.bundle.min.css`` - every stylesheet concatenated in
  cascade order and minified, loaded asynchronously by ``shared/style.html``;
* ``templates/shared/ar-critical.css`` - the rules that style the first
  viewport (mobile, tablet and desktop; light and dark theme). The
  ``{% critical_css %}`` template tag inlines them in the document head (with
  asset URLs resolved through the staticfiles storage) so first paint never
  waits for a stylesheet request;
* ``static/assets/js/ar.min.js`` and ``static/assets/js/ar-motion.min.js`` -
  minified copies of the two storefront scripts (esbuild).

Usage (from the project root, with the local virtualenv)::

    python tools/build_assets.py                 # rebuild everything
    python tools/build_assets.py --no-critical   # skip the browser pass
    python tools/build_assets.py --check         # verify artefacts are fresh

``Core_Module/tests/test_assets.py`` fails when a source file changed without a
rebuild, so stale artefacts cannot be deployed by accident.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSS_DIR = ROOT / 'static' / 'assets' / 'css'
JS_DIR = ROOT / 'static' / 'assets' / 'js'
CRITICAL_FILE = ROOT / 'templates' / 'shared' / 'ar-critical.css'

# Cascade order of the design system (mirrors the old <link> order).
CSS_SOURCES = [
    'ario-icons.css',
    'ar-tokens.css',
    'ar-core.css',
    'ar-components.css',
    'ar-pages.css',
    'ar-motion.css',
    'ar-glass.css',
]
BUNDLE_NAME = 'ario.bundle.min.css'
JS_SOURCES = ['ar.js', 'ar-motion.js']
CRITICAL_VIEWPORTS = [(412, 823), (820, 1180), (1366, 900)]
CRITICAL_MARKER = 'data-ar-critical'


# ---------------------------------------------------------------------------
# Hashing helpers (shared with the guard test)
# ---------------------------------------------------------------------------
def _sha(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def css_bundle_hash() -> str:
    h = hashlib.sha256()
    for name in CSS_SOURCES:
        h.update(name.encode())
        h.update((CSS_DIR / name).read_bytes())
    return h.hexdigest()


def critical_hash() -> str:
    """Hash of every input that influences the extracted critical CSS."""
    h = hashlib.sha256()
    h.update(css_bundle_hash().encode())
    h.update(Path(__file__).read_bytes())
    h.update(json.dumps(CRITICAL_VIEWPORTS).encode())
    return h.hexdigest()


def js_source_hash(name: str) -> str:
    return _sha((JS_DIR / name).read_bytes())


# ---------------------------------------------------------------------------
# Conservative CSS minifier
# ---------------------------------------------------------------------------
_GROUP_AT_RULES = (
    '@media', '@supports', '@layer', '@container', '@scope', '@starting-style',
    '@keyframes', '@-webkit-keyframes', '@document',
)


def _compact_prelude(prelude: str) -> str:
    text = re.sub(r'\s+', ' ', prelude).strip()
    if not text:
        return text
    # Spaces around selector combinators are optional; ``+``/``~`` never carry
    # meaning with surrounding whitespace in selectors or media features.
    text = re.sub(r'\s*([,>+~])\s*', r'\1', text)
    text = re.sub(r'\(\s+', '(', text)
    text = re.sub(r'\s+\)', ')', text)
    # Media features: (min-width: 600px) -> (min-width:600px)
    text = re.sub(r'\(\s*([-\w]+)\s*:\s*', r'(\1:', text)
    return text


def _compact_value(value: str) -> str:
    """Collapse whitespace in a declaration value without touching strings."""
    out = []
    i, n = 0, len(value)
    quote = ''
    while i < n:
        ch = value[i]
        if quote:
            out.append(ch)
            if ch == '\\' and i + 1 < n:
                out.append(value[i + 1])
                i += 2
                continue
            if ch == quote:
                quote = ''
            i += 1
            continue
        if ch in '"\'':
            quote = ch
            out.append(ch)
            i += 1
            continue
        if ch.isspace():
            if out and out[-1] != ' ':
                out.append(' ')
            i += 1
            continue
        if ch == ',':
            while out and out[-1] == ' ':
                out.pop()
            out.append(',')
            i += 1
            continue
        out.append(ch)
        i += 1
    text = ''.join(out).strip()
    text = re.sub(r'\s*!\s*important', '!important', text)
    return text


def minify_css(css: str) -> str:
    out: list[str] = []
    i, n = 0, len(css)
    # Each stack entry tells whether the open block holds declarations.
    stack: list[bool] = []
    buf: list[str] = []          # current prelude / declaration text
    mode = 'prelude'             # prelude | decl-name | decl-value
    decl_name = ''
    skip_charset = False

    def current_block_is_decl() -> bool:
        return bool(stack) and stack[-1]

    def flush_prelude_open() -> None:
        nonlocal buf, mode
        prelude = _compact_prelude(''.join(buf))
        buf = []
        if not prelude:
            return
        low = prelude.lower()
        if low.startswith('@charset'):
            return
        is_decl = not low.startswith(_GROUP_AT_RULES)
        stack.append(is_decl)
        out.append(prelude)
        out.append('{')
        mode = 'decl-name' if is_decl else 'prelude'

    while i < n:
        ch = css[i]
        # Strings
        if ch in '"\'':
            j = i + 1
            while j < n:
                if css[j] == '\\':
                    j += 2
                    continue
                if css[j] == ch:
                    j += 1
                    break
                j += 1
            buf.append(css[i:j])
            i = j
            continue
        # Comments
        if ch == '/' and i + 1 < n and css[i + 1] == '*':
            end = css.find('*/', i + 2)
            i = n if end == -1 else end + 2
            continue
        # url(...) - copy verbatim so slashes/spaces inside survive
        if ch in 'uU' and css[i:i + 4].lower() == 'url(' and not (buf and (buf[-1].isalnum() or buf[-1] in '-_')):
            j = i + 4
            quote = ''
            while j < n:
                c = css[j]
                if quote:
                    if c == '\\':
                        j += 2
                        continue
                    if c == quote:
                        quote = ''
                elif c in '"\'':
                    quote = c
                elif c == ')':
                    j += 1
                    break
                j += 1
            buf.append(css[i:j])
            i = j
            continue

        if mode == 'prelude':
            if ch == '{':
                flush_prelude_open()
            elif ch == '}':
                # Close a grouping block (@media/@supports/@keyframes) whose
                # body was being parsed in prelude mode.
                buf = []
                if stack:
                    stack.pop()
                    out.append('}')
                    mode = 'decl-name' if current_block_is_decl() else 'prelude'
            elif ch == ';':
                # at-statement such as @charset "..."; -> drop
                buf = []
            else:
                buf.append(ch)
            i += 1
            continue

        # Declaration context ------------------------------------------------
        if mode == 'decl-name':
            if ch == ':':
                decl_name = ''.join(buf).strip()
                buf = []
                mode = 'decl-value'
            elif ch == '}':
                # defensive: close block
                buf = []
                if stack:
                    stack.pop()
                out.append('}')
                mode = 'decl-name' if current_block_is_decl() else 'prelude'
            elif ch == '{':
                # nested selector inside a declaration block (CSS nesting)
                # should not happen in these sources; fall back to prelude.
                buf = []
                flush_prelude_open()
            else:
                buf.append(ch)
            i += 1
            continue

        if mode == 'decl-value':
            if ch == ';' or ch == '}':
                value = _compact_value(''.join(buf))
                buf = []
                if decl_name:
                    out.append(decl_name)
                    out.append(':')
                    out.append(value)
                    if ch == ';':
                        out.append(';')
                decl_name = ''
                if ch == ';':
                    mode = 'decl-name'
                else:
                    if stack:
                        stack.pop()
                    out.append('}')
                    mode = 'decl-name' if current_block_is_decl() else 'prelude'
            else:
                buf.append(ch)
            i += 1
            continue

    result = ''.join(out)
    result = result.replace(';}', '}')
    return result


# ---------------------------------------------------------------------------
# Bundle + JS builds
# ---------------------------------------------------------------------------
def build_css_bundle() -> Path:
    parts = []
    for idx, name in enumerate(CSS_SOURCES):
        css = (CSS_DIR / name).read_text(encoding='utf-8')
        mini = minify_css(css)
        if idx == 0:
            mini = '@charset "UTF-8";' + mini
        parts.append(mini)
    banner = f'/*! Ario design system bundle | src-sha256:{css_bundle_hash()} */\n'
    target = CSS_DIR / BUNDLE_NAME
    target.write_text(banner + '\n'.join(parts) + '\n', encoding='utf-8', newline='\n')
    return target


def _esbuild() -> list[str] | None:
    exe = shutil.which('esbuild')
    if exe:
        return [exe]
    npx = shutil.which('npx.cmd') or shutil.which('npx')
    if npx:
        return [npx, '--yes', 'esbuild']
    return None


def build_js() -> list[Path]:
    cmd = _esbuild()
    if not cmd:
        raise SystemExit('esbuild is required to minify JS (npm/npx not found).')
    built = []
    for name in JS_SOURCES:
        src = JS_DIR / name
        out = JS_DIR / name.replace('.js', '.min.js')
        banner = f'/*! {name} | src-sha256:{js_source_hash(name)} */'
        subprocess.run(
            cmd + [str(src), '--minify', '--target=es2018',
                   '--legal-comments=none', f'--banner:js={banner}',
                   f'--outfile={out}'],
            check=True, cwd=str(ROOT), stdout=subprocess.DEVNULL,
        )
        built.append(out)
    return built


# ---------------------------------------------------------------------------
# Critical CSS extraction (Playwright/Chromium)
# ---------------------------------------------------------------------------
# Above-the-fold pages whose DOM shapes the critical rules. Authenticated
# pages are included when a throw-away local probe user can be created.
_EXTRACT_MATCH_JS = r"""
async ({hrefs, tree}) => {
  // Load the source stylesheets in cascade order, independent of what the
  // template currently links to (inline critical CSS / async bundle).
  document.querySelectorAll('link[rel="stylesheet"], style[data-ar-critical]').forEach((l) => l.remove());
  await Promise.all(hrefs.map((href) => new Promise((resolve, reject) => {
    const l = document.createElement('link');
    l.rel = 'stylesheet';
    l.href = href;
    l.onload = resolve;
    l.onerror = () => reject(new Error('failed to load ' + href));
    document.head.appendChild(l);
  })));

  const sheets = [...document.styleSheets].filter(
    (s) => s.href && s.href.indexOf('/static/assets/css/') !== -1
  );

  const splitSelectorList = (text) => {
    const parts = [];
    let depth = 0, quote = '', start = 0;
    for (let i = 0; i < text.length; i++) {
      const c = text[i];
      if (quote) {
        if (c === '\\') { i++; continue; }
        if (c === quote) quote = '';
        continue;
      }
      if (c === '"' || c === "'") { quote = c; continue; }
      if (c === '(' || c === '[') depth++;
      else if (c === ')' || c === ']') depth--;
      else if (c === ',' && depth === 0) {
        parts.push(text.slice(start, i).trim());
        start = i + 1;
      }
    }
    parts.push(text.slice(start).trim());
    return parts.filter(Boolean);
  };

  function serialize(rules, prefix, sheetIdx) {
    const arr = [];
    for (let i = 0; i < rules.length; i++) {
      const r = rules[i];
      const id = sheetIdx + ':' + prefix + i;
      const t = r.type; // 1 style, 4 media, 5 font-face, 7 keyframes, 12 supports
      if (t === 1) {
        const full = r.cssText;
        arr.push({
          id, t: 1, sels: splitSelectorList(r.selectorText),
          body: full.slice(full.indexOf('{')),
        });
      } else if (t === 4 || t === 12) {
        arr.push({
          id, t, cond: r.conditionText,
          children: serialize(r.cssRules, prefix + i + '.', sheetIdx),
        });
      } else if (t !== 5 && t !== 7 && r.cssRules) {
        const full = r.cssText;
        arr.push({
          id, t: 99, prelude: full.slice(0, full.indexOf('{')),
          children: serialize(r.cssRules, prefix + i + '.', sheetIdx),
        });
      } else {
        arr.push({ id, t, css: r.cssText });
      }
    }
    return arr;
  }

  if (!tree) tree = sheets.map((s, idx) => serialize(s.cssRules, '', idx));

  // Elements intersecting the first viewport (horizontal check keeps
  // off-canvas drawers out).
  const foldH = window.innerHeight * 1.02;
  const foldW = window.innerWidth;
  const fold = new Set([document.documentElement, document.body]);
  const hidden = [];
  for (const el of document.body.querySelectorAll('*')) {
    const r = el.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) { hidden.push(el); continue; }
    if (r.bottom <= 0 || r.top >= foldH) continue;
    if (r.right <= 0 || r.left >= foldW) continue;
    fold.add(el);
  }
  // Elements hidden at this viewport (display:none) have no box, yet the rule
  // that hides them must be part of the critical CSS. Inherit membership from
  // the nearest rendered ancestor when that ancestor is above the fold.
  for (const el of hidden) {
    let parent = el.parentElement;
    while (parent && parent !== document.body && parent !== document.documentElement) {
      const pr = parent.getBoundingClientRect();
      if (pr.width !== 0 || pr.height !== 0) {
        if (fold.has(parent)) fold.add(el);
        break;
      }
      parent = parent.parentElement;
    }
  }

  const PSEUDO_RE = /::?(before|after|first-line|first-letter|placeholder|selection|marker|backdrop|file-selector-button|-webkit-[\w-]+|-moz-[\w-]+|-ms-[\w-]+|-o-[\w-]+)/gi;
  // Theme attributes are treated as transparent so both the dark and light
  // variants of a rule are captured regardless of the current page theme.
  const THEME_NOT_RE = /:not\(\[\s*data-theme\s*=\s*["']?(?:light|dark)["']?\s*\]\)/g;
  const THEME_ATTR_RE = /\[\s*data-theme\s*=\s*["']?(?:light|dark)["']?\s*\]/g;

  function selectorMatches(sel) {
    let s = sel.replace(PSEUDO_RE, '').replace(THEME_NOT_RE, '').replace(THEME_ATTR_RE, '');
    if (!s.trim()) return true;
    let nodes;
    try { nodes = document.querySelectorAll(s); } catch (e) { return false; }
    for (const el of nodes) if (fold.has(el)) return true;
    return false;
  }

  function mediaActive(cond) {
    if (/prefers-color-scheme|prefers-reduced-motion/.test(cond)) return true;
    if (/\bprint\b/.test(cond)) return false;
    try { return window.matchMedia(cond).matches; } catch (e) { return true; }
  }

  const kept = {};
  function walk(nodes) {
    let any = false;
    for (const n of nodes) {
      let keep = false;
      if (n.t === 1) {
        const hits = [];
        for (let i = 0; i < n.sels.length; i++) if (selectorMatches(n.sels[i])) hits.push(i);
        if (hits.length) { kept[n.id] = hits; keep = true; }
      } else if (n.t === 5 || n.t === 7) { kept[n.id] = true; keep = true; }
      else if (n.t === 4) { if (mediaActive(n.cond)) keep = walk(n.children); }
      else if (n.t === 12) {
        let ok = true;
        try { ok = CSS.supports(n.cond); } catch (e) { ok = true; }
        if (ok) keep = walk(n.children);
      } else if (n.t === 99) keep = walk(n.children);
      if (keep) any = true;
    }
    return any;
  }
  tree.forEach(walk);
  return {tree, kept};
}
"""


def _launch_chromium(p):
    """Launch Playwright's Chromium, falling back to any locally installed
    build when the exact revision Playwright expects is missing."""
    exe = os.environ.get('AR_CHROMIUM', '').strip()
    if not exe:
        local = Path(os.environ.get('LOCALAPPDATA', Path.home() / 'AppData' / 'Local'))
        base = local / 'ms-playwright'
        if base.exists():
            for pattern in (
                'chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe',
                'chromium-*/chrome-win64/chrome.exe',
            ):
                hits = sorted(base.glob(pattern))
                if hits:
                    exe = str(hits[-1])
                    break
    if exe and Path(exe).exists():
        return p.chromium.launch(headless=True, executable_path=exe)
    return p.chromium.launch(headless=True)


def _free_port() -> int:
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()
    return port


def _start_devserver(port: int) -> subprocess.Popen:
    env = dict(os.environ)
    env['DEBUG'] = 'True'
    env.setdefault('DB_ENGINE', 'sqlite3')
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / 'tools' / 'devserver.py'), str(port)],
        cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    url = f'http://127.0.0.1:{port}/'
    deadline = time.time() + 40
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return proc
        except Exception:
            time.sleep(0.4)
    proc.terminate()
    raise SystemExit('dev server did not start in time')


def _probe_session():
    """Create a throw-away local user with one cart item so authenticated
    pages (cart, checkout, dashboard) are covered too. Returns
    ``(sessionid or None, cleanup)``."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Ario_Shop.settings')
    os.environ.setdefault('DB_ENGINE', 'sqlite3')
    try:
        import django
        django.setup()
        from django.contrib.auth import get_user_model
        from django.test import Client
        from Products_Module.models import Product
    except Exception as exc:
        print(f'  (authenticated pages skipped: {exc})')
        return None, lambda: None

    user_model = get_user_model()
    username = '_crit_probe'

    def cleanup():
        try:
            user_model.objects.filter(username=username).delete()
        except Exception:
            pass

    cleanup()
    user = user_model.objects.create_user(
        username=username, email='crit-probe@example.com', password='CritProbe!2026x')
    client = Client()
    client.force_login(user, backend='django.contrib.auth.backends.ModelBackend')
    for product in Product.objects.filter(is_active=True, stock__gt=0)[:10]:
        client.post(f'/cart/add/{product.pk}/', {'quantity': 1},
                    HTTP_X_REQUESTED_WITH='XMLHttpRequest', HTTP_HOST='127.0.0.1')
        if client.session.get('cart'):
            break
    sid = client.cookies.get('sessionid')
    return (sid.value if sid else None), cleanup


def _critical_pages(port: int, has_session: bool):
    import urllib.parse
    base = f'http://127.0.0.1:{port}'
    html = urllib.request.urlopen(base + '/', timeout=10).read().decode('utf-8', 'ignore')
    product = re.search(r'href="(/shop/(?!category/|search/)[^"/?#]+/)"', html)
    category = re.search(r'href="(/shop/category/[^"/?#]+/)"', html)
    pages = [('/', False), ('/shop/', False)]
    if category:
        pages.append((category.group(1), False))
    if product:
        pages.append((product.group(1), False))
    pages += [
        ('/shop/search/?q=' + urllib.parse.quote('شلوار'), False),
        ('/cart/empty/', False),
        ('/Contact_us/', False),
        ('/About_us/', False),
        ('/accounts/login/', False),
        ('/accounts/forget-password/', False),
    ]
    if has_session:
        pages += [('/cart/', True), ('/cart/checkout/', True), ('/accounts/dashboard/', True)]
    return pages


def _emit(tree, kept: dict) -> str:
    out = []
    for n in tree:
        t = n['t']
        if t in (4, 12, 99):
            # Grouping rules are kept when at least one child survived.
            inner = _emit(n['children'], kept)
            if not inner:
                continue
            if t == 4:
                out.append('@media ' + n['cond'] + '{' + inner + '}')
            elif t == 12:
                out.append('@supports ' + n['cond'] + '{' + inner + '}')
            else:
                out.append(n['prelude'] + '{' + inner + '}')
            continue
        if n['id'] not in kept:
            continue
        if t == 1:
            # Keep only the selectors that matched the first viewport somewhere,
            # so grouped rules do not drag in every unrelated component.
            hits = kept[n['id']]
            if isinstance(hits, (list, set)):
                sels = [n['sels'][i] for i in sorted(hits) if 0 <= i < len(n['sels'])]
                out.append(','.join(sels) + n['body'])
            else:
                out.append(','.join(n['sels']) + n['body'])
        elif t == 5 or t == 7:
            out.append(n['css'])
    return ''.join(out)


def build_critical_css() -> str:
    try:
        from playwright.sync_api import sync_playwright
    except Exception as exc:  # pragma: no cover - dev tool
        raise SystemExit(f'Playwright is required for the critical CSS pass: {exc}')

    # Pages rendered during extraction call {% critical_css %}; make sure the
    # file exists even on a clean checkout so the dev server can serve them.
    if not CRITICAL_FILE.exists():
        CRITICAL_FILE.write_text(
            f'/*! ar-critical sha256:{critical_hash()} assets:0000000000 */\n',
            encoding='utf-8',
        )
    port = _free_port()
    server = _start_devserver(port)
    sessionid, cleanup = _probe_session()
    try:
        base = f'http://127.0.0.1:{port}'
        pages = _critical_pages(port, bool(sessionid))
        with sync_playwright() as p:
            browser = _launch_chromium(p)
            try:
                hrefs = [f'/static/assets/css/{name}?crit=1' for name in CSS_SOURCES]
                tree = None
                kept_all: dict = {}
                for width, height in CRITICAL_VIEWPORTS:
                    for path, needs_auth in pages:
                        ctx = browser.new_context(
                            viewport={'width': width, 'height': height},
                            device_scale_factor=1, color_scheme='light',
                        )
                        if needs_auth and sessionid:
                            ctx.add_cookies([{'name': 'sessionid', 'value': sessionid, 'url': base}])
                        page = ctx.new_page()
                        try:
                            page.goto(base + path, wait_until='load', timeout=30000)
                            result = page.evaluate(_EXTRACT_MATCH_JS, {'hrefs': hrefs, 'tree': tree})
                        except Exception as exc:
                            print(f'  skip {path} @{width}px: {exc}')
                            ctx.close()
                            continue
                        if tree is None:
                            tree = result['tree']
                        for rid, hits in result['kept'].items():
                            if isinstance(hits, list):
                                kept_all.setdefault(rid, set()).update(hits)
                            else:
                                kept_all[rid] = hits
                        ctx.close()
                raw = _emit([node for sheet in tree for node in sheet], kept_all)
            finally:
                browser.close()
    finally:
        cleanup()
        server.terminate()
        try:
            server.wait(timeout=10)
        except Exception:
            server.kill()

    mini = minify_css(raw)
    # The rules are inlined into the HTML document, where relative url("../...")
    # paths would resolve against the page URL. Replace them with a placeholder
    # that {% critical_css %} resolves through the staticfiles storage, so the
    # inlined URLs are identical to the ones the bundle/preload tags request
    # (hashed in production, plain in development) and no font is fetched twice.
    mini = re.sub(r'url\((["\']?)\.\./', r'url(\1__AR_STATIC__assets/', mini)
    referenced = sorted(set(re.findall(r'__AR_STATIC__([A-Za-z0-9_./-]+)', mini)))
    fp = hashlib.sha256()
    for rel in referenced:
        fp.update(rel.encode())
        fp.update((ROOT / 'static' / rel).read_bytes())
    assets_version = fp.hexdigest()[:10]
    digest = critical_hash()
    header = f'/*! ar-critical sha256:{digest} assets:{assets_version} */'
    CRITICAL_FILE.write_text(header + '\n' + mini + '\n', encoding='utf-8', newline='\n')
    return header + '\n' + mini


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--no-critical', action='store_true', help='skip critical CSS extraction')
    parser.add_argument('--no-js', action='store_true', help='skip JS minification')
    parser.add_argument('--check', action='store_true', help='only verify artefacts are fresh')
    args = parser.parse_args()

    if args.check:
        problems = []
        bundle = CSS_DIR / BUNDLE_NAME
        if not bundle.exists() or f'src-sha256:{css_bundle_hash()}' not in bundle.read_text(encoding='utf-8')[:200]:
            problems.append('CSS bundle is stale: run python tools/build_assets.py')
        if not CRITICAL_FILE.exists() or f'sha256:{critical_hash()}' not in CRITICAL_FILE.read_text(encoding='utf-8')[:200]:
            problems.append('Critical CSS is stale: run python tools/build_assets.py')
        for name in JS_SOURCES:
            out = JS_DIR / name.replace('.js', '.min.js')
            if not out.exists() or f'src-sha256:{js_source_hash(name)}' not in out.read_text(encoding='utf-8')[:200]:
                problems.append(f'{out.name} is stale: run python tools/build_assets.py')
        if problems:
            print('\n'.join(problems))
            raise SystemExit(1)
        print('Assets are fresh.')
        return

    bundle = build_css_bundle()
    print(f'CSS bundle: {bundle.relative_to(ROOT)} ({bundle.stat().st_size:,} bytes)')
    if not args.no_js:
        for out in build_js():
            print(f'JS minified: {out.relative_to(ROOT)} ({out.stat().st_size:,} bytes)')
    if not args.no_critical:
        text = build_critical_css()
        print(f'Critical CSS: {CRITICAL_FILE.relative_to(ROOT)} ({len(text):,} bytes)')


if __name__ == '__main__':
    main()
