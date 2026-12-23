#!/usr/bin/env bash
set -euo pipefail

languages=(de fr it es ja zh_Hans zh_Hant hi)

for language in "${languages[@]}"; do
  python manage.py makemessages -l "$language" -i .venv -i staticfiles
done

if [[ -x scripts/i18n_check.sh ]]; then
  scripts/i18n_check.sh
fi
python manage.py compilemessages
