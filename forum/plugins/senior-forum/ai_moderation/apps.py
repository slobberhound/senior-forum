from django.apps import AppConfig


class AiModerationConfig(AppConfig):
    name = "ai_moderation"
    verbose_name = "Senior Forum AI Moderation"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self):
        # Register the Misago processing hook when Django initializes the app.
        from . import hooks  # noqa: F401
