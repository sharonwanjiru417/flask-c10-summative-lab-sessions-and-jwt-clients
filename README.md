# Productivity Notes API

A Flask REST API with session-based authentication. Users can create, view, update and delete their own private notes. Passwords are hashed with bcrypt.

## Installation

From the repo root:

```bash
pipenv install
pipenv shell
cd server
flask --app app.py db upgrade
python seed.py
```

Seeding deletes existing users and notes.

## Run

From the `server` folder, inside `pipenv shell`:

```bash
python app.py
```

The API runs at http://localhost:5555.

To use the frontend, open a second terminal in the repo root:

```bash
cd client-with-sessions
npm install
npm start
```

Demo accounts: `demo1` or `demo2`, password `password123`.

## Endpoints

| Method | Path | Description | Success |
|---|---|---|---|
| POST | `/signup` | Create an account and log in (`username`, `password`, `password_confirmation`) | 201 |
| POST | `/login` | Log in (`username`, `password`) | 200 |
| DELETE | `/logout` | Log out | 204 |
| GET | `/check_session` | Get the logged-in user | 200 |
| GET | `/notes?page=1&per_page=10` | List your notes, newest first (`per_page` max 50) | 200 |
| POST | `/notes` | Create a note (`title`, `content`) | 201 |
| PATCH | `/notes/<id>` | Update your note's `title` and/or `content` | 200 |
| DELETE | `/notes/<id>` | Delete your note | 204 |

Errors: `401` not logged in or wrong credentials, `404` note not found or owned by another user, `422` invalid input.
