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
- LLM Integrations Including:
	- Category suggestions for posts
	- Provider suggestions for posts
	- Text clean up
	- Searching with AI
	- Thread summarization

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


# Documentation
Durable documentation intended for users, sponsors, future developers, deployers, and maintainers lives under [`docs/`](docs/):
- [Development Guide](docs/development-guide/)
- [User Guide](docs/user-guide/)
- [Deployment Guide](docs/deployment-guide/)
- [Testing Plan](docs/testing-plan.md)
- `docs/decisions/`, `docs/investigations/`, and `docs/recommendations/` as needed
