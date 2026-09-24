## Adding Themes Using the Admin Control Panel
To apply the accessibility_changes.css file, go to Misago's admin control panel (http://127.0.0.1:8000/admincp/), click on themes,
add a child theme of default, upload the .css file and the Monet.jpg image, and then activate the theme. 
This is needed for modifying CSS directly, instead of using python variables as 'set_branding.py' does.

## Extending Misago (adding new settings/objects)

Use this process any time you need to programmatically change something in
Misago (a setting, an icon, a category, anything)

### 1. Find where the concept lives in Misago's code

```bash
grep -rn "<keyword>" --include="*.py" Frontend/misago/
grep -rn "<keyword>" --include="*.html" Frontend/misago/templates/
```

### 2. Read the model to learn its real fields

```bash
cat Frontend/misago/<app>/models.py
```

### 3. Read how Misago's own admin form manipulates it

```bash
cat Frontend/misago/<app>/admin/forms.py
```

Misago's own admin UI already implements the correct way to create, update,
validate, and delete that object — resizing images, hashing filenames, clearing
old rows, cache invalidation. **Reuse those functions directly** rather than
reimplementing the logic.

### 4. Write or extend a management command

If the object fits naturally alongside an existing command (e.g. more
branding-related settings), add a new method there. Otherwise, create a new
command app following the same structure as `branding/`:

```bash
mkdir -p custom/<app_name>/management/commands
touch custom/<app_name>/__init__.py
touch custom/<app_name>/management/__init__.py
touch custom/<app_name>/management/commands/__init__.py
```

Then add it to `INSTALLED_APPS` in `custom/local_settings.py`:

```python
INSTALLED_APPS += ["custom.<app_name>"]
```

Follow the same internal pattern regardless of which file it lives in:

```python
def _set_<object>(self, ...):
    # 1. resolve/validate input (file exists? correct dimensions? correct mime?)
    # 2. delete/clear any existing rows this would replace
    # 3. call Misago's own save function, or replicate its exact field-setting pattern
    # 4. self.stdout.write(self.style.SUCCESS(...))
```

Wire the new flag into `add_arguments()` and dispatch it in `handle()`.

### 5. Verify the file actually saved correctly before running it

```bash
grep -n "def _set_\|def handle\|class Command" custom/<app_name>/management/commands/<command_name>.py
```

### 6. Run it

```bash
docker compose exec misago python manage.py <command_name> --<flag> [value]
```

### 7. Clear cache and hard-refresh

Add this at the end of `handle()` in any new command that touches
cached settings/objects:

```python
from django.core.cache import cache
cache.clear()
```

In the browser, hard-refresh (`Ctrl+Shift+R`) or use a private window.

### 8. If it crashes

```bash
docker compose logs misago --tail 30
```

## Worked example: `set_branding`

```bash
docker compose exec misago python manage.py set_branding \
  --name "Senior Forum" \
  --logo \
  --favicon \
  --apple-touch-icon
```

Each image flag accepts an optional filename (looked up in
`custom/branding/assets/`); omitting the filename falls back to a default
(`logo.png`, `favicon.png`, `apple_touch_icon.png`).