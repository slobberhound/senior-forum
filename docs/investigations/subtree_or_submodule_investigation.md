###### The following table was created by running the appctl setup wizard and monitoring tracked changes, and Commit answers whether the paths should be added to .gitignore or not. They were formatted by Claude, so ignore the AI-voice ness

| File Path | Purpose | Commit? |
| ---- | ---- | --- |
config/misago.env | Site config from the wizard (hostname, locale, timezone, and likely secrets) | No: secrets
config/vhost.d/ | Generated nginx vhost config | Probably not
docker-compose.override.yml | Your port override, so a file you own | Yes: this is an override
misago/media/avatars/ | Runtime data (default avatar gallery) | No
misago/static/... | collectstatic output (admin, rest_framework, debug_toolbar, misago, and so on) | No

###### This table marks where overrides will live for different changed elements.

Element to Change | Place to Change 
-- | -- |
Colors, CSS, JS, images | theme/static/ | 
Add elements or scripts to a page | theme/templates/ override (or plugin hook) |
Django settings | settings_override.py | 
Add or replace URLs and views | urls_override.py or plugin | 
Ports, env, services | docker-compose.override.yml | 
New tables or data on users, threads, categories | Plugin with own models / plugin_data | 
Change or remove existing columns, alter core logic, replace the user model | Not possible via overrides | 

### Question Answers:
1. Adding custom elements means overriding templates.

2. More research needed on models, but Misago documentation points to them supporting additive features with migrations

3. Adding URL overrides allows us to replace existing views. 

4. Pure submodule doesn't work - settings_override.py, urls_override.py and plugins live in /misago-docker. Use a subtree or a fork.

### Code Examples

**Extending models (plugin, additive):**

**File: misago/plugins/senior-forum/senior_forum/models.py**

> from django.conf import settings
> from django.db import models
>
> class SeniorProfile(models.Model):
>   user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
>                                related_name="senior_profile")
>    care_group = models.CharField(max_length=100, blank=True)

The plugin needs a misago_plugin.py manifest and a pyproject.toml (which bootstrap_plugins installs), plus migrations created with manage.py makemigrations. Rebuild afterwards. To change an existing **column**, there's no override route, only a Misago fork.

**Overriding a template:** 
copy the original to the same relative path under misago/theme/templates/, edit it, then restart. 

**Overriding a view:**

**File: urls_override.py**
> from django.urls import re_path
> from senior_forum.views import SeniorThreadView   # subclass of Misago's view
>
> urlpatterns = [
>    re_path(r"^t/(?P<slug>[-a-zA-Z0-9_]+)/(?P<pk>\d+)/$", SeniorThreadView.as_view()),
> ]
