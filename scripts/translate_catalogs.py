#!/usr/bin/env python3
"""Create reviewed-draft translations for empty gettext entries."""
import argparse
import os
import re
import polib
from openai import OpenAI

LANGUAGE_NAMES = {
    "de": "German", "fr": "French", "it": "Italian", "es": "Spanish",
    "ja": "Japanese", "zh_Hans": "Simplified Chinese", "zh_Hant": "Traditional Chinese",
    "hi": "Hindi",
}


def translate(client, source, target):
    prompt = (
        f"Translate the following US-English ERP UI text into {target}. "
        "Preserve gettext placeholders such as %(count)s and %(name)s exactly. "
        "Return only the translation, with no quotation marks or explanation.\n\n"
        f"Source text:\n{source}"
    )
    response = client.responses.create(model=os.getenv("OPENAI_TRANSLATION_MODEL", "gpt-4.1-mini"), input=prompt)
    return response.output_text.strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--language", choices=LANGUAGE_NAMES, required=True)
    parser.add_argument("--file", default=None)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    path = args.file or f"locale/{args.language}/LC_MESSAGES/django.po"
    catalog = polib.pofile(path)
    client = OpenAI()
    count = 0
    for entry in catalog:
        if not entry.msgid or entry.msgstr or entry.obsolete:
            continue
        entry.msgstr = translate(client, entry.msgid, LANGUAGE_NAMES[args.language])
        count += 1
        print(f"Translated {args.language}: {entry.msgid}")
        if args.limit and count >= args.limit:
            break
    catalog.save(path)
    print(f"Saved {count} draft translations to {path}")


if __name__ == "__main__":
    main()
