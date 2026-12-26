#!/usr/bin/env python3
"""Keep the era level where it helped, revert it where it made a case worse (idempotent)."""
import json, os, shutil, glob
OVR = '/home/claude/src/vul4py/dataset/meta_overrides'
RANK = {'OK': 3, 'UNEXPECTED': 2, 'NON_ORACLE': 1.5}   # an exploit that stops discriminating is a regression
def rank(r):
    # a scan whose install failed is the worst outcome, whatever its status label
    return 0.5 if 'Command failed' in str(r.get('error') or '') else RANK.get(r.get('status'), 1)
ERA = ('e0', 'e0b')
def fails(r):
    n = 0
    for k in ('fv_pfes', 'ff_pfes'):
        try:
            p = [int(x) for x in str(r.get(k)).split('/')]
            n += p[1] + p[2]
        except Exception:
            return float('inf')
    return n
for d in sorted(glob.glob('pre_era/*')):
    v = os.path.basename(d)
    rec = json.load(open(f'results/{v}.json'))
    rounds = rec['rounds']
    if rounds[-1].get('round') not in ERA:
        continue
    era = rounds[-1]
    prev = next((r for r in reversed(rounds) if r.get('round') not in ERA), {})
    re_, rp = rank(era), rank(prev)
    worse = re_ < rp or (re_ == rp and re_ >= 1.5 and fails(era) > fails(prev))
    if not worse:
        print(f'[era kept]     {v}: {prev.get("status")} -> {era.get("status")}')
        continue
    shutil.copy(f'{d}/meta.json', f'ws/{v}/meta.json')
    if os.path.exists(f'{d}/override.json'):
        shutil.copy(f'{d}/override.json', f'{OVR}/{v}.json')
    elif os.path.exists(f'{OVR}/{v}.json'):
        os.remove(f'{OVR}/{v}.json')
    for f in os.listdir(d):
        if f.endswith('.junit.xml'):      # auto_skip reads these: they must describe the environment in force
            shutil.copy(f'{d}/{f}', f'ws/{v}/logs/{f}')
    os.makedirs('era_reverted', exist_ok=True)
    open(f'era_reverted/{v}', 'w').write(json.dumps({'era': era, 'prev': prev}))
    rounds.append(dict(prev, round='e0r', note='era reverted (worse): ' + str(era.get('status'))))
    json.dump(rec, open(f'results/{v}.json', 'w'), indent=1)
    print(f'[era REVERTED] {v}: {prev.get("status")} -> {era.get("status")} (fails {fails(prev)} -> {fails(era)})')
