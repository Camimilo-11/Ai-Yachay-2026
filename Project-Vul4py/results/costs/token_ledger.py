"""Token ledger and cost: every model call of the study, from the frozen logs, priced at the official list prices.
Writes results/costs/token_ledger.csv (stage, source, model, calls, input_tokens, output_tokens, cost_usd).
Output tokens include the model's reasoning (thinking) tokens as each API reports them. Cost = tokens x the
standard list price of PRICES below (no cache discount, no batch), applying each provider's per-request tier
when the log has per-request counts (Claude Haiku 5.5 above 100K input tokens; OpenAI above 272K). DeepSeek is
priced at its peak-hour rate (an upper bound: off-peak is half). Claude models ran through a subscription;
their cost is the API price they would have had. Local and free-tier models cost 0.
Run from the repository root: python3 results/costs/token_ledger.py"""
import csv, glob, json, os, tarfile, collections
# USD per 1M tokens (input, output), standard tier; official pages read on 2 December 2026:
# platform.claude.com/docs/en/about-claude/pricing, developers.openai.com/api/docs/pricing,
# api-docs.deepseek.com/quick_start/pricing
PRICES = {'claude-opus-5-5': (4.00, 20.00), 'claude-sonnet-5-5': (2.00, 10.00), 'claude-haiku-5-5': (0.10, 0.50),
          'gpt-6.2-sol': (2.00, 10.00), 'gpt-6.1-sol': (2.00, 10.00), 'gpt-6.1-terra': (1.00, 5.00),
          'gpt-6-luna': (0.10, 0.50), 'gpt-5.4-mini': (0.75, 4.50),
          'deepseek-v4-pro': (1.32, 3.96), 'deepseek-flash': (0.30, 1.20),
          'jev-latest': (0.042, 0.0),            # the judge's flat input price, as recorded in its run file
          'poolside/laguna-xs-2.1': (0.0, 0.0),  # NVIDIA API catalog, free tier
          'qwen-vul4py': (0.0, 0.0)}             # local model on the author's PC
LONG = {'claude-haiku-5-5': (100_000, (0.50, 2.50)), 'gpt-6.2-sol': (272_000, (4.00, 15.00)),
        'gpt-6.1-sol': (272_000, (4.00, 15.00)), 'gpt-6.1-terra': (272_000, (2.00, 7.50)),
        'gpt-6-luna': (272_000, (0.20, 0.75))}
def price(model, i, o, per_request):
    pi, po = PRICES[model]
    if per_request and model in LONG and i > LONG[model][0]:
        pi, po = LONG[model][1]
    return (i * pi + o * po) / 1e6
R = collections.defaultdict(lambda: [0, 0, 0, 0.0])  # (stage, source, model) -> calls, in, out, usd
def add(stage, src, model, n, i, o, per_request=True):
    m = model.split(':', 1)[-1]; i = int(i or 0); o = int(o or 0)
    k = (stage, src, m); R[k][0] += n; R[k][1] += i; R[k][2] += o; R[k][3] += price(m, i, o, per_request)
STAGE = {'v0_mvp': '0 pilot (NVIDIA)', 'v2_pilot': '2 components', 'v3_main': '3 main measurement',
         'v4_confirm': '4 evidence and localization', 'v5': '5 cheap model with RAG', 'v5_dev': '5 cheap model with RAG'}
for f in sorted(glob.glob('results/logs/calls/calls_*.csv')):
    tag = os.path.basename(f)[6:-4]
    rows = list(csv.DictReader(open(f)))
    if tag == 'v2_judge_calibration_totals':
        for r in rows: add('2 components', 'juror calibration', r['model'], int(r['calls']), r['input_tokens'], r['output_tokens'], False)
        continue
    for r in rows:
        if r.get('status') not in ('ok', 'refusal'): continue
        add(STAGE[tag], f'calls_{tag}', r['model'], 1, r['input_tokens'], r['output_tokens'])
def members(tgz):
    t = tarfile.open(tgz)
    for m in t.getmembers():
        if m.isfile() and m.name.endswith('.json'):
            yield m.name, json.loads(t.extractfile(m).read())
# multi-agent runs kept as llm_response.json (one per case and condition): every stage with its tokens
for tgz, stage in [('experiments/v5_1_context_cwe/registros_v51.tgz', '5 cheap model with RAG (v5.1)'),
                   ('experiments/v6_newer_models_modeA/registros_v52_modoA.tgz', '6 newer models, Mode A'),
                   ('experiments/v7_evidence_loops/registros_modoCg_local.tgz', '7 local model pilot')]:
    for name, d in members(tgz):
        if not name.endswith('llm_response.json'): continue
        if tgz.endswith('modoCg_local.tgz') and '/local/' not in name: continue
        if not isinstance(d, dict): continue
        for s in (d.get('stages') or {}).values():
            if isinstance(s, dict) and s.get('model') and s.get('input_tokens') is not None:
                add(stage, name.split('/')[-3], s['model'], 1, s.get('input_tokens'), s.get('output_tokens'))
# evidence loops: per-run usage summaries (calls of the correction rounds) and the test writers (poc.json)
for tgz in sorted(glob.glob('experiments/v7_evidence_loops/registros_*.tgz')):
    for name, d in members(tgz):
        base = os.path.basename(name)
        if not isinstance(d, dict): continue
        if base.endswith('_summary.json') and isinstance(d.get('usage'), dict) and 'local' not in name:
            for m, u in d['usage'].items():
                add('7 evidence loops', name.split('/')[-2] + ' loop', m, u.get('calls', 0), u.get('input_tokens'), u.get('output_tokens'), False)
        if base == 'poc.json' and d.get('model') and d.get('input_tokens') is not None and '/local/' not in name:
            add('7 evidence loops', name.split('/')[-3] + ' tests', d['model'], 1, d.get('input_tokens'), d.get('output_tokens'))
# JEV judge (input tokens only, flat price)
for name, d in members('experiments/v6_newer_models_modeA/jev/registros_jev.tgz'):
    if name.endswith('jev_run.json'):
        add('6 newer models, Mode A', 'JEV judge', 'jev-latest', 0, d.get('input_tokens_total'), 0, False)
with open('results/costs/token_ledger.csv', 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['stage', 'source', 'model', 'calls', 'input_tokens', 'output_tokens', 'cost_usd'])
    for k in sorted(R): w.writerow([*k, *R[k][:3], round(R[k][3], 4)])
tot = collections.defaultdict(lambda: [0, 0, 0, 0.0])
for (s, src, m), v in R.items():
    for i in range(4): tot[m][i] += v[i]
for m, v in sorted(tot.items(), key=lambda x: -x[1][3]):
    print(f'{m:24s} calls={v[0]:5d} in={v[1]:>11,d} out={v[2]:>11,d} usd={v[3]:8.2f}')
print('TOTAL', f"in={sum(v[1] for v in tot.values()):,d} out={sum(v[2] for v in tot.values()):,d} usd={sum(v[3] for v in tot.values()):.2f}")
st = collections.defaultdict(float)
for (s, src, m), v in R.items(): st[s] += v[3]
for s in sorted(st): print(f'  {s:34s} {st[s]:8.2f}')
