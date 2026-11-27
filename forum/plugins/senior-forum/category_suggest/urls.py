from django.urls import path

from . import views

urlpatterns = [
    path("senior/api/suggest-category/", views.suggest_category, name="senior-suggest-category"),
]
