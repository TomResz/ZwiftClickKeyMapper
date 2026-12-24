import ctypes
import locale

from . import de, en, pl

LANGUAGES = {"en": en.STRINGS, "pl": pl.STRINGS, "de": de.STRINGS}
LANGUAGE_NAMES = {"pl": "Polski", "en": "English", "de": "Deutsch"}
AUTO = "auto"
FALLBACK = "en"


def system_language() -> str:
    name = ""
    try:
        lcid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        name = locale.windows_locale.get(lcid, "")
    except (AttributeError, OSError):
        pass
    if not name:
        name = locale.getlocale()[0] or ""
    return name.split("_")[0].lower()


class Translator:
    def __init__(self):
        self.language = FALLBACK
        self._strings = LANGUAGES[FALLBACK]

    def set_language(self, language: str = AUTO) -> None:
        if not language or language == AUTO:
            language = system_language()
        self.language = language if language in LANGUAGES else FALLBACK
        self._strings = LANGUAGES[self.language]

    def __call__(self, key: str, **params) -> str:
        text = self._strings.get(key) or LANGUAGES[FALLBACK].get(key, key)
        return text.format(**params) if params else text


t = Translator()
