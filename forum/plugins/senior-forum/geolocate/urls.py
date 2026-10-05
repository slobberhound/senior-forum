from django.urls import path

from . import views

urlpatterns = [
    path("senior/ping/", views.ping, name="senior-ping"),
]
