#!/usr/bin/env bash
# Mesmas verificações do CI, num comando só. Pare no primeiro erro.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 ferramentas/aplicar.py validar
python3 -m unittest discover -s tests
(ruff check . 2>/dev/null || python3 -m ruff check .)
echo "TUDO OK: pode commitar."
