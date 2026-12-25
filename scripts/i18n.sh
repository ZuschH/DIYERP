#!/usr/bin/env bash
set -euo pipefail

PYTHON="${PYTHON:-.venv/bin/python}"
languages=(de fr it es pt ja zh_Hans zh_Hant hi)

for language in "${languages[@]}"; do
  "${PYTHON}" manage.py makemessages -l "$language" -i .venv -i staticfiles
done

if [[ -f scripts/i18n_check.sh ]]; then
  bash scripts/i18n_check.sh
fi
"${PYTHON}" manage.py compilemessages
