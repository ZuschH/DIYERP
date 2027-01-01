from django.conf import settings
from django.utils import translation
from django.http import HttpResponsePermanentRedirect


class UserLanguageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.language_codes = {code for code, _ in settings.LANGUAGES}

    def __call__(self, request):
        first_segment = request.path.strip("/").split("/", 1)[0]

        if first_segment == "de":
            target = request.path[3:] or "/"
            return HttpResponsePermanentRedirect(f"/de-de{target}")

        if first_segment in self.language_codes:
            translation.activate(first_segment)
            request.LANGUAGE_CODE = first_segment
        elif request.user.is_authenticated and request.user.preferred_language:
            translation.activate(request.user.preferred_language)
            request.LANGUAGE_CODE = translation.get_language()

        return self.get_response(request)
