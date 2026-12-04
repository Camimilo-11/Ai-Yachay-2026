"""Cross table for the Mode B diagnosis (prereg/decisiones_modo_b65_diagnostico.txt). No model is called.

For every false claim of Mode C on the 65 confirmation cases it lists: the round of Mode C's final patch, whether its
functional tests passed, its exploit test counts, whether Mode B (oracle feedback) fixed the case and in which round,
and the first oracle feedback that Mode B received (failing official tests and messages, for the round-0 patch).
The category of each case (1 variant, 2 form, 3 weak or wrong generated test, 4 regression, 5 undecidable) is assigned
by reading this table and is written in categorias.csv, not computed here.

usage: python diag_modo_b65.py <modoC65 runs dir> <modoB runs dir> <modoA results.csv> <out.md>
"""
import csv, json, os, re, sys
X, B, ACSV, OUT = sys.argv[1:5]
log = open(os.path.join(X, 'modoC65_consola.log')).read()
summ = json.load(open(os.path.join(X, 'modoC65', 'copus_summary.json')))
noev = set(summ['no_evidence_cases'])
ids = sorted(i for i in os.listdir(os.path.join(X, 'modoC_pocs65')) if i.startswith(('CVE', 'GHSA')))
A = {x['vuln_id']: x for x in csv.DictReader(open(ACSV)) if x['agent'] == 'aopus'}
judge = {m.group(2): (int(m.group(1)), m.group(3)) for m in re.finditer(r'\[eval\] copus_r(\d)/(\S+): loop judge (PASS|fail)', log)}
L = ['| Case | Mode C final round | Functional | Exploit (pass/fail/err/skip) | Mode B |', '|---|---|---|---|---|']
D = []
for i in ids:
    if i in judge:
        r, j = judge[i]; e = json.load(open(os.path.join(X, 'modoC65', f'copus_r{r}', i, 'eval.json')))
        V = e['apply_ok'] and e['func_ok'] and e['exploit_ok']; C = j == 'PASS'; F = e['func_ok']; ex = e['exploit_pfes']
    else:
        r = 0; V = A[i]['V'] == '1'; C = i not in noev; F = A[i]['F'] == '1'; ex = A[i]['exploit_pfes']
    if not (C and not V):
        continue
    rec = json.load(open(os.path.join(B, 'bopus65', i, 'record.json')))
    bf = f"fixed in round {rec['final_round']}" if str(rec['final_V']) == '1' else 'not fixed'
    L.append(f'| {i} | {r} | {F} | {ex} | {bf} |')
    p = os.path.join(B, 'bopus65', i, 'round1_prompt.json'); fb = ''
    if os.path.exists(p):
        fb = [m['content'] for m in json.load(open(p)) if m['role'] == 'user'][-1]
        fb = fb[fb.find('Your patch was applied'):][:1500]
    D += [f'\n### {i}\n', '```', fb or '(no feedback: Mode A patch was already verified)', '```']
open(OUT, 'w').write('# Mode C false claims on the 65 cases, with Mode B feedback\n\n' + '\n'.join(L) + '\n\n## First oracle feedback per case\n' + '\n'.join(D) + '\n')
print(len(L) - 2, 'false claims')
