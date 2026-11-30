from django.urls import path

from . import views

urlpatterns = [
    path("senior/api/search/", views.ai_search, name="senior-ai-search"),
]