# SimpleSite

[![License](https://img.shields.io/badge/license-PolyForm%20Noncommercial%201.0.0-blue.svg)](https://github.com/SpionQuark/SimpleSite/blob/main/LICENSE.md)
![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)

Host a website in three lines of Python. SimpleSite is a thin, ergonomic layer over [Quart](https://quart.palletsprojects.com/)
that removes the boilerplate of serving static pages, without hiding Quart underneath if you ever need it.

```python
from SimpleSite.easyhost import App

app = App()
app.hostStatic("/", "<h1>Hello, world!</h1>")
app.run(port=8000)
```

![SimpleSite serving the three-line example above](https://raw.githubusercontent.com/SpionQuark/SimpleSite/main/docs/screenshot.png)

## Who this is for

You want to get a page or two on screen — a landing page, a status page, a small password-gated internal tool —
without reaching for a CMS like WordPress, and without writing the route, the view function and the template
wiring Quart (or Flask) asks for by hand every single time. SimpleSite is that middle ground: one call per page,
a real Quart app underneath, nothing hidden.

**Plain Quart**, for one static page:

```python
from quart import Quart

app = Quart(__name__)

@app.route("/")
async def index():
    return "<h1>Hello, world!</h1>"

app.run(port=8000)
```

**SimpleSite**, same result:

```python
from SimpleSite.easyhost import App

app = App()
app.hostStatic("/", "<h1>Hello, world!</h1>")
app.run(port=8000)
```

Beyond that, SimpleSite also gives you:

- **File or inline HTML**: point `hostStatic` at a file, a folder or just pass raw HTML directly.
- **Automatic error pages**: drop a `404.html` / `500.html` / etc. into your `templates/` folder and SimpleSite serves it automatically on the matching error. No file? You get a built-in fallback instead of a stack trace.
- **Still just Quart**: the underlying app is a real `quart.Quart` instance. Nothing is hidden — reach in and use Quart/Jinja features directly whenever you need to (see [How to still use Quart](#how-to-still-use-quart-if-needed)).

## Install

SimpleSite isn't on PyPI yet, so for now you use it by cloning the repo next to your own project files:

```bash
git clone https://github.com/SpionQuark/SimpleSite.git
cd SimpleSite
pip install -r SimpleSite/requirements.txt
```

Then write your app in a file right next to the cloned `SimpleSite/` folder, e.g. `app.py`:

```python
from SimpleSite.easyhost import App

app = App()
app.hostStatic("/", "<h1>Hello, world!</h1>")
app.run(port=8000)
```

```bash
python app.py
```

Open `http://127.0.0.1:8000` — that's the screenshot above.

## Quick start

```python
from SimpleSite.easyhost import App

app = App()

# Serve a file (looked up in your templates/ folder)
app.hostStatic("/", "index.html")

# Serve a whole folder (looks for index.html inside it)
app.hostStatic("/docs", "docs/")

# Serve raw HTML directly, no file needed
app.hostStatic("/hello", "<h1>Hello, world!</h1>")

# Finally host the page
app.run(host="127.0.0.1", port=8000)
```

## Custom error pages

SimpleSite scans your `templates/` folder at startup for files named after HTTP status codes:

```
templates/
├── 404.html
├── 500.html
└── 403.html
```

If a matching file exists, it's served automatically when that error occurs. If not, SimpleSite falls back to a built-in error page. Your site never shows a raw traceback to visitors thanks to the fallbacks.

Supported codes out of the box: `400, 401, 403, 404, 405, 500, 502, 503`

## API reference

### `App()`

Creates a new SimpleSite application, wrapping a Quart app internally.

### `app.hostStatic(route: str, html: str, secure: bool = False)`

Registers a route.

| ``html`` is...   | Behaviour |
| ---------------- | --------- |
| a file path      | Serves that file (from `templates/`) at ``route`` |
| a directory path | Raises `IsADirectoryError` — use `hostFolder()` instead |
| a raw HTML string| Serves the string directly as the page content |

To distinguish those, SimpleSite first checks if `html` is a file in `templates/`, then whether it's a directory there. If neither, it's treated as raw HTML.

---

``route`` should be named ``/<route>`` as a naming convention, but can also be ``<route>``.

``super duper route to my site``<br> will be parsed  as<br>``/super-duper-route-to-my-site``.

---
Routes with ``secure=True`` require being logged in, and ``html`` must point at a real template file rather than a raw string or directory. Auth has to be configured first — see [Auth / login](#auth--login) below.

### `app.hostFolder(base_route: str, folder: str, mode: str = "noext", secure: bool = False, **kwargs)`

Maps every file in `folder` to a route under `base_route`, file-based-routing style.

- `mode="noext"` (default): strips file extensions for cleaner paths (`file.txt` → `/base_route/file`)
- `mode="ext"`: paths keep the exact file name (`file.txt` → `/base_route/file.txt`)
- `mode="dict"`: pass `paths={...}` in `**kwargs` to map specific file names to specific route names
- `exclude=[...]` in `**kwargs` skips listed file names in any mode

### `app.createLogin(route: str, html: str = None, referal: str = "/", **kwargs)`

Registers a login endpoint at ``route``: `GET` serves the login form, `POST` checks the submitted `user` / `password` form fields and, on success, logs the user in and redirects to `referal`.

- ``html``: optional path to a custom login-page template. If omitted, a minimal built-in form is served.
- ``referal``: where to send the user after a successful login.
- ``**kwargs``: passed into the built-in login form's schema — currently `title`, `register` (a registration link) and `psw_length` (minimum password length shown to the user).
- Requires auth to be configured (see below) — raises if `DEF_USER`/`DEF_PASS`/`SECRET_KEY` aren't set.

```python
app.createLogin("/login", referal="/dashboard")
app.hostStatic("/dashboard", "dashboard.html", secure=True)
```

### `app.createForm(route: str, html: str = None, **kwargs)`

*Experimental.* Auto-generates a form from `**kwargs` (field name → default value, which also infers the input type) and stores submissions in the database. Requires `USE_DB=True` in `.env` — raises `DatabaseNotAllowedError` otherwise.

### ``app.run(host="127.0.0.1", port=5000)``

Starts the server (via [`uvicorn`](https://uvicorn.dev/) under the hood).

### How to still use Quart if needed?

```python
from SimpleSite.easyhost import App

app = App()

# Use the Quart component to create a specific endpoint
@app.app.route("/")
async def index():
    return await app.quart.render_template("index.html")
```

| Name | What it is | What it can be used for |
| ---   | ---------------- | ------------------------------------- |
| app   | The Quart-Object | Used to add more routes or websockets |
| quart | The thing | Call any function that requires the application context, but not the object (e.g. ``render_template()``) |


## Structure

Cloning this repo gives you two levels of `SimpleSite/`, which trips people up — here's what each one is:

```
SimpleSite/                 ← the git repo you cloned
├── SimpleSite/              ← the library itself (what `import SimpleSite` points at)
│   ├── easyhost.py
│   ├── error_registry.py
│   ├── database_handler.py
│   ├── conf/
│   ├── requirements.txt
│   └── .env.example
├── templates/                ← YOUR templates (error pages, login page, etc.)
├── .env                       ← YOUR secrets, copied from SimpleSite/.env.example
├── app.py                     ← YOUR app (not part of this repo — you write this)
└── ReadMe.md
```

In short: leave the inner `SimpleSite/` folder alone, and put your own script, `templates/` and `.env` next to it, not inside it.

Copy `SimpleSite/.env.example` to `.env` at your project root and fill in what you need:

```.env
DEF_USER='Admin-Username'
DEF_PASS='super-secure-admin-pass'
SECRET_KEY='some-long-random-string'
USE_DB=True
```

| Fieldname | What it is used for | Required | What happens without it? |
| --------- | ------------------- | ---------- | --------------------- |
| DEF_USER  | The username you need for any login added using SimpleSite | No | Auth is considered disabled: `createLogin()` and `secure=True` both raise, since there's no login to check against |
| DEF_PASS  | The password you need for any login added using SimpleSite | No | Same as above |
| SECRET_KEY | Signs the login session cookie (via `quart-auth`) | Only if `DEF_USER`/`DEF_PASS` are set | The app refuses to start (`RuntimeError`) — a login without a secret key can't be trusted |
| USE_DB | Whether logins/forms are backed by a real database | No | Falls back to comparing `DEF_USER`/`DEF_PASS` directly — see the warning below |

## Auth / login

Set `DEF_USER` and `DEF_PASS` in `.env` to turn auth on. Once that's done, `SECRET_KEY` becomes required too — SimpleSite raises at startup if it's missing, rather than starting up with an insecure or broken login.

```python
from SimpleSite.easyhost import App

app = App()
app.createLogin("/login", referal="/admin")
app.hostStatic("/", "index.html")
app.hostStatic("/admin", "admin.html", secure=True)
app.run(port=8000)
```

> **Without `USE_DB=True`, your password is checked in plain text** (a constant-time string comparison against `DEF_PASS` — not hashed, not salted, no database). That's fine for a throwaway demo or something only you will ever hit, but it is not something you should expose on the internet or reuse a real password for.
>
> Set `USE_DB=True` for anything that matters: credentials are then stored and checked as **Argon2 hashes** instead.

## Roadmap

- [x] `hostFolder()`: auto-map an entire directory to routes, file-based-routing style
- [ ] Dev mode with live reload
- [ ] Config file support for error template overrides
- [x] Login-Templating (`createLogin(html=...)`)
- [ ] PyPI release (`pip install quart-simplesite`)


# License

[**PolyForm Noncommercial 1.0.0**](https://github.com/SpionQuark/SimpleSite/blob/main/LICENSE.md) — free for personal, educational and other noncommercial use. For commercial use, contact the author.
