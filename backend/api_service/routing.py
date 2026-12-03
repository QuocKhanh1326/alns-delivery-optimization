from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    re_path(r'ws/gps/$', consumers.GpsConsumer.as_asgi()),
]
