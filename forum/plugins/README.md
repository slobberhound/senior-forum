# Senior-Forum plugins

Misago plugins are just Django apps with a small extra file, `misago_plugin.py`, that lets Misago 
find it. The whole `plugins/` folder is mounted into the containers 
(see `forum/misago_docker/docker-compose.override.yml`),
so new plugins need no configuration changes.

A guide on developing Misago plugins can be found at: `docs/development-guide/plugin-development.md`.

## How a plugin is found

Misago scans for `plugins/<plugin-dir>/<package>/misago_plugin.py` at startup and adds each
`<package>` to Django's installed apps.

## What each folder is for

| Path | Purpose |
|---|---|
| `senior-forum/` | The plugin directory. It can also hold extra code for the package. |
| `geolocate/` | The actual Django app. Its folder name is the import name, and `name` in `apps.py` must match it. Its app label (`geolocate`) prefixes our database tables (`geolocate_threadlocation`) and is awkward to change after the first migration. |
| `migrations/` | Django's schema history. Create files with `makemigrations`, commit them, and never edit one that has been applied. Production needs them. |
| `static/senior/` | JavaScript, CSS and images. Files go in a subfolder (here `senior/`) so names can't collide with other apps. They are copied out by `./appctl collectstatic` and referenced as `{% static "senior/site.js" %}`. A template that references a file that hasn't been collected makes every page return a 500. |
| `templates/misago/` | Overrides of Misago's own templates. A file at the same path as one in Misago replaces it. Each one is a full copy of Misago 0.39.6's template, so keep these to a minimum and re-diff them against upstream on every Misago upgrade. Currently only `base.html`, which differs from upstream by one line that loads `site.js`. |
| `templates/geolocate/` | New templates for pages we add. Always put these under a folder named after the app. |

### Note: 
Misago's thread page, thread lists and posting form (and possibly others, to be discovered)
are rebuilt by its JavaScript in the browser, so template overrides there are discarded. 
This is a known idiosyncrasy of Misago (Django templates getting re-written by REACT) and will be
slowly removed from Misago as future updates come out. Until then, we use a `SeniorUI.onElement(selector, fn)`
js function in `static/senior/site.js` (a file loaded by base.html, which is not overwritten by react)
to add to Misago pages.
These functions must not be additive (running it twice should result the same as running it once)
and they get data from the plugin's JSON endpoints. Look at views.py to understand this further.

**TLDR: React replaces server-rendered content on these pages, so make UI changes after React renders (with SeniorUI.onElement), write handlers so they can safely run many times, and fetch data from plugin endpoints that enforce permissions.**

## Django boilerplate (every plugin needs these)

| File | Needed? | What it does |
|---|---|---|
| `__init__.py` | Yes (can be empty) | Makes the folder a Python package. Also needed in `migrations/`. |
| `apps.py` | Yes | Declares the app config. `name` must equal the package name. Use `ready()` to register Misago hooks or import signal handlers. |
| `models.py` | If you store data | Database tables. Each change needs a new migration. |
| `migrations/__init__.py` | If you have models | Empty; the migrations themselves are generated. |
| `views.py` | If you serve pages or JSON | Request handlers. |
| `urls.py` | If you add routes | A `urlpatterns` list (see below). |
| `admin.py`, `tests.py`, `templatetags/`, `management/commands/`, `locale/` | Optional | Standard Django extras, picked up automatically if present. |

Minimal `apps.py`:

```python
from django.apps import AppConfig


class GeolocateConfig(AppConfig):
    name = "geolocate"               # must match the package folder
    verbose_name = "Senior Forum thread locations"
    default_auto_field = "django.db.models.BigAutoField"
```

You do **not** need `settings.py` or `manage.py` in a plugin. The host project provides them.

## Misago plugin boilerplate

**`misago_plugin.py`** is the only Misago-specific file, and a plugin isn't discovered without it.
It defines a `manifest`. Every field is optional; it is what the admin control panel's plugin list displays:

```python
from misago import MisagoPlugin

manifest = MisagoPlugin(
    name="Senior Forum: thread locations",   # max 100 characters
    description="City-level location tags on threads, with radius search.",  # max 250
    version="0.1.0",
    author="Senior Forum team",
    icon="fa fa-map-marker",                 # a Font Awesome class
    color="#2c7a7b",                         # hex, with the leading #
    # also available: license, homepage, sponsor, help, bugs, repo
)
```

Behaviors Misago adds to a plain Django app:

- **URLs:** a plugin's `urls.py` is included automatically, before Misago's own URLs. If a plugin route and a
  Misago route have the same path, the plugin's wins, so avoid generic paths. We prefix ours with `senior/`.
- **Templates:** a plugin template with the same path as a Misago template replaces it (see above).
- **`plugin_data`:** `Thread`, `Post`, `User`, `Category` and a few other Misago models have a JSON field named
  `plugin_data` for small bits of data you read often. We keep a display copy of a thread's location there
  (`thread.plugin_data["senior_forum"]`). It's not a replacement for models: use your own table when you need
  to search or index (`ThreadLocation` does).
- **Hooks and template outlets:** register in `AppConfig.ready()`. In Misago 0.39.6 the template outlet
  reference has no outlet for the thread page, thread lists or posting form (only the categories page and
  the admin dashboard), which is why we use `SeniorUI` there.
- **Dependencies:** if the plugin directory has a `pyproject.toml` or `requirements.txt`, Misago-Docker installs
  it when the image is **built**. We currently need nothing beyond what's in the image.

## What the geolocate plugin contains

| File | Role |
|---|---|
| `models.py` | `ThreadLocation`: one row per thread with a city, region and the city's center (lat/lon). Never a user's exact position. |
| `geocoding.py` | City-to-coordinates lookups (forward geocoding) with caching. Not Django boilerplate, just a helper module. Set `GEOCODER_USER_AGENT` in the environment. |
| `views.py` / `urls.py` | JSON endpoints and the search page. Routes: `senior/ping/`, `senior/api/threads/<id>/location/`, `senior/api/locations/`, `senior/search/` (keep this list in sync). |
| `static/senior/site.js` | The "Add location" button, thread-page tag and list tags. The browser asks BigDataCloud for the city, then sends only the city and region to our server. |
| `templates/misago/base.html` | Loads `site.js` and embeds the saved location for the thread page. |

## Starting a new plugin

1. Copy `senior-forum/geolocate` to `<new-plugin-dir>/<new_package>/` and strip what you don't need.
2. Rename the package folder, and set `name` in `apps.py` and the labels in `misago_plugin.py` to match.
3. Add `__init__.py` files, and a manifest in `misago_plugin.py`.
4. Restart: `docker compose restart misago celery-worker` (run from `forum/misago_docker`).
5. Check the admin's plugins page (`http://localhost:8080/admincp/`), then add models and run
   `docker compose exec misago python manage.py makemigrations <app label>`.

## Rules of thumb

- Don't edit Misago or Misago-Docker files. Add a plugin, or override a template, and say so in the guide.
- Namespace everything: URL prefix, static subfolder, template folder, cache keys.
- Commit migrations. Don't commit `__pycache__/` or generated static files.
- The container writes files as root, so run `sudo chown -R $USER:$USER forum/plugins` after `makemigrations`.
- Record every copied Misago template and its Misago version in the development guide.
