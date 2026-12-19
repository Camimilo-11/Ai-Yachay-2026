"""Sorteo de casos nuevos (prereg/decisiones_casos_nuevos.txt): un caso por repositorio, orden aleatorio con semilla fija.
Entrada: candidatos.csv (ordenado por repo y GHSA). Salida: sorteo_orden.csv con el orden completo de repositorios."""
import csv, random
from pathlib import Path
H = Path(__file__).resolve().parent
SEED = 20261219
rows = list(csv.DictReader(open(H / "candidatos.csv")))
by = {}
for r in rows: by.setdefault(r["repo"].lower(), []).append(r)
rng = random.Random(SEED)
repos = sorted(by); rng.shuffle(repos)
with open(H / "sorteo_orden.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["orden", "vuln_id", "repo_url", "fix_commit", "publicado", "cwe", "casos_del_repo", "repo_en_vul4py"])
    for i, k in enumerate(repos, 1):
        c = rng.choice(sorted(by[k], key=lambda r: r["ghsa"]))
        w.writerow([i, c["cve"] or c["ghsa"], f"https://github.com/{c['repo']}", c["fix_commit"], c["publicado"], c["cwe"], len(by[k]), c["repo_en_vul4py"]])
print(len(repos), "repositorios")
