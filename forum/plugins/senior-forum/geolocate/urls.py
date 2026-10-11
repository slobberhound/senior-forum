from django.urls import path

from . import views

urlpatterns = [
    path("senior/api/threads/<int:pk>/location/", views.thread_location, name="senior-thread-location"),
    path("senior/api/locations/", views.thread_locations, name="senior-locations"),
]
