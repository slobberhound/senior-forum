# Senior Forum Deployment Guide
By Joshua Carrick

This guide documents the production deployment, configuration, verification, and maintenance of **Senior Forum**, a dementia and Alzheimer's caregiver community platform built on **Misago 0.39.6** (Django 4.2.8 / Python 3.12), **Docker Compose**, **PostgreSQL 15**, **Redis 6**, and **Celery**, extended with custom accessibility and AI plugins (`geolocate`, `category_suggest`, `provider-suggestions`, `voice-to-text`, `text-cleanup`, `ai-search`, and `thread-summarization`) and an automated GitHub Actions CI/CD test pipeline.

## Table of Contents

- [1. Architecture Overview](#1-architecture-overview)
- [2. Prerequisites](#2-prerequisites)
- [3. Step-by-Step Deployment](#3-step-by-step-deployment)
- [4. Environment Variables](#4-environment-variables)
- [5. External Services & Keys](#5-external-services--keys)
- [6. Cost & Hosting Notes](#6-cost--hosting-notes)
- [7. SSL / Domain / DNS](#7-ssl--domain--dns)
- [8. Post-Deploy Verification](#8-post-deploy-verification)
- [9. Troubleshooting](#9-troubleshooting)

## 1. Architecture Overview

Senior Forum runs as a containerized multi-service stack on a **Debian 12 (Bookworm)** virtual machine, fronted by a reverse proxy for TLS termination and public routing.

```
                        ┌───────────────────────────────────────┐
   HTTPS (443) / HTTP   │  nginx-proxy + nginx-lets-encrypt     │
  ────────────────────► │  (Bundled in misago_docker)           │
                        │  • Automated Let's Encrypt TLS        │
                        │  • HTTP → HTTPS & www 301 Redirects   │
                        └───────────────────┬───────────────────┘
                                            │
                                            ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    Docker Compose Network (misago_docker)               │
│                                                                         │
│   ┌──────────────────────────────────┐    ┌─────────────────────────┐   │
│   │  misago (Django 4.2 / Misago)    │───►│  postgres (Postgres 15) │   │
│   │  • Core Forum & Auth             │    │  • Forum & User Data    │   │
│   │  • forum/plugins/senior-forum/   │    │  • Plugin Models        │   │
│   │    ├─ geolocate                  │    └─────────────────────────┘   │
│   │    ├─ category_suggest           │                                  │
│   │    ├─ provider-suggestions       │    ┌─────────────────────────┐   │
│   │    │   (.resource-helper UI)     │───►│  redis (Redis 6)        │   │
│   │    ├─ voice-to-text              │    │  • DB 0: Celery Broker  │   │
│   │    ├─ text-cleanup               │    │  • DB 1: Django Cache   │   │
│   │    ├─ ai-search                  │    └────────────▲────────────┘   │
│   │    └─ thread-summarization       │                 │                │
│   └────────────────┬─────────────────┘                 │                │
│                    │                                   │                │
│                    ▼                                   │                │
│   ┌──────────────────────────────────┐                 │                │
│   │  Celery Worker (Async Tasks)     │─────────────────┘                │
│   └──────────────────────────────────┘                                  │
└─────────────────────────────────────────────────────────────────────────┘
                     │                                   │
                     ▼                                   ▼
        ┌────────────────────────┐          ┌────────────────────────┐
        │   Geocoding Provider   │          │  AI / LLM & Speech API │
        │   (geolocate plugin)   │          │  (category_suggest,    │
        └────────────────────────┘          │   provider-suggestions,│
                                            │   text-cleanup,        │
                                            │   ai-search, summarize,│
                                            │   voice-to-text)       │
                                            └────────────────────────┘
```
* **Web & Application Container (`misago`):** Runs Misago `0.39.6` on Django `4.2.8` and Python `3.12` using `misagodocker.settings`. Loads custom plugins mounted from `forum/plugins/senior-forum/`:
  * `geolocate`: Handles user/provider location fields and geocoding lookups.
  * `category_suggest`: Exposes `/senior/api/suggest-category/` to recommend forum categories using an abstracted provider layer (`suggest.py`) with SHA-256 request caching (`senior:suggest:<digest>`), rate limiting, and graceful fallback handling.
  * `provider-suggestions`: Supports caregiver resource/provider suggestions and renders accessible `.resource-helper` cards (`15px` body, `17px` headers, `.rh-badge` pills, and `44px` minimum touch targets).
  * `voice-to-text`: Enables caregivers to dictate forum posts and replies using microphone input (requires HTTPS in production for browser microphone permissions).
  * `text-cleanup`: Cleans up spoken (dictated) or typed draft text—fixing punctuation, grammar, and readability—before posting.
  * `ai-search`: Provides AI-assisted search across forum posts so caregivers can quickly find relevant discussions.
  * `thread-summarization`: Generates concise summaries of forum threads and posts to help caregivers catch up on long discussions.
* **Database (`postgres`):** PostgreSQL 15 storing Misago core tables, threads, posts, users, and plugin models. A separate database for providers and services is used for the provider suggestions plugin and was supplied by our sponsor.
* **Cache & Message Broker (`redis`):** Redis 6 serving two logical databases—DB `0` for the Celery task broker and DB `1` for Django caching.
* **Reverse Proxy & TLS (`nginx-proxy` + `nginx-lets-encrypt`):** Bundled `misago_docker` containers that terminate HTTPS on port `443`, automate Let's Encrypt TLS certificate issuance and renewal, enforce HTTP (`80`) to HTTPS and `www` `301` redirects, and route traffic to the `misago` container.
* **CI/CD Pipeline (`.github/workflows/tests.yml`):** Automatically runs on pushes to `main` and all pull requests using `ubuntu-latest` with PostgreSQL 15 and Redis 6 service containers. Uses `pytest` auto-discovery across `forum/plugins/senior-forum/` and dynamically generates per-plugin and overall coverage tables in `$GITHUB_STEP_SUMMARY`.

## 2. Prerequisites

### Host & VM Requirements

* **Operating System:** Debian 12 (Bookworm) VM using image `debian-12-bookworm-v20260921` with `sudo` privileges. Can also be deployed on almost any Linux distribution or server that meets the requirements below. Our deployment was tested with the Debian 12 installation.
* **Compute & Storage:**
  * Minimum: **2 vCPU**, **4 GB RAM**, **30 GB SSD** (4 GB+ RAM is recommended to run `misago`, `postgres`, `redis`, Celery, and Docker image builds concurrently without OOM errors).
* **Network & Firewall:**
  * Inbound **TCP 80** (HTTP) and **TCP 443** (HTTPS) open publicly.
  * Inbound **TCP 22** (SSH) restricted to trusted administrator IP addresses.
  * Firewall managed via `ufw` (or cloud provider firewall rules + `ufw`).

### Required Software

* **Docker Engine** and **Docker Compose v2** (`docker compose` plugin) installed from Docker's official Debian `bookworm` APT repository.
* **Git** for cloning and updating the repository.
* **Domain & DNS Access:** A registered domain with permissions to create `A` (and optional `AAAA`) records pointing to the VM's static public IP.
* **Local / CI Development Tools (Optional on VM, Required for Local CI Testing):** Python `3.12`, `pytest`, `pytest-django`, `pytest-mock`, `coverage`, and [`act`](https://github.com/nektos/act) to run `.github/workflows/tests.yml` locally.

## 3. Step-by-Step Deployment

### Step 1: Update Debian 12 and Install Docker

SSH into your `debian-12-bookworm-v20260921` VM (if you plan to use a different distribution or server use the docker installation instructions found on the docker website) and install Docker Engine and the Compose v2 plugin:

```bash
sudo apt-get update && sudo apt-get upgrade -y
sudo apt-get install -y ca-certificates curl gnupg git ufw

# Add Docker's official GPG key
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/debian/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg

# Add the Debian Bookworm Docker repository
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/debian \
  bookworm stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# Allow your user to run Docker without sudo (log out and back in to apply)
# This step is optional, we wanted to keep using sudo to remain as secure as possible.
sudo usermod -aG docker "$USER"
```

### Step 2: Configure the Firewall (This example uses ufw but google cloud firewall or other firewall solutions will also work)

```bash
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw --force enable
sudo ufw status
```

### Step 3: Clone the Repository and Verify Directory Structure

```bash
sudo mkdir -p /opt/senior-forum
sudo chown -R "$USER":"$USER" /opt/senior-forum
cd /opt/senior-forum

# If forking or extending Senior Forum in your own repo use that repo
# if you just want to deploy our Senior Forum use our github repo here
git clone <your-repository-url> .
```

Verify the expected project layout and ensure the runtime directories required by `misagodocker.settings` exist:

```bash
ls -la forum/plugins/senior-forum/
mkdir -p forum/misago_docker/misago/{logs,userdata,theme/static,theme/templates}
```

### Step 4: Run `./appctl setup` to Initialize Environment & Database

Navigate to `forum/misago_docker` and run the Misago Docker setup script:

```bash
cd /opt/senior-forum/forum/misago_docker
chmod +x appctl
./appctl setup
```

`./appctl setup` guides you through the initial deployment and automates the core bootstrap tasks:
* Generates the `.env` configuration files (including `MISAGO_SECRET_KEY`, `VIRTUAL_HOST`, PostgreSQL credentials, and email provider settings).
* Builds and starts the Docker Compose stack (`postgres`, `redis`, and `misago`).
* Initializes the PostgreSQL database, runs Misago's initial migrations, collects static assets, and creates the initial administrator account.

### Step 5: Add LLM & Plugin Environment Variables

Developing and running with AI-enabled features requires setting the LLM environment variables read by the LLM plugins (`category_suggest`, `provider-suggestions`, `text-cleanup`, `ai-search`, and `thread-summarization`).

Set LLM environment variables from the following template into `config/misago.env`, filling in your preferred values

```env
LLM_PROVIDER=<preferred provider>
LLM_MODEL=<preferred model>
LLM_API_KEY=<your api key>
LLM_DEBUG=0
```


> **Important Security & Maintenance Rules for `.env`:**
> * **Never commit `.env` to Git.** If it is ever accidentally committed, **immediately delete the commit from repository history and rotate/change all API keys**.
> * **Keep `.env` up to date:** Update this file whenever new environment variables are added to the system.

### Step 6: Apply Plugin Configuration, Migrations, and Static Files

Rebuild and restart the containers so `misago` picks up the newly added plugin environment variables, then apply any custom plugin migrations and re-collect static files:

```bash
# Rebuild and restart containers with updated environment variables
./appctl rebuild

# Apply any custom plugin database migrations
docker compose exec misago python manage.py migrate --noinput

# Collect static files
./appctl collectstatic

# Verify all containers are healthy
docker compose ps
```

### Step 7: Apply custom CSS and styling

Log in to the Misago Admin Control Panel at `https://<your-domain>/admincp/` and navigate to the themes section to apply our included `navbar_changes.css` and `accessibility_changes.css` found in `forum/custom`

### Step 8: Backup Management

Use `./appctl backup` to backup the installation, this automatically saves backups on the VM at `forum/misago_docker/backups`. We recommend using an external storage to keep backups safe and secure in the event a server issue happens. Misago by default will backup automatically once a day.

### Step 9: Run the Automated Test Suite (Optional Validation)

You can verify plugin functionality inside the running container or simulate the full GitHub Actions workflow from the repository root:

```bash
# Inside the Misago Docker container
docker compose exec misago pytest plugins/senior-forum --cov=plugins/senior-forum --cov-report=term-missing

# Or simulate GitHub Actions locally from the repo root using 'act' (/opt/senior-forum)
cd /opt/senior-forum
act push -j plugin-tests
```
## 4. Environment Variables

Configure these variables in `forum/misago_docker/config/misago.env` (and/or `config/*.env` generated by `./appctl setup`). Note that inside Docker Compose, database and Redis hostnames **must** use the Docker service names (`postgres`, `redis`), whereas GitHub Actions CI uses `localhost`. The only variables that should need to be changed manually are the LLM variables, all others should be set by `./appctl setup` or appropriate `./appctl` command. Typing `./appctl` in the terminal will display a list of commands.

| Variable | Example / Production Value | Purpose |
| :--- | :--- | :--- |
| `MISAGO_SECRET_KEY` | `<64-char-random-string>` | Django cryptographic signing key (generated by `./appctl setup`). Must be unique and secret in production. |
| `MISAGO_DEBUG` | `no` | Disables Django debug mode and stack traces in production. |
| `VIRTUAL_HOST` | `forum.example.org` | Public domain name configured via `./appctl` for `nginx-proxy` routing and Django allowed hosts. |
| `LETSENCRYPT_HOST` | `forum.example.org` | Domain name(s) used by `nginx-lets-encrypt` to request and renew TLS certificates. |
| `LETSENCRYPT_EMAIL` | `admin@example.org` | Contact email required by Let's Encrypt for certificate notices (configured via `./appctl setup`). |
| `MISAGO_EMAIL_PROVIDER` | `smtp` (or `console` in dev/CI) | Controls outbound email delivery for account activation and notifications (configurable via `./appctl email`). |
| `MISAGO_SEARCH_CONFIG` | `english` | PostgreSQL full-text search language configuration. |
| `POSTGRES_DB` | `misago` | PostgreSQL database name. |
| `POSTGRES_USER` | `misago` | PostgreSQL application user. |
| `POSTGRES_PASSWORD` | `<strong-random-password>` | PostgreSQL user password (generated by `./appctl setup`). |
| `POSTGRES_HOST` | `postgres` | Database host (`postgres` in Docker Compose; `localhost` in GitHub Actions). |
| `CACHE_REDIS_URL` | `redis://redis:6379/1` | Redis URL for Django cache (stores hashed `senior:suggest:*` and AI cache entries). |
| `CELERY_BROKER_URL` | `redis://redis:6379/0` | Redis URL for the Celery background task broker. |
| `MISAGO_PLUGINS` | `/misago/plugins` | Path where Misago discovers custom plugins (`geolocate`, `category_suggest`, `provider-suggestions`, `voice-to-text`, `text-cleanup`, `ai-search`, `thread-summarization`). |
| `GEOCODER_USER_AGENT` | `senior-forum-prod` | User-Agent string sent to the geocoding API (required by Nominatim/OSM policies). |
| `DJANGO_SETTINGS_MODULE` | `misagodocker.settings` | Points Django/pytest to the project settings module. |
| `CSRF_TRUSTED_ORIGINS` | `https://forum.example.org` | Required HTTPS origin(s) for Django CSRF validation behind the proxy. |
| `LLM_PROVIDER` | `gemini` (options: `gemini`, `openai`) | Selects the backend LLM provider used by the AI-enabled plugins. |
| `LLM_MODEL` | `gemini-3.5-flash-lite` (or `fake` in tests) | Target LLM model identifier read by the LLM plugins. |
| `LLM_API_KEY` | `<your-llm-api-key>` | Server-side API key for the configured `LLM_PROVIDER`. Never commit to Git; rotate immediately if exposed. |
| `LLM_DEBUG` | `0` in production (`1` for verbose debug output) | Toggles LLM debug output (`0` = off, `1` = on). Keep `0` in production. |

## 5. External Services & Keys

1. **Geocoding Service (`geolocate` plugin):**
   * Resolves caregiver/provider locations into geographic coordinates.
   * Requires a descriptive `GEOCODER_USER_AGENT` (e.g., `senior-forum-prod`) and, if using a commercial geocoder, a restricted API key stored in `.env`.
   * Enforce rate limits and timeouts so slow geocoding responses never block user profile updates or post submissions.

2. **AI / LLM (`category_suggest`, `provider-suggestions`, `text-cleanup`, `ai-search`, `thread-summarization`):**
   * Accessed exclusively server-side through the plugin service layers—never expose API keys to frontend JavaScript.
   * **Category Suggest (`category_suggest`):** Recommends forum categories via `/senior/api/suggest-category/` with input truncation (`MAX_TITLE`, `MAX_BODY`), per-user rate limiting (HTTP `429`), SHA-256 hashed Redis caching (so raw post text is never stored in cache keys), and graceful degradation (`{"enabled": True, "suggestion": None}` on failure).
   * **Provider Suggestions (`provider-suggestions`):** Calls the AI/LLM endpoint in the same server-side pattern to suggest relevant senior care providers, medical facilities, and community resources displayed in the `.resource-helper` box. Uses caching, input caps, and graceful fallback so thread viewing and posting never fail if the AI provider times out.
   * **Text Cleanup (`text-cleanup`):** Cleans up spoken or typed draft text for punctuation and clarity. Enforce input length limits and timeouts so drafts are never lost if the API is unavailable.
   * **AI Search (`ai-search`):** Searches forum posts using AI-assisted retrieval/ranking. Cap query length and result window size to control token usage.
   * **Thread Summarization (`thread-summarization`):** Summarizes long forum threads/posts. Cache generated summaries in Redis (keyed by thread ID and latest post ID/timestamp) to avoid redundant LLM calls.
   * Automated tests use `unittest.mock` and the `fake` provider so CI never consumes paid API credits.

3. **Speech-to-Text / Browser Audio (`voice-to-text` plugin):**
   * If using the browser's Web Speech API, no external API key is required, but **HTTPS is mandatory** for microphone access.
   * If using a server-side transcription API (e.g., Whisper/cloud speech-to-text), store the API key in `.env`, enforce audio upload size limits in the reverse proxy (`client_max_body_size`), and discard temporary audio buffers immediately after transcription.

4. **Email Delivery Service (SMTP / Transactional Provider):**
   * Required in production for user registration verification and password resets (`MISAGO_EMAIL_PROVIDER`). Use a dedicated transactional email provider (e.g., Postmark, SendGrid, Mailgun, or AWS SES) with SPF/DKIM DNS records configured.

5. **GitHub Actions (CI/CD):**
   * `.github/workflows/tests.yml` runs automatically on pushes to `main` and pull requests. It uses ephemeral CI-only secrets (`ci-only-password`, `ci-only-not-a-real-secret-key-...`) and requires no production credentials.

## 6. Cost & Hosting Notes

| Resource | Recommended Tier | Estimated Monthly Cost | Notes |
| :--- | :--- | :--- | :--- |
| **Compute VM (Debian 12)** | 2 vCPU, 4 GB RAM, 30–40 GB SSD (e.g., GCP `e2-medium` / `e2-standard-2` or equivalent VPS) | ~$20 – $40 / mo | Self-hosting Postgres & Redis on the same VM minimizes cost and operational complexity. |
| **TLS Certificates** | Let's Encrypt (Certbot / Caddy) | $0 | Free automated issuance and renewal. |
| **AI / LLM & Speech APIs** | Pay-as-you-go (`category_suggest`, `provider-suggestions`, `text-cleanup`, `ai-search`, `thread-summarization`) | ~$5 – $20 / mo | Kept low via Redis caching (especially for thread summaries, provider suggestions, and category suggestions), input length caps, and per-user rate limits. Set a hard monthly spend cap in the provider dashboard. |

**Scaling Note:** If traffic grows beyond a single VM, migrate PostgreSQL and Redis to managed cloud instances (e.g., Cloud SQL and Memorystore) to gain automated failover and point-in-time recovery, and update `POSTGRES_HOST`, `CACHE_REDIS_URL`, and `CELERY_BROKER_URL` in `.env`.

## 7. SSL / Domain / DNS

Misago Docker manages domain routing and Let's Encrypt HTTPS certificates automatically through its bundled `nginx-proxy` and `nginx-lets-encrypt` containers—configured directly via `./appctl`.

### 1. Point DNS Records to the Debian VM

Before running `./appctl setup` or changing your domain, configure your DNS records at your registrar or DNS provider:

* Create an `A` record for your primary domain (e.g., `forum.example.org` or root `@`) pointing to the static public IPv4 address of your VM.
* If hosting on a root domain, also create an `A` (or `CNAME`) record for `www` pointing to the same IP. Misago automatically configures a `301` redirect between the `www` and non-`www` hostnames.
* Verify DNS propagation before issuing certificates:

  ```bash
  dig +short forum.example.org
  ```

> **Note:** `misago_docker` does not serve the forum over a raw IP address (requests to the IP return `503`). Always access the site via the configured domain name.

### 2. Initial Domain & Automatic Let's Encrypt SSL (`./appctl setup`)

During initial deployment (`./appctl setup` inside `forum/misago_docker`), the wizard asks for:

1. **Site Hostname:** The domain name pointed to your VM (populates `VIRTUAL_HOST` and `LETSENCRYPT_HOST`).
2. **Let's Encrypt Email:** An email address for certificate renewal/expiration notices (populates `LETSENCRYPT_EMAIL`).

Once setup finishes, `nginx-lets-encrypt` automatically validates your domain over port `80` (ACMEv2), issues a free TLS certificate, enables HTTPS on port `443`, redirects all HTTP traffic to HTTPS, and handles automatic certificate renewal. Valid HTTPS is also strictly required so modern browsers permit microphone access for the `voice-to-text` plugin.

### 3. Changing the Domain or Hostname Later (`./appctl`)

If you need to move Senior Forum to a new domain or subdomain after initial deployment, use `./appctl` rather than manually editing `docker-compose.yml`:

1. Point the new domain's DNS `A` record to the VM's public IP and confirm propagation with `dig +short <new-domain>`.
2. Navigate to `forum/misago_docker` and run `./appctl hostname` to change hostname setup
   ```bash
   cd /opt/senior-forum/forum/misago_docker
   ./appctl hostname
   ```

   Update the hostname and Let's Encrypt email when prompted so `VIRTUAL_HOST`, `LETSENCRYPT_HOST`, and `LETSENCRYPT_EMAIL` are updated cleanly.
3. Rebuild and restart the containers so `misago`, `nginx-proxy`, and `nginx-lets-encrypt` pick up the new domain and request a fresh TLS certificate:

   ```bash
   ./appctl rebuild
   ./appctl restart
   ```

4. If you explicitly set `CSRF_TRUSTED_ORIGINS` in `.env`, update it to `https://<new-domain>` and restart `misago`.
5. Log in to the Misago Admin Control Panel at `https://<new-domain>/admincp/` to verify any site name, forum address, or outbound email settings (`./appctl email` if your sender domain also changed).

## 8. Post-Deploy Verification

Run through this checklist after every deployment or update:

* [ ] **Container Health:** Run `docker compose ps` and confirm `misago`, `postgres`, and `redis` are all `Up` / `healthy`.
* [ ] **HTTPS & Redirects:** Visit `http://<your-domain>/` and confirm it redirects cleanly to `https://<your-domain>/` with a valid TLS certificate and HTTP `200`.
* [ ] **Database Migrations:** Run `docker compose exec misago python manage.py showmigrations` and verify there are no unapplied `[ ]` migrations.
* [ ] **Static Assets & UI Styling:** Open a thread containing the `.resource-helper` box and verify `#E6EEFA` background, `15px`/`17px` typography, `.rh-badge` pill styling, `44px` touch targets, and visible keyboard focus outlines.
* [ ] **Plugin Functional Checks:**
  * **`category_suggest`:** Verify `POST /senior/api/suggest-category/` returns `403` when unauthenticated and `200` with a valid suggestion payload when logged in.
  * **`provider-suggestions`:** Trigger provider suggestions on a caregiver thread and confirm the AI endpoint returns relevant provider/resource recommendations rendered cleanly inside the `.resource-helper` box.
  * **`geolocate`:** Verify location fields save and render without errors.
  * **`voice-to-text`:** Confirm the browser prompts for microphone permission over HTTPS and transcribes speech into the post composer.
  * **`text-cleanup`:** Test cleaning up a short spoken or typed draft and confirm the revised text returns cleanly without losing content.
  * **`ai-search`:** Run a sample query and verify relevant forum posts are returned.
  * **`thread-summarization`:** Trigger a summary on an existing multi-post thread and confirm a concise summary renders.
* [ ] **Logs Check:** Inspect `docker compose logs --tail=100 misago postgres redis` for unhandled Python tracebacks, `OperationalError`, or Redis connection failures.
* [ ] **CI Pipeline:** Confirm the latest commit on GitHub Actions shows a passing `plugin-tests` job and renders per-plugin coverage breakdowns plus the `Overall Total` in the workflow **Summary** tab.

## 9. Troubleshooting

### 1. Database or Redis Connection Refused (`localhost` vs. Docker Service Names)

* **Symptom:** `misago` fails to connect to PostgreSQL or Redis with `Connection refused` on `127.0.0.1:5432` or `6379`.
* **Fix:** Inside Docker Compose, containers communicate over the Docker network using service names (`POSTGRES_HOST=postgres`, `CACHE_REDIS_URL=redis://redis:6379/1`, `CELERY_BROKER_URL=redis://redis:6379/0`). Only use `localhost` in GitHub Actions CI or host-level scripts.

### 2. Missing Static Files or Unstyled `.resource-helper` Box

* **Symptom:** After pulling new plugin CSS/JS changes, the forum returns `404` for static assets or `.resource-helper` appears unstyled.
* **Fix:** Re-run `docker compose exec misago python manage.py collectstatic --noinput` and hard-refresh the browser. Ensure the `theme/static` and `theme/templates` directories exist under `forum/misago_docker/misago/`.

### 3. Voice-to-Text Microphone Blocked or Failing

* **Symptom:** Clicking the microphone button in the `voice-to-text` plugin fails silently or reports `NotAllowedError` / unsupported context.
* **Fix:** Verify the site is being accessed over `https://` with a valid TLS certificate (browsers disable microphone APIs on plain `http://`). If using server-side transcription, check that the reverse proxy allows the audio upload payload size (`client_max_body_size 10m;`) and that the speech API key is set in `.env`.

### 4. `403 Forbidden` (CSRF Verification Failed) Behind Reverse Proxy

* **Symptom:** Login or plugin POST endpoints (such as `/senior/api/suggest-category/`, `text-cleanup`, or `thread-summarization`) fail with a CSRF error after enabling HTTPS.
* **Fix:** Verify `CSRF_TRUSTED_ORIGINS` includes `https://<your-domain>` (with the `https://` scheme) and that your reverse proxy forwards `X-Forwarded-Proto: https` and `Host`.

### 5. `503 Service Unavailable` or TLS Certificate Not Issuing

* **Symptom:** Visiting the server IP returns `503`, or HTTPS shows an invalid/untrusted certificate after `./appctl setup` or a domain change.
* **Fix:** Always access the site via your configured domain name (not raw IP). Verify DNS propagation (`dig +short <your-domain>`), confirm ports `80` and `443` are open in `ufw` and not in use by another host web server, and inspect `docker compose logs nginx-lets-encrypt` for ACME validation errors or Let's Encrypt rate-limit notices.

### 6. `pytest` Coverage Report Shows "No data to report" or Missing Plugin Breakdown

* **Symptom:** Running `coverage report` outputs `No data to report` or does not separate plugins.
* **Fix:** Ensure `pytest` is invoked with `--cov=../../plugins/senior-forum --ds=misagodocker.settings` from `forum/misago_docker/misago`, and that `PYTHONPATH` includes both `forum/plugins` and `forum/misago_docker/misago`. In GitHub Actions, view the rendered per-plugin coverage tables under the workflow run's **Summary** tab (not the raw step log).

### 7. When testing: `multidict` / `uwsgi` C Compilation Failures or `ResolutionImpossible` (ARM64 / Python 3.12)

* **Symptom:** `pip install -r requirements.txt` fails with GCC errors (`-Wint-conversion`, `-Wincompatible-pointer-types`) when building `uwsgi` or `multidict==6.0.4`, or fails with `ResolutionImpossible` because `misago==0.39.6` hard-pins `multidict==6.0.4`.
* **Fix:** This is handled in `.github/workflows/tests.yml` (and should be mirrored on any ARM64 dev/CI host) by excluding `uwsgi`, `multidict`, and `misago` from `requirements.txt`, enforcing `multidict>=6.1.0` via a constraints file, and installing Misago with `--no-deps`:
  ```bash
  echo "multidict>=6.1.0" > constraints.txt
  grep -vE "uwsgi|multidict|misago" requirements.txt > requirements-test.txt
  pip install --prefer-binary -c constraints.txt -r requirements-test.txt
  pip install --no-deps misago==0.39.6
  pip install --prefer-binary "multidict>=6.1.0"
  ```


