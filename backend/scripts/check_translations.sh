#!/bin/sh
# Fails when the German catalog misses strings from the code or has untranslated
# or fuzzy entries. Needs gettext (makemessages, msgattrib) on the host.
set -eu
cd "$(dirname "$0")/.."

export DJANGO_SECRET_KEY=check-translations DJANGO_DEBUG=true \
  POSTGRES_HOST=unused POSTGRES_DB=unused POSTGRES_USER=unused POSTGRES_PASSWORD=unused
PO=locale/de/LC_MESSAGES/django.po

before=$(cksum < "$PO")
uv run --frozen python manage.py makemessages -l de --no-obsolete --add-location=file \
  --ignore=.venv --ignore=node_modules --ignore=static --ignore=staticfiles > /dev/null
if [ "$(cksum < "$PO")" != "$before" ]; then
  echo "$PO was out of date and has been updated; translate the new entries."
  exit 1
fi

open=$(msgattrib --untranslated --no-obsolete "$PO"; msgattrib --only-fuzzy --no-obsolete "$PO")
if [ -n "$open" ]; then
  echo "$PO has untranslated or fuzzy entries:"
  echo "$open"
  exit 1
fi
