# Senior Forum - Local Dev Environment
This contains the local development environment for the senior fourm, built on Misago. 
Use Misago_docker to create prod branch

## Setup & Initialization
To build the containers, install dependencies, compile the frontend, and initialize the database, run the development initialization script:
```
./dev init
```

## Running
Once initialized, start the forum by bringing up the Docker containers within the Misago folder:
```
docker compose up
```

- Forum URL: http://127.0.0.1:8000
- Admin Control Panel: http://127.0.0.1:8000/admincp/
- Default Admin Username: Admin
- Default Admin Password: password

## Initializing Custom CSS
For now, upload (and subsequently activate) the accessibility_changes.css file in the admin control panel, under themes, to view the custom branding created for senior forum. 

## Plugin Development
To run Django management commands (like database migrations or scaffolding new apps), execute them inside the running misago container:

### Run database migrations
```
docker compose exec misago python manage.py migrate
```
### Load test data into a running instance
```
docker compose exec misago python manage.py loaddevfixture
```

### Scaffold a new plugin app
```
docker compose exec misago python manage.py startapp plugin_name
```

