from django.urls import path
from . import consumers

websocket_urlpatterns = [
    path('ws/library/stock/', consumers.StockConsumer.as_asgi()),
    path('ws/notifications/', consumers.NotificationConsumer.as_asgi()),
]
