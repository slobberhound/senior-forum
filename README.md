# senior-forum
Senior forum is a website devoted to senior citizen caregivers, with the express purpose of aiding caregivers in giving and receiving advice, connecting with their community, and finding useful statistics. 

# Project Goal
The problem with searching for advice on the internet is sorting through anecdotal evidence, expert advice, and scientific data. While some medical fields can suffice on research alone, the interpersonal relationships necessary of caregivers, nurses, and home health aides when working with the elderly requires a more heuristic approach. 

A forum-based site allows these professionals to easily communicate with each other and find solutions using a network of invested professionals. Features like threads are the most natural way of containing conversations, while sorting options like tags and location based info helps users get the advice most pertinent to their problem.

# Features
Our project will support a variety of common forum features, such as:
- Thread-based conversations
- Sorting by Topic
- Voice to Text

In addition, the site will focus on supporting a wide range of accessibility features for the hearing and vision impaired.

# Project Status
This project is currently in its design phase.

## Local setup

1. Copy the environment template and fill in local values:
   cp .env.example .env

2. Build and start everything:
   docker compose up -d --build

3. First run only — Flarum needs an initial install pass:
   Visit http://localhost:8080 and follow the installer.

4. If you ever need a clean slate (fresh DB, re-seeded data):
   docker compose down -v
   docker compose up -d --build

Notes:
- Never commit `.env` — only `.env.example`.
- `vendor/` is intentionally git-ignored; it's rebuilt automatically
  from `composer.lock` on every image build.
- File permissions inside the `flarum` container are fixed
  automatically on every container start via docker-entrypoint.sh —
  you shouldn't need to run any manual `chown`/`chmod` commands.