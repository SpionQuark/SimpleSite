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

You want to get a page or two on screen (a landing page, a status page, a small password-gated internal tool)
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

- **File or inline HTML**: point `hostStatic` at a file or just pass raw HTML directly. Whole folders go through `hostFolder()`.
- **Automatic error pages**: drop a `404.html` / `500.html` / etc. into your `templates/` folder and SimpleSite serves it automatically on the matching error. No file? You get a built-in fallback instead of a stack trace.
- **Login and sign-up**: password-protect pages with `createLogin()` and `secure=True`, with optional registration backed by SQLite and Argon2.
- **Still just Quart**: the underlying app is a real `quart.Quart` instance. Nothing is hidden: reach in and use Quart/Jinja features directly whenever you need to (see [How to still use Quart](#how-to-still-use-quart-if-needed)).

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

Open `http://127.0.0.1:8000`. That's the screenshot above.

## Quick start

```python
from SimpleSite.easyhost import App

app = App()

# Serve a file (looked up in your templates/ folder)
app.hostStatic("/", "index.html")

# Serve every file in a folder: docs/intro.html becomes /docs/intro
app.hostFolder("/docs", "docs")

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

Routes passed to `createLogin()`, `createRegister()` and `createForm()` are normalized: a leading `/` is added,
spaces become `-` and everything is lowercased.

### `App(style: str = "default")`

Creates a new SimpleSite application, wrapping a Quart app internally. Templates are read from `templates/` and
static files from `static/`, both next to the script you run. `style` picks the built-in stylesheet.

### `app.hostStatic(route: str, html: str, secure: bool = False, **kwargs)`

Registers a route.

| ``html`` is...    | Behaviour |
| ----------------- | --------- |
| a file path       | Serves that file (from `templates/`) at ``route`` |
| a directory path  | Raises `IsADirectoryError` (use `hostFolder()` instead) |
| a raw HTML string | Serves the string directly as the page content |

To distinguish those, SimpleSite first checks if `html` is a file in `templates/`, then whether it's a directory there.
If neither, it's treated as raw HTML. This check looks in the **current working directory**, so start your app from the
folder your script is in.

``route`` should be written as ``/<route>``. For public pages a missing ``/`` is added and spaces become ``-``
(``super duper route`` → ``/super-duper-route``).

With ``secure=True`` the page requires a login; visitors who aren't logged in get the `401` error page. Pass
``perm=...`` to set the required [permission level](#permissions) (default 10). Write the route
exactly (with its leading ``/``), as it isn't normalized here. Auth has to be configured first, see
[Auth / login](#auth--login).

### `app.hostFolder(base_route: str, folder: str, mode: str = "noext", secure: bool = False, **kwargs)`

Maps the files in `folder` to routes under `base_route`, file-based-routing style.

- `folder` is relative to the current working directory (not to `templates/`).
- Subfolders and files starting with `.` are skipped. `index.html` gets no special treatment.
- Files are sent as they are, without template rendering. The content type is known for `css`, `html`, `htm`, `jpg`,
  `jpeg`, `png`, `svg`, `gif`, `js`, `json`, `md` and `php`; everything else is sent as `text/plain`.
- `mode="noext"` (default): strips file extensions for cleaner paths (`file.txt` → `/base_route/file`). If that path is
  already taken, the extension is kept.
- `mode="ext"`: paths keep the exact file name (`file.txt` → `/base_route/file.txt`)
- `mode="dict"`: pass `paths={"file.txt": "name"}` to map specific files to specific route names; other files are skipped
- `exclude=[...]` skips the listed file names in any mode
- `perm=...` sets the [permission level](#permissions) for `secure=True` (default 10)

### `app.createLogin(route: str, html: str = None, referal: str = "/", mail_reg: bool = False, **kwargs)`

Registers a login endpoint at ``route``: `GET` serves the login form, `POST` checks the submitted `user` / `password`
form fields and, on success, logs the user in and redirects to `referal`. A `/logout` endpoint is added too.

- ``html``: optional login-page template from `templates/`. If omitted, a minimal built-in form is served.
- ``referal``: where to send the user after a successful login.
- ``mail_reg``: require an email address when registering.
- Requires `DEF_USER`/`DEF_PASS`/`SECRET_KEY` to be set (see below), otherwise it raises.

| Keyword argument | Meaning |
| ---------------- | ------- |
| `title`          | Heading of the built-in login form |
| `psw_length`     | Minimum password length (default: 6 on the login form, 10 for registration) |
| `register`       | Route of the register page, linked below the login form |
| `c_reg`          | `True` also creates that register page via `createRegister()` |
| `reg_ref`        | Where to go after registering. Required with `c_reg` |
| `reg_html`       | Custom template for the register page |
| `reg_title`      | Heading of the register page (default: `"Register"`) |

```python
app.createLogin("/login", referal="/dashboard", register="/register", c_reg=True, reg_ref="/login")
app.hostStatic("/dashboard", "dashboard.html", secure=True)
```

New accounts are only usable with `USE_DB=True`.

### `app.createRegister(route: str, html: str = None, referal: str = None, **kwargs)`

Registers a sign-up page at ``route``: `GET` serves the form, `POST` creates the user in the database.
Requires `USE_DB=True`. **Anyone who can reach the page can create an account.** New accounts start at
[permission level](#permissions) 0.

Without `referal`, a successful sign-up redirects to `/login`. Further keyword arguments: `title`, `mail_reg` and
`login` (route of the login page to link to).

```python
app.createRegister("/register", referal="/login", psw_length=10, login="/login")
```

### `app.createForm(route: str, html: str = None, **kwargs)`

*Experimental.* Generates a form from `**kwargs` (field name → default value, which also sets the input type; `None`
makes a required text field). Submissions are currently only printed to the console, **not stored**, and the browser is
then redirected to `/form`. Requires `USE_DB=True`, otherwise it raises `DatabaseNotAllowedError`.

### `app.run(host="127.0.0.1", port=5000)`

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

Cloning this repo gives you two levels of `SimpleSite/`, which trips people up. Here's what each one is:

```
SimpleSite/                   ← the git repo you cloned
├── SimpleSite/               ← the library itself (what `import SimpleSite` points at)
│   ├── easyhost.py           ← the `App` class
│   ├── error_registry.py
│   ├── database_handler.py
│   ├── database_helper.py
│   ├── blueprints.py
│   ├── conf/
│   ├── stools/
│   ├── templating/           ← built-in CSS and JS
│   ├── pyproject.toml
│   ├── requirements.txt
│   └── .env.example
├── templates/                ← YOUR templates (error pages, login page, etc.)
├── .env                       ← YOUR secrets, copied from SimpleSite/.env.example
├── app.py                     ← YOUR app (not part of this repo, you write this)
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
| SECRET_KEY | Signs the login session cookie (via `quart-auth`) | Only if `DEF_USER`/`DEF_PASS` are set | The app refuses to start (`RuntimeError`), because a login without a secret key can't be trusted |
| USE_DB | Whether logins/forms are backed by a real database | No | Falls back to comparing `DEF_USER`/`DEF_PASS` directly, see the warning below |

## Auth / login

Set `DEF_USER` and `DEF_PASS` in `.env` to turn auth on. Once that's done, `SECRET_KEY` becomes required too. SimpleSite raises at startup if it's missing, rather than starting up with an insecure or broken login.

```python
from SimpleSite.easyhost import App

app = App()
app.createLogin("/login", referal="/admin")
app.hostStatic("/", "index.html")
app.hostStatic("/admin", "admin.html", secure=True)
app.run(port=8000)
```

> **Without `USE_DB=True`, your password is checked in plain text** (a constant-time string comparison against `DEF_PASS`; not hashed, not salted, no database). That's fine for a throwaway demo or something only you will ever hit, but it is not something you should expose on the internet or reuse a real password for.
>
> Set `USE_DB=True` for anything that matters: credentials are then stored and checked as **Argon2 hashes** instead.

With `USE_DB=True`, the database is `application.db` in the working directory. The `DEF_USER` account is created on first start; changing `DEF_PASS` later does not update it.

## Permissions

Every account has a permission level from 0 to 10. A secure page requires level 10 unless you pass `perm`.

- The `DEF_USER` account gets level 10.
- Accounts created on the register page get level 0, so they can only open pages with `perm=0`.
- A `perm` above 10 counts as 10. A negative `perm` blocks everyone.
- A logged in user whose level is too low gets the `403` error page.

```python
app.hostStatic("/members", "members.html", secure=True, perm=0)   # any account
app.hostStatic("/admin", "admin.html", secure=True)               # level 10 only
```

You can protect your own Quart routes the same way:

```python
@app.app.route("/stats")
@app.requires_perm(5)
async def stats():
    return "Level 5 and up"
```

Levels are only checked with `USE_DB=True`. Without it there are no stored levels, and being logged in is enough
(except for a negative `perm`). There is no method yet to change the level of an existing account.

A database created by an earlier version keeps its accounts and their old levels (registered accounts had level 10).

## Roadmap

- [x] `hostFolder()`: auto-map an entire directory to routes, file-based-routing style
- [x] User registration (`createRegister()`)
- [x] Permission levels
- [ ] Storing form submissions
- [ ] Dev mode with live reload
- [ ] Config file support for error template overrides
- [x] Login-Templating (`createLogin(html=...)`)
- [ ] PyPI release (`pip install quart-simplesite`)


# License

[**PolyForm Noncommercial 1.0.0**](https://github.com/SpionQuark/SimpleSite/blob/main/LICENSE.md): free for personal, educational and other noncommercial use. For commercial use, contact the author.
