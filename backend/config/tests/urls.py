from django.contrib.auth.decorators import login_not_required
from django.urls import path
from django.views.decorators.csrf import csrf_exempt


@login_not_required
@csrf_exempt
def boom(request, token):
    raise RuntimeError("server error for Sentry test")


urlpatterns = [path("r/<str:token>/boom/", boom)]
