from django.db import models


class ProviderListing(models.Model):
    """A read-only, flattened copy of one directory Service, loaded by import_providers."""

    external_id = models.PositiveBigIntegerField(unique=True)   # the directory's Service pk
    org_external_id = models.PositiveBigIntegerField(db_index=True)
    facility_external_id = models.PositiveBigIntegerField(null=True, blank=True)
    title = models.CharField(max_length=255)
    org_name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    eligibility = models.TextField(blank=True, default="")
    cost = models.CharField(max_length=255, blank=True, default="")
    languages = models.CharField(max_length=255, blank=True, default="")
    hours = models.CharField(max_length=255, blank=True, default="")
    address = models.CharField(max_length=400, blank=True)       # one line, built at import
    phone = models.CharField(max_length=50, blank=True)
    website = models.CharField(max_length=200, blank=True, default="")
    category_airs = models.PositiveSmallIntegerField(null=True, blank=True, db_index=True)
    category_name = models.CharField(max_length=200, blank=True)
    volatility = models.CharField(max_length=10, default="medium")
    confidence = models.FloatField(default=50.0)
    last_verified_at = models.DateTimeField(null=True, blank=True)
    # Kept for a later "does this service cover where I live" rule; polygons are not stored
    service_area_type = models.CharField(max_length=30, blank=True, default="")
    service_area_units = models.JSONField(default=list, blank=True)
    service_area_distance = models.FloatField(null=True, blank=True)
    lat = models.FloatField(db_index=True)
    lon = models.FloatField(db_index=True)
    is_sample = models.BooleanField(default=True)                # fail safe: data counts as sample unless imported with --real

    def __str__(self):
        return f"{self.title} ({self.org_name})"
