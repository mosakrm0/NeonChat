from django.shortcuts import render


def index(request):
    """Render the single-page chat interface."""
    return render(request, "chat/index.html")
