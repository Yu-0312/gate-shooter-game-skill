#!/usr/bin/env python3
"""Inject a THEME file into the engine template and write a single, self-contained game HTML.

usage: build_game.py THEME.js OUT.html [--engine path/to/engine.html] [--art DIR | --no-art]

If THEME.art/ exists next to the theme (made by scripts/key_art.py), its key art is embedded: the home screen then shows the
painted still, the hero cut-out and the gold logo instead of the live 3D scene.

THEME.js must assign `window.THEME = {...};` (optionally followed by more code).
The engine is never edited per game; everything game-specific lives in THEME.js.
"""
import argparse, base64, json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_ENGINE = HERE.parent / "assets" / "engine.html"
MARK = "/*__THEME__*/"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("theme")
    ap.add_argument("out")
    ap.add_argument("--engine", default=str(DEFAULT_ENGINE))
    ap.add_argument("--art", help="key art folder (default: THEME.art next to the theme)")
    ap.add_argument("--no-art", action="store_true", help="build without the key art (live 3D home screen)")
    a = ap.parse_args()

    engine = pathlib.Path(a.engine).read_text(encoding="utf-8")
    theme = pathlib.Path(a.theme).read_text(encoding="utf-8")
    if MARK not in engine:
        sys.exit(f"engine has no {MARK} marker: {a.engine}")
    if "window.THEME" not in theme:
        sys.exit("theme file must assign window.THEME = {...}")
    if "</script" in theme.lower():
        sys.exit("theme must not contain a </script> tag")

    kit = (HERE.parent / "assets" / "character-kit.js").read_text(encoding="utf-8")
    html = engine.replace(MARK, kit + "\n" + theme.strip() + "\n", 1)
    art = None if a.no_art else pathlib.Path(a.art) if a.art else pathlib.Path(a.theme).with_suffix(".art")
    if art and (art / "art.json").exists():
        url = lambda f: "data:image/webp;base64," + base64.b64encode((art / f).read_bytes()).decode()
        data = {"land": url("land.webp"), "port": url("port.webp"), "hero": url("hero.webp"), "logo": url("logo.webp") if (art / "logo.webp").exists() else "", "vil": url("vil.webp") if (art / "vil.webp").exists() else "",
                "meta": json.loads((art / "art.json").read_text())}
        if (art / "vista.webp").is_file():
            data["vista"] = url("vista.webp")
        tag = "<script>window.__ART=" + json.dumps(data) + ";</script>\n"
        html = html.replace("<script type=\"importmap\">", tag + "<script type=\"importmap\">", 1)
        print(f"key art: {art} embedded")
    m = re.search(r"title\s*:\s*['\"]([^'\"]+)['\"]", theme)
    if m:  # nice <title> before JS runs (for link previews)
        html = html.replace("<title>Game</title>", f"<title>{m.group(1)}</title>", 1)
    def meta(key):
        mm = re.search(key + r"\s*:\s*['\"]([^'\"]+)['\"]", theme)
        return mm.group(1) if mm else ""
    search = meta("search") or (
        f"{meta('title')} {meta('titleEn')}: a stylized-realistic 3D gate-runner lane shooter played in the browser, with sculpted characters and enemies that fire back. "
        "The player slides left and right across a long bridge, passes through number gates to grow a squad, "
        "auto-fires at waves of enemies, defends left and right lines, and fights bosses with upgrade picks, "
        "an ultimate skill, combo scoring and a leaderboard.")
    search = search.replace('"', "'").replace("<", "").replace(">", "")[:590]
    html = html.replace("__SEARCH__", search, 1)
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out} ({len(html)//1024} KB)")


if __name__ == "__main__":
    main()
