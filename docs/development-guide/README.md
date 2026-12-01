# Senior Forum Development Guide, Authored by Jacob Bennett
This guide takes a developer from an empty laptop to a running forum with all plugins loaded, and explains
where code lives, which rules to follow, and how to run the tests. Deployment to the production VM is covered
separately in `docs/deployment-guide/`.

Contents

1. [Project overview](#1-project-overview)
2. [Required software and versions](#2-required-software-and-versions)
3. [Local setup from scratch](#3-local-setup-from-scratch)
4. [Environment configuration](#4-environment-configuration)
5. [Codebase structure](#5-codebase-structure)
6. [Day-to-day development](#6-day-to-day-development)
7. [Known gotchas and caveats](#7-known-gotchas-and-caveats)
8. [Coding and style standards](#8-coding-and-style-standards)
9. [Running tests locally](#9-running-tests-locally)

---

## 1. Project overview

Senior Forum is a website for caregivers of senior citizens. Caregivers ask for and give advice in
threads, sort discussions by topic, tag threads with a location, and find local resources. Accessibility for
older, hearing-impaired and vision-impaired users is a design requirement, not an extra.

**How it is built.** The forum is [Misago](https://misago-project.org) 0.39.6 (a Django forum), deployed with
[Misago-Docker](https://github.com/rafalp/misago_docker). Every Senior Forum feature is a Misago *plugin*: a
Django app plus a small manifest file. No file inside Misago or Misago-Docker is edited. Two exceptions are
tracked on purpose: one template override (`base.html`) and a Compose override file.

**Features and the plugin behind each**

| Feature | Plugin (`forum/plugins/senior-forum/`) |
| --- | --- |
| Location tags on threads, search by city and radius | `geolocate` |
| Suggest a category for a new thread (LLM) | `category_suggest` |
| Clean up dictated or typed text (LLM) | `text_cleanup` |
| Summarize a thread (LLM) | `summarize_thread` |
| AI-assisted search (LLM) | `ai_search` |
| Local resource suggestions under the first post | `provider_suggestions` |
| Dictation through the browser microphone | `voice_to_text` |
| Post moderation review (LLM, fails open) | `ai_moderation` |
| Forum name, logos and icons command | `senior_branding` |
| Site-wide files such as `robots.txt` | `site_config` |

**Runtime pieces** (Docker Compose): `misago` (the web app), `celery-worker` (background tasks), `postgres-15`,
`redis-6`, and `nginx-proxy` with `nginx-lets-encrypt` (HTTPS, admin-panel password, rate limits).

---

## 2. Required software and versions

**On the developer machine**

| Software | Version | Notes |
| --- | --- | --- |
| Git | Any recent | Needed to clone and to branch |
| Docker Engine or Docker Desktop | Current | `./appctl` refuses to run without it |
| Docker Compose plugin | v2 (`docker compose`, not `docker-compose`) | `./appctl` checks `docker compose version` |
| Linux shell | Ubuntu 22.04 or newer; on Windows use WSL2 with Ubuntu | The team uses Ubuntu on WSL2. Production is Debian 12. |
| A browser | Chrome or Edge recommended | Microphone input needs HTTPS or `localhost` |
| An LLM API key | Optional | `LLM_PROVIDER=fake` runs every AI feature without a key |

Python and Node do not need to be installed on the host. Everything runs in containers.

**Pinned versions inside the containers** (from `forum/misago_docker/`)

| Component | Version | Defined in |
| --- | --- | --- |
| Python | 3.12 (`python:3.12-bookworm` image) | `misago/Dockerfile` |
| Misago | 0.39.6 | `misago/requirements.txt` |
| Django | 4.2.8 | `misago/requirements.txt` |
| Celery | 5.3.6 (with Redis) | `misago/requirements.txt` |
| psycopg | 3.1.16 | `misago/requirements.txt` |
| PostgreSQL | 15 | `docker-compose.yaml` |
| Redis | 6 | `docker-compose.yaml` |

Misago is pinned on purpose. Newer Misago versions change internal APIs (for example, post fields are
`original` and `parsed` in 0.39.6). Upgrade deliberately, not by accident (see section 7).

**Minimum machine:** 2 CPU cores, 4 GB RAM and 10 GB of free disk. The first image build takes about three minutes.

---

## 3. Local setup from scratch

These steps give a running forum at <http://localhost:8080> with an admin account and all plugins loaded.

### 3.1 Windows only: install WSL2 and Docker

1. In an administrator PowerShell: `wsl --install -d Ubuntu`, then restart and create the Ubuntu user.
2. Install Docker Desktop and turn on *Settings, Resources, WSL integration* for the Ubuntu distribution.
3. Do all remaining work inside the Ubuntu terminal, with the repository under the Linux home folder
   (`~/`), not under `/mnt/c`. File access through `/mnt/c` is slow and breaks file permissions.

### 3.2 Check the tools

```bash
git --version
docker --version
docker compose version
```

All three must print a version. If port 80 is used by another program (on Ubuntu often Apache), stop it:
`sudo systemctl disable --now apache2`.

### 3.3 Clone the repository

```bash
git clone https://github.com/slobberhound/senior-forum
cd senior-forum
git checkout main            # or the branch being worked on
```

### 3.4 Create the three local files that git does not hold

Run these from the repository root.

**a. The admin-panel password.** `docker-compose.override.yml` mounts `forum/nginx/htpasswd/` into nginx,
which asks for this password before showing `/admincp/`. For local work any password is fine. The same override
also mounts `forum/nginx/vhost.d/localhost_location`, which must keep Misago-Docker's static and media rules
(see section 7).

```bash
mkdir -p forum/nginx/htpasswd
read -rsp "Local admin-panel password: " PW; echo
printf 'admin:%s\n' "$(openssl passwd -apr1 "$PW")" > forum/nginx/htpasswd/admin
unset PW
wc -c forum/nginx/htpasswd/admin      # about 37 bytes; 7 means the hash is empty
```

**b. The LLM settings file.** It must sit next to `docker-compose.yaml`. For development without a key:

```bash
cat > forum/misago_docker/.env <<'EOF'
LLM_PROVIDER=fake
LLM_MODEL=fake
LLM_API_KEY=
LLM_DEBUG=1
EOF
```

To use the real Gemini provider, set `LLM_PROVIDER=gemini`, `LLM_MODEL=gemini-3.5-flash-lite` and a key from the
team. Keys are never committed, pasted into chats or screenshots, or shared in the repository.

**c. `config/misago.env`** is created by the wizard in the next step.

### 3.5 Run the setup wizard

```bash
cd forum/misago_docker
./appctl setup
```

Answers for local work:

| Prompt | Answer |
| --- | --- |
| Hostname | `localhost` (the nginx rule file for `localhost` only applies to this host name) |
| Redirect from `www` | `n` |
| Let's Encrypt email | Any valid-looking address; no certificate is issued for localhost |
| Locale | `en-us` |
| Time zone | Your own |
| Email provider | `0` (none) |
| Initialize the default database | `Y` |
| Admin username and password | Choose your own; there is no default `admin` user |

The wizard builds the images, collects static files, creates the database, starts every container and installs
cron jobs. It stops with "Setup appears to already been completed" if `config/misago.env` already exists.

### 3.6 Apply plugin migrations and static files

```bash
./appctl manage.py migrate
./appctl collectstatic
docker compose restart misago celery-worker
```

### 3.7 Check that everything works

| Check | Command or page | Expected |
| --- | --- | --- |
| Containers | `docker compose ps` | Six services running |
| Forum | <http://localhost:8080> | The forum home page |
| Plugin routes | `curl http://localhost:8080/senior/ping/` | `{"ok": true}` |
| Admin gate | <http://localhost:8080/admincp/> | Browser asks for the nginx password (`admin`), then Misago's own login |
| Plugins loaded | Admin panel, *Plugins* | All plugins from section 1 listed |
| Migrations | `./appctl manage.py showmigrations geolocate` | `[X] 0001_initial` |

### 3.8 Add content to try the features

1. In the admin panel, create at least two categories. Category suggestion reads the real categories.
2. Register a normal member account and start a thread. Try the location field, the suggestion, cleanup,
   summary and microphone buttons.
3. Optional sample resource data for the provider box:

```bash
F=/misago/plugins/senior-forum/provider_suggestions/sample_data/demo_directory.jsonl
docker compose exec misago python manage.py import_providers $F --dry-run
docker compose exec misago python manage.py import_providers $F
```

### 3.9 Stopping and starting

```bash
docker compose up -d        # start
docker compose down         # stop; keeps the database
docker compose down -v      # stop AND DELETE the database and Redis data
```

---

## 4. Environment configuration

Settings live in three places. All three are ignored by git.

| File | Created by | Read by | Holds |
| --- | --- | --- | --- |
| `forum/misago_docker/config/misago.env` | `./appctl setup` | `misago` and `celery-worker` (`env_file`) | Site identity, secret key, debug flag, email |
| `forum/misago_docker/.env` | The developer | Docker Compose, for `${...}` placeholders in the override file | `LLM_*` variables |
| `forum/nginx/htpasswd/admin` | The developer | nginx, mounted by the override file | Admin-panel password hash |

Compose reads only the `.env` beside `docker-compose.yaml`. A `.env` in `forum/` is ignored.

**Variables**

| Variable | File | Local value | Purpose |
| --- | --- | --- | --- |
| `VIRTUAL_HOST` | `misago.env` | `localhost` | Host name nginx routes for; also Django's allowed hosts |
| `LETSENCRYPT_HOST`, `LETSENCRYPT_EMAIL` | `misago.env` | any | Certificate request; unused locally |
| `MISAGO_SECRET_KEY` | `misago.env` | wizard-generated | Django signing key; unique per machine |
| `MISAGO_DEBUG` | `misago.env` | `yes` is fine locally | Django debug pages; always off in production (`./appctl debug`) |
| `MISAGO_EMAIL_PROVIDER` and related `MISAGO_EMAIL_*` | `misago.env` | none | Outgoing email (`./appctl email`) |
| `MISAGO_TIME_ZONE`, `MISAGO_LANGUAGE_CODE` | `misago.env` | wizard answers | Locale settings |
| `LLM_PROVIDER` | `.env` | `fake` | `gemini`, `openai` or `fake`; empty switches the AI features off |
| `LLM_MODEL` | `.env` | `fake` | Model name; a wrong name returns a 404 from the provider |
| `LLM_API_KEY` | `.env` | empty | Provider key; secret |
| `LLM_DEBUG` | `.env` | `1` | Dev-only debug output that includes prompts and post text. Empty in production. |
| `LLM_MODEL_CLEANUP`, `LLM_DAILY_LIMIT_CLEANUP`, `LLM_TIMEOUT_CLEANUP` | `.env` | unset | Optional per-plugin overrides for text cleanup |
| `GEOCODER_USER_AGENT` | `misago.env` | optional | User-Agent sent to the geocoding service |
| `AI_MODERATION_PROVIDER_CLASS` | `misago.env` | unset | Dotted path of the moderation provider class; unset uses the mock |

**When a variable changes**

| Changed | Command |
| --- | --- |
| `.env` or `config/misago.env` | `docker compose up -d --force-recreate misago celery-worker` |
| nginx files or the override file | `docker compose up -d --force-recreate nginx-proxy` |

A plain `restart` does not re-read environment variables. In Compose files, a default is written
`${VAR:-default}`; `${VAR:default}` is an error.

---

## 5. Codebase structure

```
senior-forum/
├── README.md                         project summary and quick start
├── docs/                             handoff documentation (this guide lives in development-guide/)
├── course/                           course iterations and presentations
├── .github/workflows/                tests.yml (CI tests), cd.yml (deploy)
└── forum/
    ├── misago_docker/                Misago-Docker as a git subtree; do not edit
    │   ├── appctl                    management script (setup, backup, collectstatic, ...)
    │   ├── docker-compose.yaml       upstream Compose file; do not edit
    │   ├── docker-compose.override.yml   ours: mounts plugins and nginx files, passes LLM_*
    │   └── misago/                   image build, settings.py, requirements.txt
    ├── plugins/
    │   ├── pytest.ini                pytest settings for all plugin tests
    │   ├── README.md                 what each plugin folder is for
    │   └── senior-forum/             one folder per plugin (see section 1)
    ├── nginx/
    │   ├── conf.d/00-rate-limit.conf admin-realm map and rate-limit zones (static and media exempt)
    │   ├── vhost.d/<host>_location   Misago-Docker's static/media rules plus our admin password and limits
    │   └── htpasswd/                 admin password hash (gitignored)
    └── custom/                       older branding assets, not yet ported to a plugin
```

**Anatomy of one plugin** (example: `geolocate`)

| Path | Purpose |
| --- | --- |
| `misago_plugin.py` | The manifest. Misago finds a plugin by this file: `plugins/<author>/<package>/misago_plugin.py`. |
| `apps.py` | Django app config. `name` must equal the folder name. |
| `models.py`, `migrations/` | Database tables. Commit migrations; never edit an applied one. |
| `urls.py`, `views.py` | Routes and JSON endpoints, under `/senior/...`. |
| `static/senior/` | JavaScript and CSS. Collected by `./appctl collectstatic`. |
| `templates/` | New templates under a folder named after the app; Misago overrides under `templates/misago/`. |
| `tests/` | pytest tests. |

**The only template override** is `geolocate/templates/misago/base.html`. It is a copy of Misago 0.39.6's
template with one added line that loads `site.js`. Shared client code lives in
`geolocate/static/senior/site.js`, which defines `SeniorUI.onElement(selector, fn)`.

Misago's thread page, thread list and posting form are built in the browser by React, which discards
server-rendered changes. Interface additions on those pages are therefore made with `SeniorUI.onElement`,
fed by the plugin's JSON endpoints.

---

## 6. Day-to-day development

Run Docker commands from `forum/misago_docker`.

| Change | Command |
| --- | --- |
| Python code, URLs, templates | `docker compose restart misago celery-worker` |
| JavaScript or CSS | `./appctl collectstatic`, then `docker compose restart misago` |
| Model change | `docker compose exec misago python manage.py makemigrations <app>`, then `sudo chown -R $USER:$USER ../plugins`, then `./appctl manage.py migrate` |
| nginx or override file | `docker compose up -d --force-recreate nginx-proxy` |
| Environment variable | `docker compose up -d --force-recreate misago celery-worker` |
| Read logs | `docker compose logs -f misago`, or `docker compose exec misago tail -n 60 /misago/logs/misago.log` |
| Open a Python shell | `./appctl manage.py shell` |
| Open the database shell | `./appctl psql` |

**Adding a plugin.** Copy `geolocate` or `site_config`, rename the package folder, set `name` in `apps.py` to
the same string, edit `misago_plugin.py`, restart `misago` and `celery-worker`, and confirm it appears under
*Plugins* in the admin panel. No settings change is needed.

**Workflow.** Create a branch per change, push it, open a pull request into `main`, and wait for the `tests`
workflow to pass. Run `git branch --show-current` before every push.

---

## 7. Known gotchas and caveats

**Static files and pages**

- A `{% static %}` file that was not collected makes **every** page return a 500
  (`Missing staticfiles manifest entry for 'senior/....js'`). Fix: `./appctl collectstatic`, then restart `misago`.
- After editing `site.js` or another script, the browser may serve a cached copy. Use a hard refresh.
- If **all** static and media files return 404 while the files exist on disk, nginx is not serving `/static/`.
  See the `<host>_location` gotcha under "Docker and environment" below.
- If the browser asks for the admin password again and again on ordinary pages, see the `$admin_realm` gotcha
  under "Docker and environment" below.
- React rebuilds thread, list and posting pages. Template overrides there are discarded. `SeniorUI.onElement`
  handlers must be safe to run many times, because a MutationObserver triggers them repeatedly.
- The selectors in `site.js` and the plugin scripts depend on Misago's CSS class names. Re-check them on every
  Misago upgrade.

**Plugins and Django**

- The plugin folder name and `name` in `apps.py` must be identical. A mismatch fails startup with
  `ImproperlyConfigured: Cannot import '<name>'`.
- Every plugin folder needs an `__init__.py`; so does `migrations/`.
- `makemigrations` writes files as root because the container runs as root. Run
  `sudo chown -R $USER:$USER forum/plugins` afterwards, or git cannot update them.
- Misago 0.39.6 names are not those of newer Misago docs. A `Post` has `original` and `parsed`, not `content`.
  There is no `misago.posting` package; the moderation plugin uses a Django `post_save` signal instead.
- `ai_moderation` runs inside the request after the post is saved, so a slow provider slows posting. It fails
  open: errors are logged and never block a post.

**Docker and environment**

- A changed variable needs `up -d --force-recreate`; `restart` keeps the old environment.
- `docker compose down -v` deletes the database. Never run it on a deployed server.
- Port 80 busy at setup: another service (often Apache) must be stopped first.
- The Compose override publishes port 8080 for local work only. The server must not publish it.
- `docker-compose.override.yml` mounts `forum/nginx/htpasswd`. Without `admin` inside it, `/admincp/` errors.
  A bare nginx 404 on `/admincp/` means the file holds an empty hash.
- Each `forum/nginx/vhost.d/<host>_location` file **replaces** the file Misago-Docker's wizard generates at
  `config/vhost.d/<host>_location`. That generated file holds the `/static/` and `/media/` rules, the 16 MB
  upload limit and gzip. Our files must therefore start with the contents of
  `misago_docker/wizard/nginx/vhost_location`, followed by our additions. If they do not, every CSS, JS and
  image request returns a 404 page with Misago's own headers (`X-Frame-Options`, a CSRF cookie), and the page
  looks unstyled with `misago is not defined` in the console. Rebuild the file from the wizard template and
  recreate `nginx-proxy`.
- The `/static/` and `/media/` rules are nested locations inside `location /`. Variables set there with `set`
  or `if` are not set for requests handled by the nested locations. An `auth_basic $admin_realm` fed by
  `set` therefore sees an empty value and demands the password for every static file, so the browser prompts
  again and again. The admin realm is computed by a `map` in `conf.d/00-rate-limit.conf` instead, because a
  map is evaluated wherever the variable is used. Never add `set $admin_realm` back to a `_location` file.
- The nginx rate limits also apply locally: 10 requests per second per IP with a burst of 40, and 5 per minute
  for `/api/auth/`. `/static/` and `/media/` files are exempt. Scripts that hammer the site can receive `429`.
- `nginx-proxy` lists `celery-worker` as a second upstream, because both services share the `misago` network
  alias and env file. Occasional 502s can come from that.

**Git**

- Never run `./appctl upgrade` in this repository. It runs `git pull` on the enclosing repository.
  Update Misago-Docker with `git subtree pull --prefix=forum/misago_docker https://github.com/rafalp/misago_docker.git v1 --squash`.
- Keep `misago==0.39.6` pinned in `requirements.in` and `requirements.txt` and change it only on purpose.
- After a Misago upgrade, diff `geolocate/templates/misago/base.html` against the new upstream template and
  re-apply the one added line.
- Never commit `.env`, `config/misago.env`, `nginx/htpasswd/`, `logs/`, `backups/`, `misago/static/` or
  `misago/media/`. The repository is public. If a key is committed, rotate it at once; deleting the commit is not enough.

**LLM features**

- `LLM_PROVIDER` empty switches the AI features off. This is the safe default.
- A 404 from Gemini usually means a wrong `LLM_MODEL` name; a 402 means the provider account has no credit.
- `LLM_DEBUG=1` writes prompts and post text to the logs. Use it locally only.
- `category_suggest` and `text_cleanup` have hourly or daily limits and a limit on input size. Check each plugin's
  code for its exact limits before changing them.
- The browser microphone works only on HTTPS or `localhost`.

**Testing and CI**

- The CI workflow runs on `ubuntu-22.04`. `uwsgi` and the old `multidict` pin fail to compile on newer
  runners, so CI installs without them.
- There are no JavaScript tests. Browser behavior is checked by hand.

---

## 8. Coding and style standards

No linter or formatter is enforced by the repository (there is no `pyproject.toml`, flake8 or pre-commit
configuration). These are the team's working conventions. New code follows them.

**Architecture rules**

1. Do not edit Misago or Misago-Docker files. Add behavior in a plugin. The two tracked exceptions are
   `base.html` and `docker-compose.override.yml`.
2. Plugin features need no change to Misago settings.
3. Keep one plugin per feature; shared client code goes in `geolocate/static/senior/site.js`.

**Python**

- Follow PEP 8: 4-space indentation, `snake_case` names, imports at the top of the file.
- Comments and docstrings are short and objective. They describe what the code does, in the third person,
  and do not address the reader ("you").
- Every endpoint checks permissions itself. Use Misago's visibility checks (for example
  `exclude_invisible_threads`) so private threads are never exposed.
- Secrets stay on the server. API keys are read from the environment and never sent to the browser.
- Input to external services has a length limit, a timeout and rate limits (hourly and daily).
- External-service failures degrade gracefully: the feature reports it is unavailable, and posting and reading
  continue. Moderation fails open.
- LLM answers that must be one of a known set (for example a category) are checked against that closed list.

**JavaScript**

- Handlers are idempotent: running one twice leaves the page as running it once.
- Add interface through `SeniorUI.onElement`; do not rely on server-rendered markup that React replaces.
- Data comes from the plugin's JSON endpoints, which enforce permissions.

**Accessibility** (see `docs/development-guide/ACCESSIBILITY-GUIDELINES.md`, based on WCAG 2)

- Match the existing components: the resource box uses 15 px body text, 17 px headings and targets at least 44 px
  high.
- Every control has a text label or `aria-label`, and works from the keyboard with a visible focus outline.
- Colour is never the only way to show meaning.
- Check new pages with the WAVE tool listed in the accessibility guidelines.

**Git**

- One branch per change; pull requests into `main`; CI must pass before merging.
- Commit messages are short imperative sentences ("Add rate limiting to the suggest endpoint").
- Only the files related to the change are staged. `git add .` is avoided to keep secrets out of commits.

---

## 9. Running tests locally

Tests use pytest with `pytest-django` and `pytest-mock`. They live in each plugin's `tests/` folder and are
configured by `forum/plugins/pytest.ini` (Django settings `misagodocker.settings`, test files `test_*.py`,
reused test database).

### 9.1 Inside the running containers (simplest)

The `misago` image already has pytest installed. From `forum/misago_docker`:

```bash
# every plugin
docker compose exec misago python -m pytest /misago/plugins/senior-forum -q

# one plugin, or one file, verbose
docker compose exec misago python -m pytest /misago/plugins/senior-forum/geolocate -v
docker compose exec misago python -m pytest /misago/plugins/senior-forum/geolocate/tests/test_views.py -v

# stop at the first failure, short tracebacks
docker compose exec misago python -m pytest /misago/plugins/senior-forum/geolocate/tests -x --tb=short

# coverage
docker compose exec misago python -m pytest /misago/plugins/senior-forum --cov=/misago/plugins/senior-forum --cov-report=term-missing
```

If `pytest` is missing from the image, install it once: `docker compose exec misago pip install pytest pytest-django pytest-mock pytest-cov`.

### 9.2 Same as CI (without Docker for the app)

The `tests` workflow (`.github/workflows/tests.yml`) runs on every pull request and on pushes to `main`. It uses
Python 3.12 with PostgreSQL 15 and Redis 6 service containers, installs the requirements without `uwsgi`,
`multidict` and `misago`, adds `misago==0.39.6` with `--no-deps`, collects static files, migrates, and runs:

```bash
cd forum/misago_docker/misago
python -m pytest ../../plugins/senior-forum --ds=misagodocker.settings --cov=../../plugins/senior-forum -v
```

To reproduce CI locally, set the same environment variables the workflow sets (CI-only database password
and secret key, `POSTGRES_HOST=localhost`, `VIRTUAL_HOST=localhost`, `MISAGO_PLUGINS` pointing at `forum/plugins`).
The workflow file is the reference for the full list.

### 9.3 What is tested

| Plugin | Test files | Covers |
| --- | --- | --- |
| `geolocate` | 3 | Geocoding calls and caching, location views and permissions, distance maths |
| `category_suggest` | 2 | Suggestion logic, endpoint behavior, limits |
| `text_cleanup` | 5 | Prompt building and quality, output validation, LLM wrapper, endpoint |
| `ai_moderation` | 2 | Response parsing and the review service |
| Others | none | `voice_to_text` has an empty test folder; `ai_search`, `summarize_thread`, `provider_suggestions` have no tests yet |

### 9.4 Writing a test

- Put it in `<plugin>/tests/test_<topic>.py`, in a `tests/` folder that has an `__init__.py`.
- Test basic behavior first: what the function returns and what the endpoint answers for a normal request.
- External services are replaced: use the `fake` provider for LLM code, and `mocker` or `monkeypatch` for network
  calls. Tests never call a paid API.
- The plugin's `conftest.py` provides isolated fixtures. Typical examples are a clean in-memory cache and no
  `LLM_*` variables, so one test cannot affect another.
- Thread and post helpers come from `misago.threads.test` (`post_thread`, `reply_thread`).
- Test methodology notes are in `geolocate/tests/GEOLOCATE_TEST_METHODOLOGY.md` and
  `category_suggest/tests/category_suggest_test_methodology.md`.

### 9.5 Manual checks (no automated tests exist for these)

| Area | Check |
| --- | --- |
| Routes | `curl http://localhost:8080/senior/ping/` returns `{"ok": true}` |
| Admin gate | `/admincp/` asks for a password; a wrong password returns 401 |
| Buttons | Location, suggestion, cleanup, summary and microphone work for a logged-in member and fail cleanly when logged out |
| Limits | Repeating an LLM action past its hourly limit shows a polite message, not an error page |
| Accessibility | Keyboard-only walk through posting a thread; WAVE report shows no new errors |
