# Environment Variable Audit

## Purpose

Review environment-variable handling in the Senior Forum project to identify
configuration inconsistencies, reduce the risk of committing credentials,
and document deployment configuration concerns.

## Files Reviewed

- `.gitignore`
- `forum/.env` (variable names only)
- `forum/misago_docker/docker-compose.yaml`
- `forum/misago_docker/misago/misagodocker/settings.py`
- `forum/misago_docker/appctl`
- `forum/misago_docker/wizard/config.py`
- `.github/workflows/tests.yml`
- `.github/workflows/cd.yml`

## Findings

### 1. Local environment file protection

The root `.gitignore` was updated to ignore `forum/.env` and files matching
`forum/.env.*`, while allowing `.env.example` and `.env.sample` templates.

`git check-ignore` confirmed that `forum/.env` and
`forum/misago_docker/config/misago.env` match ignore rules.

Neither environment file was listed as tracked by Git during this audit.

### 2. Database configuration

The deployment Compose file uses `MISAGO_POSTGRES_DB`,
`MISAGO_POSTGRES_USER`, `MISAGO_POSTGRES_HOST`, and
`MISAGO_POSTGRES_PASSWORD` for database configuration. It passes the database
settings to application containers using the standard `POSTGRES_*` names.

The Compose file currently defines a predictable fallback for the database
password. This is unsafe for a production deployment if the fallback is used.

The local `forum/.env` uses `POSTGRES_*` variable names, which differ from the
`MISAGO_POSTGRES_*` names used for Compose interpolation. It is also located
outside the `forum/misago_docker` Compose directory. Confirm the production
server's configuration before changing variable names or requiring a new
variable.

### 3. Misago application configuration

The Misago settings module reads environment variables for the secret key,
debug mode, allowed hosts, database connection, email providers, and optional
services.

The setup script creates configuration files through the Misago wizard.
The local `forum/misago_docker/config/misago.env` file was absent during this
audit. The absence of this local file does not establish that the production
server is missing its configuration.

### 4. Continuous integration

The test workflow defines database credentials and an application secret for
automated testing. These values are labeled as test-only configuration and
should not be reused for production.

### 5. Continuous deployment

The deployment workflow connects to the Compute Engine VM through SSH,
updates the repository and submodules, builds the application services, and
restarts those services.

The workflow does not explicitly validate the presence of the production
database password or application secret before deployment. The production
server's environment and Compose configuration need to be checked before
changing required variables.

## Recommended Follow-up

1. Confirm how the production VM supplies the `MISAGO_POSTGRES_*` variables.
2. Confirm that production uses a strong, unique database password and a
   properly configured application secret key.
3. Consider replacing the predictable database-password fallback with required
   variable validation after confirming the server configuration.
4. Add safe pre-deployment checks that validate required configuration without
   printing secret values.
5. Keep real credentials out of source control and use placeholder-only
   environment templates where documentation is needed.

## Verification Performed

- Checked Git ignore rules for local environment files.
- Confirmed the environment files were not listed as tracked files.
- Reviewed Compose variable references and application environment lookups.
- Reviewed the setup script and its configuration-file path.
- Reviewed the CI and CD workflow configuration.
- Ran `git diff --check`; no whitespace errors were reported.

## Current Status

The local ignore-rule change is verified. The predictable database-password
fallback and production environment configuration remain follow-up items;
they have not been changed as part of this audit.
