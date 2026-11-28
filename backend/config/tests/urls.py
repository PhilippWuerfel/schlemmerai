from django.urls import path
from django.views.decorators.csrf import csrf_exempt


@csrf_exempt
def boom(request, token):
    raise RuntimeError("server error for Sentry test")


urlpatterns = [path("r/<str:token>/boom/", boom)]
