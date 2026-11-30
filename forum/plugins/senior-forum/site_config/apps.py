from django.apps import AppConfig


class SiteConfigConfig(AppConfig):
    name = "site_config"
    verbose_name = "Site-wide configuration for the senior forum"
    default_auto_field = "django.db.models.BigAutoField"
