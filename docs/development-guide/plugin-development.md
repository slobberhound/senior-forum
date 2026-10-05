# Developing plugins for Senior-Forum (Misago 0.39.6)

Misago-Docker lives in this repo as a git subtree at `forum/misago_docker`, pinned to
Misago 0.39.6. Our code is in plugins under `forum/plugins/`; we don't edit Misago or Misago-Docker files.

## First-time setup
1. Clone this repo and check out the branch.
2. `cd forum/misago_docker && ./appctl setup` and answer the prompts:
   - hostname: `localhost`; 301 redirect from www: `n`
   - Let's Encrypt e-mail: any valid-looking address (no certificate is issued for localhost)
   - locale `en-us`, your timezone, e-mail provider `0` (none), initialize database `Y`
   - superuser: choose your own username and password (there is no default `admin` user)
3. Open http://localhost:8080 and check:
   - `curl http://localhost:8080/senior/ping/` returns `{"ok": true}`
   - the plugin is listed in http://localhost:8080/admincp/ (Plugins)
   - `docker compose exec misago python manage.py showmigrations geolocate` shows `[X] 0001_initial`

`docker-compose.override.yml` (tracked) mounts `forum/plugins` into the containers and publishes port 8080,
so no extra setup is needed. If `appctl setup` fails binding port 80, stop whatever is using it
(on Ubuntu/WSL often Apache: `sudo systemctl disable --now apache2`).

## Where code lives
forum/plugins/<plugin-dir>/<package>/   # a plugin = a Django app + misago_plugin.py
  misago_plugin.py  apps.py  models.py  migrations/  urls.py  views.py  static/  templates/
Misago finds plugins at startup (`plugins/*/*/misago_plugin.py`); no settings changes needed.
To start a new plugin, copy `geolocate`, rename the package and update `name` in `apps.py`.

## Day-to-day (run from forum/misago_docker)
| Change | Command |
|---|---|
| Python, URLs, templates | `docker compose restart misago celery-worker` |
| Static files (e.g. site.js) | `./appctl collectstatic` then restart |
| New migration | `docker compose exec misago python manage.py makemigrations <app>` then `sudo chown -R $USER:$USER ../plugins` (container writes as root) then `... migrate` |
| Logs (root-owned) | `docker compose exec misago tail -n 50 /misago/logs/uwsgi.log` |

## Customizing React pages (thread page, thread list, posting)
Misago's JS rebuilds these pages in the browser and discards server-rendered changes,
so template overrides there don't survive. Add UI with `SeniorUI.onElement(selector, fn)` in
`static/senior/site.js` (fn must be idempotent) and get data from plugin JSON endpoints.
Selectors depend on Misago's class names, so re-check them on every Misago upgrade.
Server-rendered pages (categories, admin, emails) can use plugin templates and template outlets.

## Customizations to re-check on upgrades
- `templates/misago/base.html` is a copy of Misago 0.39.6's template plus one `<script>` line.
  After an upgrade: diff it against the new upstream file and re-apply that line.
- Selectors in `site.js`.

## Upgrading Misago-Docker
`git subtree pull --prefix=forum/misago_docker https://github.com/rafalp/misago_docker.git v1 --squash`
Never run `./appctl upgrade` here (it runs `git pull` on this repo). Keep `misago==0.39.6` pinned in
`forum/misago_docker/misago/requirements.in` and `requirements.txt` and bump it deliberately.

## Gotchas
- A `{% static %}` file that wasn't collected makes every page a 500: run `./appctl collectstatic`, restart.
- `makemigrations` fails if run with `-u` (logs dir is root-owned); run it as root and chown afterward.
- Don't commit generated files: `config/misago.env`, `misago/static/`, `misago/media/`, `logs/`, `backups/` are ignored.