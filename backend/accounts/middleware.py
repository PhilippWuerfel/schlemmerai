from django.utils import translation


class UserLanguageMiddleware:
    """Render pages for signed-in users in their saved language.

    Runs after AuthenticationMiddleware. Anonymous visitors keep the language
    LocaleMiddleware chose from Accept-Language.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        if user.is_authenticated and user.language:
            translation.activate(user.language)
            request.LANGUAGE_CODE = user.language
        return self.get_response(request)
