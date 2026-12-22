"""Build offline with and without key art. First run needs npm's registry or a warm cache."""

from base64 import b64encode
import hashlib
import html
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_offline import package


class OfflineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as tmp:
            cls.dev = []
            for args in ([], ['--no-art']):
                dest = Path(tmp) / 'dev.html'
                subprocess.run([sys.executable, 'scripts/build_game.py', 'assets/themes/cloudsword.js',
                                str(dest), *args], cwd=ROOT, check=True)
                cls.dev.append(dest.read_text(encoding='utf-8'))

    def test_bundle(self):
        painted, live = self.dev
        self.assertIn('window.__ART=', painted)
        self.assertNotIn('window.__ART=', live)
        for index, dev in enumerate(self.dev):
            page, notices = package(dev, cache_only=bool(index))
            self.assertNotRegex(page, r'importmap|cdn\.jsdelivr\.net|__game|<script\s+[^>]+>')
            self.assertIn("connect-src 'none'", page)
            self.assertIn("default-src 'none'", page)
            self.assertIn('boot-failure', page)
            self.assertIn(html.escape(notices), page)
            for author in ['three.js authors', 'Frank Force', 'Lucide Contributors', 'Cole Bemis']:
                self.assertIn(author, notices)
            self.assertEqual(re.findall(r'window\.__ART=(.*?)</script>', dev),
                             re.findall(r'window\.__ART=(.*?)</script>', page))
            scripts = re.findall(r'<script>(.*?)</script>', page, re.S)
            self.assertEqual(len(scripts), 3 - index)
            for body in scripts:
                digest = b64encode(hashlib.sha256(body.encode()).digest()).decode()
                self.assertIn(f"'sha256-{digest}'", page)
                subprocess.run(['node', '--check', '-'], input=body.encode(), check=True)
        self.assertEqual(package(live, cache_only=True), (page, notices))

    def test_reject_stale_or_remote_input(self):
        page = self.dev[0]
        for unsafe in (page.replace('three@0.170.0', 'three@0.171.0'),
                       page.replace('window.__game=API;', ''),
                       page.replace('<body>', '<body><script src="tools.js"></script>'),
                       page.replace('window.THEME', 'const url="https://example.org/a";window.THEME', 1)):
            with self.assertRaises(ValueError):
                package(unsafe)


if __name__ == '__main__':
    unittest.main()
