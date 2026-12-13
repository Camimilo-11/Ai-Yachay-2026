"""multiagent_limite.py -- multiagent.py sin cambios, mas frases nuevas del aviso de limite del plan de Claude.

Claude Code cambio el texto del aviso de limite ("You've hit your 5-hour limit · resets 7:50am (UTC)"). Ninguna frase
de multiagent._CC_LIMIT lo reconoce ("hit your limit", "resets at"), asi que cada llamada en el limite se trato como
error de API y el caso se congelo como incompleto en vez de esperar el reinicio (v5.3, 13 de diciembre de 2026).
Este envoltorio agrega las frases nuevas a _CC_LIMIT y llama a multiagent.main() con los mismos argumentos. No cambia
el archivo multiagent.py (su md5 sigue siendo 86b7c037...), ni el prompt, ni la evaluacion.

uso: igual que multiagent.py:  python scripts/multiagent_limite.py --preset c0 ...
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import multiagent  # noqa: E402

multiagent._CC_LIMIT = tuple(multiagent._CC_LIMIT) + ("5-hour limit", "weekly limit", "hit your ", "resets ")

if __name__ == "__main__":
    sys.exit(multiagent.main())
