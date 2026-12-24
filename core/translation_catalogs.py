from pathlib import Path
from django.conf import settings

LANGUAGE_DIRS = {"zh-hans": "zh_Hans", "zh-hant": "zh_Hant"}


def write_translation(source_language, target_language, source_text, translated_text, context_key=""):
    import polib
    if source_language != "en-us":
        raise ValueError("Only US-English source catalogs are supported.")
    locale_code = LANGUAGE_DIRS.get(target_language, target_language)
    path = Path(settings.BASE_DIR) / "locale" / locale_code / "LC_MESSAGES" / "django.po"
    path.parent.mkdir(parents=True, exist_ok=True)
    catalog = polib.pofile(str(path)) if path.exists() else polib.POFile()
    # Frontend strings currently use regular gettext lookups without msgctxt.
    # Keep the UI context in the review record, but write a plain catalog entry.
    entry = catalog.find(source_text)
    if entry is None:
        catalog.append(polib.POEntry(msgid=source_text, msgstr=translated_text))
    else:
        entry.msgstr = translated_text
    catalog.save(str(path))
    trigger = Path(settings.BASE_DIR) / "var" / "translation-reload.trigger"
    trigger.parent.mkdir(parents=True, exist_ok=True)
    trigger.touch()


def reset_translation(source_language, target_language, source_text):
    import polib
    if source_language != "en-us":
        raise ValueError("Only US-English source catalogs are supported.")
    locale_code = LANGUAGE_DIRS.get(target_language, target_language)
    path = Path(settings.BASE_DIR) / "locale" / locale_code / "LC_MESSAGES" / "django.po"
    if not path.exists():
        return False
    catalog = polib.pofile(str(path))
    entry = catalog.find(source_text)
    if entry is None:
        return False
    catalog.remove(entry)
    catalog.save(str(path))
    trigger = Path(settings.BASE_DIR) / "var" / "translation-reload.trigger"
    trigger.parent.mkdir(parents=True, exist_ok=True)
    trigger.touch()
    return True
