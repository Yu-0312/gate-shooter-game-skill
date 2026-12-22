#!/usr/bin/env python3
"""Package a trusted build_game.py page for offline WebGL 2 play or WKWebView."""

import argparse
import base64
import hashlib
import html
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

DEPS = Path(__file__).resolve().with_name('offline')
# Exact shape emitted by build_game.py. Fail on stale engines and QA-instrumented pages.
SCRIPTS = re.compile(
    r'<script>(?P<theme>.*?)</script>\s*'
    r'(?P<art><script>window\.__ART=.*?</script>\s*)?'
    r'<script type="importmap">(?P<map>.*?)</script>\s*'
    r'<script type="module">(?P<module>.*?)</script>\s*</body>\s*</html>\s*$', re.S)
RECOVERY = """<div id="boot-failure" hidden role="alert"
style="position:fixed;inset:0;z-index:999;background:#0a1630;color:#eaf2ff;text-align:center;padding:30vh 20px 0">
<strong>無法啟動遊戲</strong>
<p>請確認裝置支援 WebGL 2，關閉其他使用中的程式後再試一次。</p>
<button class="btn pri" id="boot-reload">重新載入</button>
</div>
<script>
(function () {
  function failed() { document.getElementById('boot-failure').hidden = false; }
  document.getElementById('boot-reload').onclick = function () { location.reload(); };
  window.addEventListener('error', failed);
  document.addEventListener('DOMContentLoaded', function () {
    window.removeEventListener('error', failed);
    if (document.getElementById('loading')) failed();
  });
})();
</script>"""


def bundle(theme, engine, cache_only):
    with tempfile.TemporaryDirectory(prefix='gate-build-') as tmp:
        root = Path(tmp).resolve()
        for name in ('package.json', 'package-lock.json'):
            shutil.copyfile(DEPS / name, root / name)
        subprocess.run(['npm', 'ci', '--ignore-scripts', '--no-fund', '--no-audit',
                        '--offline' if cache_only else '--prefer-offline'], cwd=root, check=True)
        (root / 'theme.js').write_text(theme, encoding='utf-8')
        (root / 'engine.js').write_text("import './theme.js';\n" + engine, encoding='utf-8')
        subprocess.run(['node', 'node_modules/esbuild/bin/esbuild', 'engine.js',
                        '--bundle', '--minify', '--charset=utf8', '--target=es2020',
                        '--legal-comments=inline', '--format=iife', '--outfile=game.js'],
                       cwd=root, check=True)
        code = (root / 'game.js').read_text(encoding='utf-8')
        three = (root / 'node_modules/three/LICENSE').read_text(encoding='utf-8')
    notices = 'Three.js r170\n' + three.rstrip() + '\n\n' + (DEPS / 'NOTICES.txt').read_text(encoding='utf-8')
    return code, notices


def package(page, cache_only=False):
    match = SCRIPTS.search(page)
    if (not match or 'window.THEME' not in match['theme']
            or page.lower().count('<script') != 3 + bool(match['art'])):
        raise ValueError('Expected an unmodified development page from build_game.py')
    # Reject remote resources in themes rather than shipping invisible images.
    # A trusted local theme may still emit dynamic markup. The CSP applies at runtime.
    for section in (page[:match.start()], match['theme'], match['art'] or ''):
        if re.search(r"""["'`(]\s*(?:https?:)?//""", section, re.I):
            raise ValueError('Embed remote assets and clear leaderboard.endpoint before packaging')
    imports = json.loads(match['map']).get('imports', {})
    if set(imports) != {'three', 'three/addons/'} or not all('three@0.170.0/' in url for url in imports.values()):
        raise ValueError('Engine import map does not match the pinned Three.js release')
    engine = match['module']
    if engine.count('window.__game=API;') != 1 or 'LB.endpoint' not in engine:
        raise ValueError('Review updated engine debug and leaderboard interfaces first')
    # Keep local scores and theme hooks. Compile out the upload and download paths.
    engine = engine.replace('window.__game=API;', '').replace('LB.endpoint', 'null')
    code, notices = bundle(match['theme'], engine, cache_only)
    if '</script' in code.lower() or '__game' in code or 'cdn.jsdelivr.net' in code:
        raise ValueError('Unexpected script terminator, development API or CDN reference')
    prefix = page[:match.start()]
    art = match['art'] or ''
    scripts = RECOVERY + '\n' + art + '<script>' + code + '</script>'
    # Allow only these inline scripts. Keep data images, generated poster blobs and inline UI styles.
    hashes = []
    for body in re.findall(r'<script>(.*?)</script>', scripts, re.S):
        digest = hashlib.sha256(body.encode('utf-8')).digest()
        hashes.append("'sha256-" + base64.b64encode(digest).decode('ascii') + "'")
    policy = ("default-src 'none'; connect-src 'none'; img-src data: blob:; style-src 'unsafe-inline'; "
              "base-uri 'none'; form-action 'none'; script-src " + ' '.join(hashes))
    header = '<meta http-equiv="Content-Security-Policy" content="' + policy + '">\n<link rel="icon" href="data:,">'
    charset = '<meta charset="utf-8">'
    if charset not in prefix:
        raise ValueError('Missing UTF-8 header')
    prefix = prefix.replace(charset, charset + '\n' + header, 1)
    credits = '<pre hidden id="third-party-notices">' + html.escape(notices) + '</pre>'
    return prefix + credits + '\n' + scripts + '\n</body>\n</html>\n', notices


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('input', type=Path)
    ap.add_argument('output', type=Path)
    ap.add_argument('--notices', type=Path, help='write an extra UTF-8 copy for native apps')
    ap.add_argument('--cache-only', action='store_true', help='forbid registry access during npm ci')
    args = ap.parse_args()
    paths = [path.resolve() for path in (args.input, args.output, args.notices) if path]
    if len(paths) != len(set(paths)):
        ap.error('Input, output and optional notices must use different paths')
    try:
        page, notices = package(args.input.read_text(encoding='utf-8'), args.cache_only)
        for path, text in [(args.output, page), (args.notices, notices)]:
            if path:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(text.encode('utf-8'))
                print(f'wrote {path} ({path.stat().st_size:,} bytes)')
    except (OSError, ValueError, subprocess.CalledProcessError) as err:
        ap.error(str(err))


if __name__ == '__main__':
    main()
