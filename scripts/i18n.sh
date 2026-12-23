#!/usr/bin/env bash
set -euo pipefail

languages=(en-us de fr it es ja zh-hans zh-hant hi)

for language in "${languages[@]}"; do
  python manage.py makemessages -l "$language" -i .venv -i staticfiles
done

python manage.py compilemessages
