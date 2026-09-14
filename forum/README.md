# Community Forum Backend

This directory contains the containerized Flarum 2.0 backend for the platform. The environment is created via Docker Compose, utilizing Nginx as the web server, PHP-FPM for the application layer, and PostgreSQL for the database.

## 1. Initial Configuration

Before starting the environment for the first time, you must create a local environment file for the PostgreSQL credentials. 

```bash
# Copy the template to create your local .env file
cp example.env .env
```
*Note: Ensure `.env` is populated with `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_DB` before proceeding. This file is ignored by Git.*

## 2. Environment Lifecycle

These are the primary Docker commands used to manage the container lifecycle from the root `forum/` directory.

```bash
# Start the environment in the background
docker compose up -d

# Stop the environment without destroying data
docker compose down

# Force a rebuild of the Flarum image (Required when modifying the Dockerfile)
docker compose up -d --build

# TEARDOWN: Stop the environment AND wipe the database volume entirely 
# WARNING: This deletes all forum data!
docker compose down -v
```

## 3. Flarum Application Management

Because Flarum runs inside a container, application-level commands must be executed through the Docker `exec` wrapper.

```bash
# Force Composer to update Flarum 2.0 core and dependencies (allows beta packages)
docker compose exec flarum composer update -W

```

## 4. Directory & Volume Mapping

*   **Database:** PostgreSQL data is persisted in a named Docker volume (`pgdata`).
*   **Web Server:** Nginx routing is controlled by `./server/default.conf` which overwrites the container's default configuration.
*   **Application:** The core Flarum application is mounted from `./flarum/src`. Session data in `./flarum/src/storage/` is explicitly ignored by Git.

## 5. Troubleshooting & Logs

If the web interface fails to load at `http://localhost:8080`, use these commands to diagnose the issue:

```bash
# Check the health status of all containers
docker compose ps

# View the database startup logs (check for authentication or health check errors)
docker compose logs db

# View the web server logs (check for Nginx syntax errors in default.conf)
docker compose logs server
```
