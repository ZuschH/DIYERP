#!/usr/bin/env bash
set -Eeuo pipefail

base_dir="${1:-locale}"
failed=0

while IFS= read -r -d '' catalog; do
  if awk 'BEGIN{has_id=0;bad=0} /^msgid "/ {has_id=($0 != "msgid \"\"")} /^msgstr ""$/ && has_id {bad=1} END{exit bad ? 0 : 1}' "${catalog}"; then
    echo "Untranslated entries: ${catalog}"
    grep -n -B1 '^msgstr ""$' "${catalog}" | head -40
    failed=1
  fi
done < <(find "${base_dir}" -type f -name 'django.po' -print0)

if [[ "${failed}" -ne 0 ]]; then
  echo "Translation check failed: empty translations remain." >&2
  exit 1
fi

echo "Translation catalogs contain no empty translations."
