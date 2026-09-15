#!/bin/sh
set -e

# Ensure Flarum's writable directories are owned correctly,
# even when this code is bind-mounted from the host (dev mode).
chown -R www-data:www-data /var/www/flarum
chmod 775 /var/www/flarum

exec "$@"