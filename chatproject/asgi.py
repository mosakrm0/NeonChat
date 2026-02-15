"""
ASGI config for chatproject.

Routes HTTP requests to Django and WebSocket requests to Channels consumers.
"""

import os

from channels.routing import ProtocolTypeRouter, URLRouter
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "chatproject.settings")

# Initialize Django ASGI application early to ensure AppRegistry is populated.
django_asgi_app = get_asgi_application()

# Import after Django setup so that models / apps are ready.
from chat.routing import websocket_urlpatterns  # noqa: E402

application = ProtocolTypeRouter(
    {
        "http": django_asgi_app,
        "websocket": URLRouter(websocket_urlpatterns),
    }
)
