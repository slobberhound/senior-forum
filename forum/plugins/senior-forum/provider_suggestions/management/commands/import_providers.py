"""Loads provider listings from a file shaped like Django fixtures of the directory models.

Accepts a JSON array (the output of `manage.py dumpdata`) or JSON Lines, one record per line:
    {"model": "directory.service", "pk": 102, "fields": {...}}
Reads directory.category, directory.organization, directory.facility and directory.service.
Every other model in the file is counted and ignored.
"""

import json
import re
from collections import Counter
from datetime import timezone as dt_timezone

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from provider_suggestions.models import ProviderListing

READ_MODELS = {"category", "organization", "facility", "service"}
WKT_POINT = re.compile(r"POINT\s*\(\s*(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)\s*\)", re.IGNORECASE)


def read_records(path):
    """Yields (label, record) from a JSON array or a JSON Lines file."""
    try:
        with open(path, encoding="utf-8") as source:
            text = source.read()
    except OSError as exc:
        raise CommandError(str(exc))

    if text.lstrip().startswith("["):
        try:
            records = json.loads(text)
        except ValueError as exc:
            raise CommandError(f"not valid JSON: {exc}")
        for number, record in enumerate(records, 1):
            yield f"record {number}", record
        return

    for number, line in enumerate(text.splitlines(), 1):
        if line.strip():
            try:
                yield f"line {number}", json.loads(line)
            except ValueError as exc:
                raise CommandError(f"line {number}: not valid JSON ({exc})")


def point(value):
    """(lat, lon) from {"lat", "lon"}, GeoJSON, [lon, lat], or WKT/EWKT text; None when unusable."""
    if not value:
        return None
    try:
        if isinstance(value, dict):
            if "lat" in value and "lon" in value:
                lat, lon = float(value["lat"]), float(value["lon"])
            else:  # GeoJSON: coordinates are [lon, lat]
                lon, lat = float(value["coordinates"][0]), float(value["coordinates"][1])
        elif isinstance(value, (list, tuple)):
            lon, lat = float(value[0]), float(value[1])
        else:  # WKT/EWKT: "SRID=4326;POINT (lon lat)"
            match = WKT_POINT.search(str(value))
            if not match:
                return None
            lon, lat = float(match.group(1)), float(match.group(2))
    except (KeyError, IndexError, TypeError, ValueError):
        return None
    return (lat, lon) if -90 <= lat <= 90 and -180 <= lon <= 180 else None


def when(value):
    if not value:
        return None
    parsed = parse_datetime(str(value))
    if parsed is None:
        raise ValueError(f"not a date/time: {value!r}")
    return timezone.make_aware(parsed, dt_timezone.utc) if timezone.is_naive(parsed) else parsed


def address(facility):
    street = ", ".join(p for p in (facility.get("address1"), facility.get("address2")) if p)
    city = f"{facility['city']}," if facility.get("city") else ""
    locality = " ".join(p for p in (city, facility.get("state"), facility.get("zip_code")) if p)
    return ", ".join(p for p in (street, locality) if p)


def text(value, limit):
    return str(value or "")[:limit]


class Command(BaseCommand):
    help = "Loads provider listings from directory-shaped fixtures (JSON array or JSON Lines)."

    def add_arguments(self, parser):
        parser.add_argument("path")
        parser.add_argument("--real", action="store_true",
                            help="Mark the data as real. Without it everything is flagged as sample data.")
        parser.add_argument("--dry-run", action="store_true", help="Validate and report; write nothing.")

    def handle(self, *args, path, real, dry_run, **options):
        tables = {name: {} for name in READ_MODELS}
        ignored = Counter()
        total = 0

        for label, record in read_records(path):
            total += 1
            if not isinstance(record, dict) or "model" not in record or not isinstance(record.get("fields"), dict):
                raise CommandError(f"{label}: expected an object with 'model', 'pk' and 'fields'")
            name = str(record["model"]).split(".")[-1].lower()
            if name not in READ_MODELS:
                ignored[name] += 1
                continue
            if record.get("pk") is None:
                raise CommandError(f"{label}: {record['model']} has no pk")
            tables[name][str(record["pk"])] = (label, record["fields"])

        def lookup(table, key, label, what):
            if key is None:
                return None
            found = tables[table].get(str(key))
            if found is None:
                raise CommandError(f"{label}: {what} points at {table} {key}, which is not in the file")
            return found[1]

        skipped = Counter()
        listings = []
        for pk, (label, f) in tables["service"].items():
            what = f"service {pk}"
            org = lookup("organization", f.get("organization"), label, what)
            facility = lookup("facility", f.get("facility"), label, what)
            category = lookup("category", f.get("category"), label, what) or {}
            if org is None:
                raise CommandError(f"{label}: {what} has no organization")

            # Structural filters. Ranking policy (confidence, staleness) stays in suggestions.py
            if f.get("is_deleted"):
                skipped["service deleted"] += 1
                continue
            if f.get("status", "active") != "active":
                skipped["service not active"] += 1
                continue
            if org.get("is_deleted") or (facility and facility.get("is_deleted")):
                skipped["organization or facility deleted"] += 1
                continue
            if facility is None:
                skipped["service has no facility"] += 1
                continue
            coords = point(facility.get("location"))
            if coords is None:
                skipped["facility has no usable location"] += 1
                continue
            title = str(f.get("title") or "").strip()
            if not title:
                raise CommandError(f"{label}: {what} has no title")

            try:
                values = {
                    "org_external_id": int(f["organization"]),
                    "facility_external_id": int(f["facility"]),
                    "title": title[:255],
                    "org_name": text(org.get("name"), 255),
                    "description": text(f.get("description"), 2000),
                    "eligibility": text(f.get("eligibility"), 2000),
                    "cost": text(f.get("cost"), 255),
                    "languages": text(f.get("languages"), 255),
                    "hours": text(f.get("hours"), 255),
                    "address": address(facility)[:400],
                    "phone": text(facility.get("phone") or org.get("phone"), 50),
                    "website": text(org.get("website") or f.get("source_url"), 200),
                    "category_airs": category.get("airs_category_number"),
                    "category_name": text(category.get("name"), 200),
                    "volatility": category.get("volatility_class") or "medium",
                    "confidence": float(f.get("confidence_score", 50.0)),
                    "last_verified_at": when(f.get("last_verified_at")),
                    # Same fallback as Service.effective_service_area_type(): service first, then facility
                    "service_area_type": text(f.get("service_area_type") or facility.get("service_area_type"), 30),
                    "service_area_units": f.get("service_area_units") or facility.get("service_area_units") or [],
                    "service_area_distance": (
                        f.get("service_area_distance")
                        if f.get("service_area_distance") is not None
                        else facility.get("service_area_distance")
                    ),
                    "lat": coords[0],
                    "lon": coords[1],
                    "is_sample": not real,
                }
                listings.append((int(pk), values))
            except (TypeError, ValueError) as exc:
                raise CommandError(f"{label}: {what}: {exc}")

        if real:
            named_sample = [v["title"] for _, v in listings if v["title"].lower().startswith("sample ")
                            or v["org_name"].lower().startswith("sample ")]
            if named_sample:
                raise CommandError(
                    f"--real was given, but {len(named_sample)} listing(s) are named 'Sample ...' "
                    f"(for example {named_sample[0]!r}). Remove them, or drop --real."
                )

        summary = f"Read {total} records"
        if ignored:
            summary += " (ignored: " + ", ".join(f"{n} {c}" for n, c in sorted(ignored.items())) + ")"
        self.stdout.write(summary + ".")
        self.stdout.write(f"{len(listings)} of {len(tables['service'])} services can be shown.")
        for reason, count in sorted(skipped.items()):
            self.stdout.write(f"  skipped {count}: {reason}")

        if dry_run:
            self.stdout.write("Dry run: nothing was written.")
            return

        seen, created = set(), 0
        with transaction.atomic():
            for external_id, values in listings:
                _, was_created = ProviderListing.objects.update_or_create(external_id=external_id, defaults=values)
                created += was_created
                seen.add(external_id)
            removed = ProviderListing.objects.exclude(external_id__in=seen).delete()[0]

        label = "real" if real else "SAMPLE (shown with a banner; use --real for real data)"
        self.stdout.write(f"{len(seen)} loaded ({created} new), {removed} removed. Marked as {label}.")
