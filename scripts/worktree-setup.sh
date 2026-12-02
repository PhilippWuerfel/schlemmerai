#!/bin/sh
# Make this checkout's app ready to use: start its services, load the
# ingredient suggestions, and reset the demo users and the admin (it prints
# their logins). Safe to rerun; it resets the demo users each time.
set -eu
cd "$(git rev-parse --show-toplevel)"
docker compose up -d --wait
docker compose exec web python manage.py load_ingredients
docker compose exec web python manage.py seed_demo
