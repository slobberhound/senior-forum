# provider_suggestions

Shows a "Suggested Local Resources" box under a thread's first post, using providers near the
thread's city (set by the geolocate plugin).

## Data flow

    directory data  ->  fixture file  ->  import_providers  ->  ProviderListing  ->  get_suggestions()  ->  /senior/api/threads/<id>/resources/  ->  box (suggestions-box.js)

The directory models (Organization, Facility, Service, Category, ...) are NOT part of this repo.
The forum database has no PostGIS or pgvector, so it stores a flat copy of what the box needs.

## Input format

Django fixture format, as a JSON array (what `manage.py dumpdata` writes) or JSON Lines:

    {"model": "directory.service", "pk": 102, "fields": {"title": "...", "organization": 11, "facility": 21, "category": 2, ...}}

Read: `category`, `organization`, `facility`, `service` (any app label). Everything else is ignored.
A complete example is in `sample_data/demo_directory.jsonl`.

## Field mapping

| Directory field                                   | ProviderListing column            |
|---------------------------------------------------|-----------------------------------|
| Service pk                                        | external_id                       |
| Service.organization / .facility                  | org_external_id / facility_external_id |
| Service.title, description, eligibility, cost, languages, hours | same names          |
| Organization.name                                 | org_name                          |
| Facility address1, address2, city, state, zip_code | address (one line)               |
| Facility.phone, else Organization.phone           | phone                             |
| Organization.website, else Service.source_url     | website                           |
| Facility.location (point)                         | lat, lon                          |
| Category.airs_category_number / name / volatility_class | category_airs / category_name / volatility |
| Service.confidence_score, last_verified_at        | confidence, last_verified_at      |
| Service (then Facility) service_area_type, units, distance | service_area_*           |

## What the importer skips (and reports)

A service is skipped when it, its organization or its facility is deleted; when its status is not
`active`; when it has no facility; or when the facility has no usable location. It stops with a
line number on malformed input, a missing title, or a reference to a record that is not in the file.
Confidence and staleness are applied later, when searching (see the constants in suggestions.py).

## Commands (run from forum/misago_docker)

    docker compose exec misago python manage.py import_providers <path> --dry-run   # validate only
    docker compose exec misago python manage.py import_providers <path>             # load as SAMPLE data
    docker compose exec misago python manage.py import_providers <path> --real      # load as real data

Without `--real` every row is flagged as sample data and the box shows a "Sample data" banner.
`--real` refuses files containing rows named "Sample ...". An import replaces the whole table, so
listings missing from the file are removed. `<path>` is a path inside the container,
for example /misago/plugins/senior-forum/provider_suggestions/data/directory.json.
Do not commit real exports (the data/ folder is git-ignored).

## Making a real file

In the directory project:

    python manage.py dumpdata directory.category directory.organization directory.facility directory.service > dump.json

Dumps include 1536-number embedding vectors and large payload fields. Strip them first:

    python3 - <<'PY'
    import json
    rows = json.load(open("dump.json"))
    drop = ("source_payload", "online_search_info")
    for r in rows:
        r["fields"] = {k: v for k, v in r["fields"].items() if not k.endswith("_embedding") and k not in drop}
    json.dump(rows, open("directory.json", "w"))
    PY

Points are accepted as `SRID=4326;POINT (lon lat)` text (as far as we know, how GeoDjango dumps them),
GeoJSON, `{"lat": .., "lon": ..}` or `[lon, lat]`. Check a few rows from the real dump.

## Before showing real data

1. Put the real AIRS numbers in `CATEGORY_MAP` (suggestions.py), keyed by forum category slug.
2. Check that the terms of the source data (including AIRS/211 taxonomies) allow displaying it.
3. Decide how often the data is refreshed. An import is a snapshot, so schedule it.

## Not done yet

- Service areas are stored as text but not used, so statewide or phone-only services only appear
  if their facility is near the thread.
- Categories come from the forum category only. Choosing them from the post text with an LLM
  would need the same limits and privacy text as the other LLM features.
- Individual clinicians (PractitionerDetail and its specialties) are deliberately not imported.
