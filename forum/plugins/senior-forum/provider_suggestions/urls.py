from django.urls import path

from . import views

urlpatterns = [
    path(
        "senior/api/threads/<int:thread_id>/resources/",
        views.thread_resources,
        name="resource-helper-thread-resources",
    ),
]
