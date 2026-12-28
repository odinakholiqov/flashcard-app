# Flashcards

A small Django 4.2 app for studying with spaced repetition. Each card has a question, an answer and a box from 1 to 5.
Answering a card correctly moves it up one box (box 5 is the last); a wrong answer moves it back to box 1.

- `cards/`: the app (model, views, forms, templates, tests)
- `flashcards/`: project settings and root URLs
- `db.sqlite3`: the committed development database

## Install

Needs Python 3.12. On Linux or macOS, from the repo root:

```sh
python3.12 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
```

## Run

```sh
python manage.py runserver
```

Then open http://127.0.0.1:8000/. Cards you create, edit or answer there change the tracked `db.sqlite3`.

## Test

```sh
python manage.py check
python manage.py test
```

Tests use a temporary database, not `db.sqlite3`. GitHub runs the same commands on every pull request and on pushes to
`master` (`.github/workflows/tests.yml`).

## Before you commit

Python writes new `__pycache__` files that git does not ignore. Do not commit them, or local changes to `db.sqlite3`.
