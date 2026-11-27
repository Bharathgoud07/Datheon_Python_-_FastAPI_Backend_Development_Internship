# User Authentication and RBAC API

A small FastAPI example with in-memory account storage, bcrypt password hashes,
JWT bearer tokens, and `admin`/`user` roles. It uses no database.

## Setup

From this directory, create and activate a virtual environment, then install
the dependencies:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env`, generate a fresh random value as shown in the
example file, and set it as `JWT_SECRET` in the terminal before starting the
API. The application reads the secret from the environment and rejects values
shorter than 32 UTF-8 bytes. Do not commit `.env` or use the example file's
blank value as a signing key.

For PowerShell, set the value for the current terminal session:

```powershell
$env:JWT_SECRET = "paste-a-fresh-random-secret-here"
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000/docs` to try the endpoints.

## Endpoints

- `POST /register` creates a regular user; duplicate usernames or email
  addresses return `409 Conflict`.
- `POST /token` accepts OAuth2 form fields `username` and `password`, then
  returns a signed access token valid for 30 minutes.
- `GET /users/me` returns the authenticated user's public profile.
- `GET /admin/dashboard` is available only to authenticated administrators.

Registration always assigns the `user` role. For this in-memory example,
administrators must be provisioned by trusted application code; never let a
public registration request choose its own role. All accounts and roles are
lost when the process restarts. A production system should use persistent
storage and a controlled administrator-provisioning process.

## Password and token safety

Passwords are hashed with the `bcrypt` package directly. Passlib is deliberately
not used: the Task 2 environment has bcrypt 5.0.0, which is incompatible with
the installed Passlib 1.7.4 backend. The API limits passwords to 72 UTF-8 bytes,
the maximum accepted by bcrypt 5, and never returns hashes from API responses.

JWTs use HS256 and carry the account subject, role, and expiration. The secret
must remain private and should be rotated in deployments. The role embedded in
the token is validated, while authorization uses the role currently stored for
the account.

## Tests

Run the API tests with:

```powershell
python -m pytest -v
```

Tests replace the in-memory user dictionary for each case, so they do not
change the running application's sample state.
