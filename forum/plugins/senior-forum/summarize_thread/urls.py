from django.urls import path

from . import views

urlpatterns = [
    path("senior/api/threads/<int:thread_id>/summary/", views.summarize_thread, name="senior-summmarize-thread"),
]