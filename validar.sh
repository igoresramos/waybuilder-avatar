#!/usr/bin/env bash
# Portão do repo: cada passo roda e o primeiro que falhar reprova (padrão do nimbulus-agentes).
set -u
cd "$(dirname "${BASH_SOURCE[0]}")" || exit 1
if command -v py >/dev/null 2>&1; then PY=(py -3 -X utf8); else PY=(python3 -X utf8); fi
[ -d node_modules ] || npm ci --no-audit --no-fund || exit 1
passo() { echo "== $*"; eval "$*" </dev/null || { echo "REPROVOU: $*"; exit 1; }; }
passo '"${PY[@]}" -m unittest discover -s testes -p "test_*.py"'
passo 'npm run typecheck'
passo 'npm test'
echo "tudo passou"
