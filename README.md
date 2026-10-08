# senior-forum
Senior forum is a website devoted to senior citizen caregivers, with the express purpose of aiding caregivers in giving and receiving advice, connecting with their community, and finding useful statistics. 

# Project Goal
The problem with searching for advice on the internet is sorting through anecdotal evidence, expert advice, and scientific data. While some medical fields can suffice on research alone, the interpersonal relationships necessary of caregivers, nurses, and home health aides when working with the elderly requires a more heuristic approach. 

A forum-based site allows these professionals to easily communicate with each other and find solutions using a network of invested professionals. Features like threads are the most natural way of containing conversations, while sorting options like tags and location based info helps users get the advice most pertinent to their problem.

# Features
Our project currently support a variety of common forum features, such as:
- Thread-based conversations
- Sorting by Topic
- Location tags on threads, with search by city and radius (in development)
- Voice to Text
- LLM Integration

In addition, the site will focus on supporting a wide range of accessibility features for the hearing and vision impaired.

# Built with
The forum runs on [Misago](https://misago-project.org) 0.39.6, deployed with
[Misago-Docker](https://github.com/rafalp/misago_docker) (Docker Compose: Misago, PostgreSQL, Redis, Celery, nginx).
Our own features are written as Misago plugins, so we don't modify Misago or Misago-Docker files.

# Repository layout
| Path | What it is |
|---|---|
| `forum/misago_docker/` | Misago-Docker, included as a git subtree (upstream code plus our `docker-compose.override.yml`) |
| `forum/plugins/` | Our Misago plugins, mounted into the containers. See `forum/plugins/README.md` |
| `forum/custom/` | Legacy branding assets and accessibility CSS from the earlier setup, not yet ported to a plugin |
| `docs/` | Decisions, investigations, development guide, testing and user documentation |

# Setup
You need Git, Docker with the Compose plugin, and a Linux shell (we use Ubuntu on WSL2).

1. Clone this repository and check out the branch you're working on.
2. Run the setup wizard:

```bash
   cd forum/misago_docker
   ./appctl setup
```

   Answer the prompts: hostname `localhost`; any Let's Encrypt e-mail address (no certificate is issued for
   localhost); locale `en-us`; your timezone; e-mail provider `0` (none); initialize the database `Y`; then
   choose your own admin username and password. The wizard builds and starts everything (about 3 minutes
   the first time).
3. Open the forum at <http://localhost:8080> and the admin panel at <http://localhost:8080/admincp/>.
   Port 8080 is published by `forum/misago_docker/docker-compose.override.yml`. If port 80 is free you can also
   use <http://localhost>.
4. Check that the plugin is loaded via the Admin Control Panel by checking for it under plugins.

If setup fails on port 80, something else is using it (on Ubuntu this is often Apache:
`sudo systemctl disable --now apache2`).

# Working on the project
Run Docker commands from `forum/misago_docker`:

```bash
docker compose up -d                              # start
docker compose down                               # stop (-v: deletes the database, should never be run once the system is deployed)
docker compose restart misago celery-worker       # reload after changing plugin Python code
./appctl collectstatic                            # then restart, after changing static files like site.js
```

Don't edit Misago or Misago-Docker files. Add or change a plugin in `forum/plugins/`, and see
`forum/plugins/README.md` for what goes where.

# Customizing the look
Branding images and the accessibility stylesheet live in `forum/custom/`. The `set_branding` command and
its workflow come from the earlier setup and haven't been ported to a plugin, so don't expect them to
work with the current stack. The theme upload steps in `forum/custom/adding_custom_assets.md` (ACP:Themes) still apply.
