from django.conf import settings
from django.utils import translation


class UserLanguageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.language_codes = {code for code, _ in settings.LANGUAGES}

    def __call__(self, request):
        first_segment = request.path.strip("/").split("/", 1)[0]

        url_has_language = first_segment in self.language_codes

        if (
            request.user.is_authenticated
            and request.user.preferred_language
            and not url_has_language
        ):
            translation.activate(request.user.preferred_language)
            request.LANGUAGE_CODE = translation.get_language()

        return self.get_response(request)