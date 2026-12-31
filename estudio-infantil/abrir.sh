#!/bin/sh
# Para Mac y Linux. Necesita uv (https://docs.astral.sh/uv/).
cd "$(dirname "$0")" || exit 1
[ -d .entorno ] || uv venv --python 3.12 .entorno || exit 1
uv pip install -q --python .entorno/bin/python -r requirements.txt || exit 1
exec .entorno/bin/python -m estudio "$@"
