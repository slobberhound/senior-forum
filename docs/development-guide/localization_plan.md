### Location Request
The location request will be a button (linked to a javascript action) that appears when you are creating a thread titled: "Add Location"
Clicking on this will send a location request to the user's browser, and, if accepted, that Lat/Lon data will be sent to a custom-made API endpoint.
### Encoding Location
Location data will not be saved as Lat/Lon coordinates, but reverse geo-coded to the nearest city. This city data is what will be saved to threads. Users will only be able to submit location data through their browser, no custom text.
### Saving Location
Location data is saved as a new model **ThreadLocation** with fields: Title (to match with **Thread** model) City, Region, Lat, Lon (note that lat/lon are the coordinates of the nearest city, not the same as the browser's location data)
This data will require a migration - TBD how the specifics of that goes.
### Deleting Location
Users will need to be able to remove locations from posts. For this effort, a custom API endpoint will need to be created to modify DB items. 
### Displaying Location
Location will be displayed as a tag in two places: Viewing threads via their own webpage, and in threadlists.
I.e, threadslist/thread.html, and thread/header.html
### Next tasks
Implementation of requesting, encoding, saving/deleting location, and displaying it.
Implementation for searching location.
Testing, Documentation
### Example JS Code
JS code will use the navigator.geolocation.getCurrentPosition() function call and send data as a JSON request to our defined API endpoint.
### Table (AI-Generated, for general understanding/planning and not law)
Code | Location | Purpose | Override?
-- | -- | -- | --
Thread header template | misago/theme/templates/misago/thread/header.html | Adds the "Add location" button, edit/remove controls and the location tag | Yes (replaces Misago's template of the same path)
Thread list row template | misago/theme/templates/misago/threadslist/thread.html | Shows the location tag in thread lists | Yes (replaces Misago's template)
Button script | misago/theme/static/senior/location.js | Browser geolocation request, manual city fallback, fetch to the endpoint | No (new file)
Settings override | misago/misagodocker/settings_override.py | Registers the plugin if needed, geocoder provider and timeouts; reads the key from the environment | No (new file; it uses upstream's override hook but only adds new values)
URL override | misago/misagodocker/urls_override.py | Includes the plugin's search page URLs | No (new routes; it would only override if a path collided with an existing Misago route)
Geocoder API key | config/misago.env or another env file read by the compose services (gitignored) | Keeps secrets out of the repo | No (configuration)
Compose override (optional, dev only) | docker-compose.override.yml | Bind-mounts misago/plugins/ so Python edits need only a restart | Yes (redefines part of upstream's docker-compose.yaml)
Ignore rules | .gitignore | Keeps config/misago.env, misago/static/, misago/media/, logs/ and backups/ out of commits | Yes if edited inside the subtree (it's an upstream file); No if you put the rules in your parent repo's .gitignore instead, which I'd prefer
Privacy/terms text | Misago admin panel (stored in the database) | Discloses location use and the geocoding provider | No (content, not code)
Customizations log | CUSTOMIZATIONS.md in your repo | Lists overridden templates and the Misago version they were copied from, for upgrades | No (documentation)
Plugin manifest and packaging | misago/plugins/senior-forum/pyproject.toml and senior_forum/misago_plugin.py | Declares the plugin and its dependencies for bootstrap_plugins | No
Model | senior_forum/models.py | ThreadLocation table linked to Thread | No (adds a table; Thread is unchanged)
Migrations | senior_forum/migrations/ | Create the new table | No
Geocoding module | senior_forum/geocoding.py | Reverse (lat/lon → city) and forward (city → centroid) lookups, with caching | No
Save/remove endpoint | senior_forum/api.py | Permission checks, geocoding, writes ThreadLocation and the plugin_data display copy | No (new endpoint registered through the apipatterns hook, which adds routes rather than replacing existing ones)
Hook registration | senior_forum/apps.py (or the manifest) | Registers the endpoint at startup | No
Search view and URLs | senior_forum/views.py and urls.py | City + radius search with the visibility filter | No
Search page template | senior_forum/templates/senior_forum/search.html | Form and results page | No (new template with a new path)
Tests | senior_forum/tests/ | Endpoint, permissions, distance filter | No
