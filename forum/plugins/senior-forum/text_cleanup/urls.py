from django.urls import path

from . import views

urlpatterns = [
    path("senior/api/clean-text/", views.clean_text, name="senior-clean-text"),
]
