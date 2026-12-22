#!/usr/bin/env python3
"""Create an editable gate shooter from a one-line brief plus optional agent-authored JSON."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
STARTER = HERE.parent / 'assets' / 'starter'
PRESETS = json.loads((STARTER / 'directions.json').read_text(encoding='utf-8'))
PILOTS = {'reef': 'sub', 'orbit': 'jet', 'pastry': 'tart'}
WORDS = {
    'reef': r'深海|水下|海底|海洋|珊瑚|海溝|潛艇|章魚|小鯨|水母|reef|ocean|aquatic|underwater|submarine|octopus',
    'orbit': r'宇宙|太空|星際|星球|銀河|飛船|飛梭|星環|機甲|星艦|space|orbit|galaxy|starship|mecha',
    'pastry': r'糖果|甜點|蛋糕|奶油|糖霜|甜甜圈|烘焙|甜品|餅乾|candy|cake|cookie|pastry|dessert'
}
ROLE = ('直射', '扇形彈', '突進', '盾牌與落點炮擊', '瞬移連射', '裝甲與修復')
FAMILIES = tuple(PRESETS)
ENUM = {'world': FAMILIES, 'foes': FAMILIES, 'pilot': tuple(PILOTS.values()), 'pace': ('easy', 'normal', 'hard')}
LIMITS = {'title': 8, 'titleEn': 28, 'hero': 12, 'unit': 6, 'currency': 4, 'special': 4, 'mission': 22,
          'weapons': 6, 'enemies': 9, 'bosses': 10, 'regions': 10}


def validate(d):
    """Plain text and data only. The HTML builder also scans title and search metadata."""
    for key, values in ENUM.items():
        if d[key] not in values:
            raise ValueError(f'{key} must be one of {values}')
    if not isinstance(d['gameId'], str) or not re.fullmatch('[a-z][a-z0-9]{2,47}', d['gameId']):
        raise ValueError('gameId needs 3–48 lowercase letters/digits starting with a letter')
    for key, example in PRESETS['reef'].items():
        value = d[key]
        if isinstance(example, list):
            if not isinstance(value, list) or len(value) != len(example):
                raise ValueError(f'{key} needs {len(example)} entries')
            values = value
        else:
            values = [value]
        for s in values:
            if not isinstance(s, str) or not s.strip() or len(s) > LIMITS.get(key, 160):
                raise ValueError(f'{key} needs plain text, 1–{LIMITS.get(key, 160)} characters')
            if any(ch in '<>&' or unicodedata.category(ch)[0] == 'C' for ch in s):
                raise ValueError(f'unsafe character in {key}')
            if key == 'colors' and not re.fullmatch(r'#[a-fA-F0-9]{6}', s):
                raise ValueError('colors must be #RRGGBB')
            if key in ('title', 'titleEn') and not re.fullmatch(r'[\w ·.-]+', s):
                raise ValueError(f'{key} may contain letters, digits, spaces, · . _ -')


def direction(prompt, patch):
    prompt = unicodedata.normalize('NFC', prompt).strip()
    if not 1 <= len(prompt) <= 500:
        raise ValueError('enter a one-line game description, 1–500 characters')
    if not isinstance(patch, dict):
        raise ValueError('direction must be a JSON object')
    unknown = set(patch) - set(PRESETS['reef']) - set(ENUM) - {'gameId'}
    if unknown:
        raise ValueError(f'unknown direction keys: {sorted(unknown)}')
    scores = {k: len(re.findall(rx, prompt, re.I)) for k, rx in WORDS.items()}
    matched = max(scores, key=scores.get)
    fallback = not scores[matched] and 'world' not in patch
    world = patch.get('world', 'orbit' if fallback else matched)
    if world not in FAMILIES:
        raise ValueError(f'world must be one of {FAMILIES}')
    # A physical pilot and enemy faction can be different from their setting.
    pilot_hint = next((form for form, rx in [('sub', '潛艇|潛水艇|submarine'), ('jet', '飛梭|戰機|starfighter'),
                                            ('tart', r'飛塔|蛋塔|\btart\b')] if re.search(rx, prompt, re.I)), PILOTS[world])
    foe_hint = next((form for form, rx in [('reef', '章魚王|巨鯊|octopus king'), ('orbit', '巡洋艦|cruiser'),
                                           ('pastry', '塔王|馬卡龍伯爵|cake king')] if re.search(rx, prompt, re.I)), world)
    pilot = patch.get('pilot', pilot_hint)
    foes = patch.get('foes', foe_hint)
    if pilot not in ENUM['pilot'] or foes not in FAMILIES:
        raise ValueError('invalid pilot or foes')
    pilot_preset = PRESETS[next(k for k, v in PILOTS.items() if v == pilot)]
    d = dict(PRESETS[world], world=world, pilot=pilot, foes=foes, pace='normal')
    for key in ('hero','unit','silhouette','equipment','materials','rear','colors'):
        d[key] = pilot_preset[key]
    for key in ('enemies','bosses','bossForms'):
        d[key] = PRESETS[foes][key]
    # Extract explicit instructions only. Narrative, bespoke modeling and art still belong to the agent.
    mission = re.search(r'(?:目標|任務)(?:是|為|[：:])?([^，。！？,!?]{2,22})(?:[，。！？,!?]|$)', prompt)
    if mission:
        d['mission'] = mission[1].strip()
        d['opening'] = d['regions'][0] + '傳來訊號。' + d['hero'] + '收到新任務，要在天亮前' + d['mission'] + '。'
        d['ending'] = '最後一道防線解除，任務完成。' + d['unit'] + '在身後重新集結。'
    title = re.search(r'《([^》]+)》', prompt)
    if title:
        d['title'] = title[1].strip()
    if re.search(r'簡單|輕鬆|休閒|新手|\beasy\b|casual', prompt, re.I):
        d['pace'] = 'easy'
    elif re.search(r'硬核|高難|困難|地獄|\bhard\b|hardcore', prompt, re.I):
        d['pace'] = 'hard'
    d.update(patch)
    d.setdefault('gameId', 'gate' + hashlib.sha256(prompt.encode('utf-8')).hexdigest()[:16])
    validate(d)
    return d, fallback


def read_model_data(path):
    """Strict, bounded subset of the engine primitives. Do not evaluate theme code."""
    def unique(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj or k in ('__proto__', 'constructor', 'prototype'):
                raise ValueError('duplicate or reserved model key')
            obj[k] = v
        return obj

    def check(ok, field):
        if not ok:
            raise ValueError(f'invalid model descriptor: {field}')

    def number(n, low=-64, high=64):
        check(type(n) in (int, float) and low <= n <= high and math.isfinite(n), 'number')

    def vector(v, count, low=-64, high=64):
        check(isinstance(v, list) and len(v) == count, 'vector')
        for n in v:
            number(n, low, high)

    def color(c):
        check(isinstance(c, str) and re.fullmatch(r'#[a-fA-F0-9]{6}', c), 'color')

    def motion(a):
        check(isinstance(a, dict) and a, 'animation')
        for k, v in a.items():
            if k in ('swing', 'spin', 'cast', 'turn'):
                vector(v, 3, -720, 720)
            elif k in ('f', 'ph', 'bob', 'pulse'):
                number(v, *{'f': (.01, 12), 'ph': (-12, 12), 'bob': (0, 4), 'pulse': (0, .5)}[k])
            else:
                check(k == 'sync' and type(v) is bool, 'animation field')

    sizes = {'box': 3, 'sphere': 3, 'octa': 3, 'dodeca': 3, 'ico': 3, 'cyl': 3,
             'cone': 2, 'capsule': 2, 'torus': 2, 'cloth': 2, 'tube': 1}
    materials = ('cloth', 'paper', 'silk', 'metal', 'leather', 'gloss', 'wood', 'skin',
                 'fur', 'scale', 'jade', 'crystal', 'stone', 'chitin', 'bone', 'plastic')
    slots = {'player': 1, 'unit': 1, 'gate': 1, 'enemies': 6, 'bosses': 3, 'props': 3}
    budget = 1024

    def recipe(parts, depth=0, copies=1, scale=1):
        nonlocal budget
        check(depth <= 5 and isinstance(parts, list) and 1 <= len(parts) <= 128, 'parts or depth')
        for part in parts:
            check(isinstance(part, dict), 'part')
            shape = part.get('s')
            check(isinstance(shape, str) and shape in (*sizes, 'group', 'loft', 'extrude'), 'shape')
            allowed = {'s', 'c', 'p', 'r', 'a', 'mx', 'sc'}
            if shape != 'group':
                allowed.update(('m', 'rough', 'metal', 'e'))
            if shape in sizes:
                allowed.add('d')
                vector(part.get('d'), sizes[shape], .001, 32)
            if shape in ('extrude', 'tube'):
                allowed.add('pts')
                pts = part.get('pts')
                dim = 2 if shape == 'extrude' else 3
                check(isinstance(pts, list) and (3 if dim == 2 else 2) <= len(pts) <= 32, 'points')
                for pt in pts:
                    vector(pt, dim)
                check(len({tuple(pt) for pt in pts}) == len(pts), 'duplicate point')
                if dim == 2:
                    allowed.add('depth')
                    number(part.get('depth', .1), .001, 4)
                    area = sum(x*pts[i-1][1]-y*pts[i-1][0] for i,(x,y) in enumerate(pts))
                    check(abs(area) > 1e-7, 'flat polygon')
            if shape == 'loft':
                allowed.add('sections')
                rows = part.get('sections')
                check(isinstance(rows, list) and 2 <= len(rows) <= 32, 'sections')
                for row in rows:
                    vector(row, 5)
                    for radius in row[3:]:
                        number(radius, .001, 32)
                check(len({tuple(r[:3]) for r in rows}) == len(rows), 'duplicate section')
            check(set(part) <= allowed, 'part field')
            for key in ('p', 'r'):
                if key in part:
                    bound = 64 if key == 'p' else 720
                    vector(part[key], 3, -bound, bound)
            if 'a' in part:
                motion(part['a'])
            check(type(part.get('mx', 0)) in (bool, int) and part.get('mx', 0) in (0, 1), 'mirror')
            count = copies * (2 if part.get('mx') else 1)
            budget -= count
            check(budget >= 0, 'expanded part budget')
            number(part.get('sc', 1), .01, 8)
            combined = scale * part.get('sc', 1)
            number(combined, .001, 16)
            if shape == 'group':
                recipe(part.get('c'), depth+1, count, combined)
            else:
                color(part.get('c'))
                check(part.get('m', 'paper') in materials, 'material')
                for key in ('rough', 'metal', 'e'):
                    if key in part:
                        number(part[key], 0, 1)

    check(path.stat().st_size <= 512 * 1024, 'file size')
    data = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique)
    check(isinstance(data, dict) and data and set(data) <= set(slots), 'model slots')
    for field, value in data.items():
        if slots[field] == 1:
            recipe(value)
        else:
            check(isinstance(value, list) and len(value) == slots[field] and any(value), field)
            for parts in value:
                if parts is not None:
                    recipe(parts)
    return data


def art(d):
    return {'theme': d['title'] + ' · ' + d['mission'], 'subject': d['hero'],
            'silhouette': d['silhouette'], 'equipment': d['equipment'], 'materials': d['materials'],
            'palette': ', '.join(d['colors']), 'pose': '三分之四正面，向畫面左下前進，保留尾部輪廓。',
            'world': d['landscape'], 'rear': d['rear'], 'bossForms': d['bossForms'],
            'regionProps': dict(zip(d['regions'], d['landmarks'])),
            'enemyRoles': [name + ' · ' + role for name, role in zip(d['enemies'], ROLE)],
            'telegraph': '保持中央航道與預警紅圈清楚，蓄力時先收攏，再反向甩出攻擊。'}


def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('prompt', help='one sentence, e.g. 做一款《深海回聲》，駕駛潛艇挑戰章魚王')
    parser.add_argument('out', type=Path, help='new game directory')
    parser.add_argument('--direction', type=Path, help='JSON override or previously generated direction.json')
    parser.add_argument('--models', type=Path, help='JSON part arrays for original characters, props and gate')
    parser.add_argument('--offline', action='store_true', help='also package release.html with local dependencies using npm')
    parser.add_argument('--force', action='store_true', help='replace generated files, including any edits in theme.js')
    args = parser.parse_args()
    try:
        patch = json.loads(args.direction.read_text(encoding='utf-8')) if args.direction else {}
        d, fallback = direction(args.prompt, patch)
        custom = read_model_data(args.models) if args.models else None
        out = args.out
        out.mkdir(parents=True, exist_ok=True)
        files = ['index.html', 'theme.js', 'direction.json', 'brief.json', 'art/prompts.json']
        if custom:
            files.append('models.json')
        if args.offline:
            files.append('release.html')
        if not args.force and any((out / f).exists() for f in files):
            parser.error('output exists; choose another directory or pass --force to overwrite generated files')
        if fallback:
            print('No recognized theme. Building an orbit preview. Supply --direction for the intended world.', file=sys.stderr)
        override = ''
        if custom:
            write_json(out / 'models.json', custom)
            override = ('const custom = ' + json.dumps(custom, allow_nan=False) + ';\n'
                        'for (const slot of ["player","unit","gate"]) if(custom[slot]) models[slot]=custom[slot];\n'
                        'const {foe,scenery}=models;\n'
                        'models.foe=i=>(i<6?custom.enemies?.[i]:custom.bosses?.[i-6])??foe(i);\n'
                        'models.scenery=i=>custom.props?.[i]??scenery(i);\n')
        write_json(out / 'direction.json', d)
        write_json(out / 'brief.json', art(d))
        # Only validated values enter JS. Never splice the original sentence or executable code from JSON.
        serialized = json.dumps(d, ensure_ascii=False, indent=2)
        recipes = '\n'.join((STARTER / f).read_text(encoding='utf-8') for f in ('models.js', 'game.js'))
        # Keep metadata first so build_game.py can read it before the story-card titles.
        identity = ('const identity = {title: ' + json.dumps(d['title'], ensure_ascii=False)
                    + ', titleEn: ' + json.dumps(d['titleEn'], ensure_ascii=False) + '};\n')
        source = ('(() => {\n' + identity + recipes + '\nconst direction = ' + serialized + ';\n'
                  'const models = starterModels(direction);\n'
                  + override + '// Add original mesh overrides here before assembly, e.g. models.player = [...].\n'
                  'window.THEME = starterGame(direction, models);\n'
                  'Object.assign(window.THEME.meta, identity);\n})();\n')
        (out / 'theme.js').write_text(source, encoding='utf-8')
        subprocess.run([sys.executable, str(HERE / 'art_prompts.py'), str(out/'brief.json'), str(out/'art')], check=True)
        subprocess.run([sys.executable, str(HERE / 'build_game.py'), str(out/'theme.js'), str(out/'index.html'), '--no-art'], check=True)
        if args.offline:
            subprocess.run([sys.executable, str(HERE / 'build_offline.py'), str(out/'index.html'), str(out/'release.html')], check=True)
    except (ValueError, OSError, RecursionError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    print(f"{d['title']} · {d['pilot']} / {d['foes']} / {d['world']} · {d['pace']} · live 3D preview, zh-Hant")


if __name__ == '__main__':
    main()
