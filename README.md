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

# Setup

From /forum:

./Frontend/dev init

docker compose up -d

docker compose exec misago python manage.py set_branding --name "Senior Forum" --favicon
