from django.urls import path

from . import views

urlpatterns = [
    path("senior/ping/", views.ping, name="senior-ping"),
    path("senior/api/threads/<int:pk>/location/", views.thread_location, name="senior-thread-location"),
    path("senior/api/locations/", views.thread_locations, name="senior-locations"),
    path("senior/search/", views.location_search_form, name="senior-search"),
    path("senior/search/results/", views.location_results, name="senior-results"),
]