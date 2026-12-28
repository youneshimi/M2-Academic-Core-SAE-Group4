#!/usr/bin/env bash
# Lance les tests communs du projet A dans un conteneur jetable.
#
# Usage, depuis Git Bash (ou bash sous Linux / macOS) :
#   bash tools/run-tests.sh                      -> les 60 tests
#   bash tools/run-tests.sh test_departments.py  -> un seul fichier
#
# Le script n'accepte qu'un nom de fichier test_*.py : on ne peut rien glisser
# d'autre dans la commande. .claude/settings.json l'autorise sans demande de
# permission, et interdit aux agents de le modifier.
set -euo pipefail

cd "$(dirname "$0")/.."

cible=/tests/projet_a
if [ "$#" -gt 1 ]; then
  echo "Refusé : donne au plus un nom de fichier, par exemple test_departments.py" >&2
  exit 2
fi
if [ "$#" -eq 1 ]; then
  if [[ ! "$1" =~ ^test_[a-z0-9_]+\.py$ ]]; then
    echo "Refusé : « $1 » n'est pas un nom de fichier test_*.py" >&2
    exit 2
  fi
  if [ ! -f "tests/projet_a/$1" ]; then
    echo "Refusé : tests/projet_a/$1 n'existe pas" >&2
    exit 2
  fi
  cible="/tests/projet_a/$1"
fi

# Git Bash sous Windows : sans cette variable, il déforme le chemin ./tests
export MSYS_NO_PATHCONV=1

# tests/ est monté en lecture seule (:ro) : même le conteneur ne peut pas les modifier
exec docker compose run --rm --no-deps \
  -v ./tests:/tests:ro \
  -e API_URL=http://backend:8000 \
  -e DATABASE_URL=postgresql://sae:sae@db:5432/sae \
  -e PYTHONDONTWRITEBYTECODE=1 \
  backend sh -c "pip install -q pytest httpx && python -m pytest $cible -q -p no:cacheprovider"
