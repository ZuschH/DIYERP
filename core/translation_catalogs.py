from pathlib import Path
from django.conf import settings
from django.core.management import call_command

LANGUAGE_DIRS = {"zh-hans": "zh_Hans", "zh-hant": "zh_Hant"}


def write_translation(source_language, target_language, source_text, translated_text, context_key=""):
    import polib
    if source_language != "en-us":
        raise ValueError("Only US-English source catalogs are supported.")
    locale_code = LANGUAGE_DIRS.get(target_language, target_language)
    path = Path(settings.BASE_DIR) / "locale" / locale_code / "LC_MESSAGES" / "django.po"
    path.parent.mkdir(parents=True, exist_ok=True)
    catalog = polib.pofile(str(path)) if path.exists() else polib.POFile()
    entry = catalog.find(source_text, msgctxt=context_key or None)
    if entry is None:
        catalog.append(polib.POEntry(msgid=source_text, msgstr=translated_text, msgctxt=context_key or None))
    else:
        entry.msgstr = translated_text
    catalog.save(str(path))
    call_command("compilemessages", verbosity=0)
