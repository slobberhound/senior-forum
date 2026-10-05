from django.db import models


class ThreadLocation(models.Model):
    thread = models.OneToOneField(
        "misago_threads.Thread", on_delete=models.CASCADE, related_name="location"
    )
    city = models.CharField(max_length=100)
    region = models.CharField(max_length=100, blank=True)
    lat = models.FloatField(db_index=True)
    lon = models.FloatField(db_index=True)
