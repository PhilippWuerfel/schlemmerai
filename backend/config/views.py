from django.http import HttpRequest, HttpResponse
from django.shortcuts import render


def home(request: HttpRequest) -> HttpResponse:
    # Placeholder for the Kochen screen until the cooking app arrives (step 5).
    return render(request, "home.html", {"nav": "cook"})
