import os, json, hmac
import sys
import quart
from pathlib import Path
from functools import wraps
from quart_auth import QuartAuth, AuthUser, login_required, login_user, logout_user, current_user
from SimpleSite.error_registry import ErrorRegistry, DatabaseNotAllowedError
import SimpleSite.database_helper as dh
from .stools import *
from .conf.data import *
from dotenv import load_dotenv
from os import getenv
load_dotenv()

def _caller_dir(dir:str="templates") -> str:
    """
    Resolve the given folder relative to the script that's actually being
    run (e.g. test.py).
    """
    main_module = sys.modules.get("__main__")
    main_file = getattr(main_module, "__file__", None)
    base_dir = os.path.dirname(os.path.abspath(main_file)) if main_file else os.getcwd()
    return os.path.join(base_dir, dir)


def _env_flag(name: str, default: bool = False) -> bool:
    value = getenv(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


class App:

    def __init__(self, style="default"):
        self.app = quart.Quart(__name__, template_folder=_caller_dir(), static_folder=_caller_dir("static"))
        self.quart = quart
        self.db_flag = _env_flag("USE_DB")
        self.auth = bool(getenv("DEF_USER")) and bool(getenv("DEF_PASS"))
        self.default_style = str(getenv("DEFAULT_STYLE"))
        self.class_inject = _env_flag("CLASS_INJECT", False)
        self.style = style
        if self.auth:
            secret_key = getenv("SECRET_KEY")
            if not secret_key:
                raise RuntimeError(
                    "SECRET_KEY must be set in .env when DEF_USER/DEF_PASS are configured"
                )
            self.app.secret_key = secret_key
            QuartAuth(self.app)

        self.error_registry = ErrorRegistry(self.app, self.quart)

    def requires_perm(self, level = 10):
        if level > 10:
            level = 10
        def decorator(view):
            @wraps(view)
            @login_required
            async def wrapper(*args, **kwargs):
                if level < 0:
                    self.quart.abort(403)
                if self.db_flag:
                    perms = await dh.get_user_perms(current_user.auth_id)
                    if perms is None or perms < level:
                        self.quart.abort(403)
                return await view(*args, **kwargs)
            return wrapper
        return decorator

    def hostStatic(self, route: str, html: str, secure: bool = False, **kwargs):
        """
        A function to host a static page. Can be secure but requires
        the setup of a login which can be created using ``createLogin()``

        param route: The route of the endpoint (example.com/<route>)
        param html: Either the path to the file, raw html or a directory
        param secure: Whether the endpoint is locked behind a login
        param perm: Which permission level is required to access the endpoint (default 10)
        """
        if secure and not self.auth:
            raise RuntimeError(
                "secure=True requires DEF_USER/DEF_PASS (and SECRET_KEY) to be set in .env"
            )
        perm = kwargs.get("perm", 10)
        path = os.getcwd()
        if not secure:
            if not route.startswith("/"):
                route = "/" + route
            route = route.replace(" ", "-")
            if os.path.isfile(os.path.join(path, "templates", html)):
                async def view(html=html, path=path):
                    return await self.quart.render_template( html)

            elif os.path.isdir(os.path.join(path, "templates", html)):
                raise IsADirectoryError("To host a directory use ``host_folder()``")
            else:
                async def view(html=html):
                    html = self.quart.Markup('<link id="base_style" rel="stylesheet" href="{{ style }}">' + html)
                    return await self.quart.render_template_string(html)
        else:
            @self.requires_perm(perm)
            async def view(html=html, path=path):
                try:
                    return await self.quart.render_template(  html)
                except:
                    return self.quart.Markup(html)
        self.app.add_url_rule(route, route, view)

    def hostFolder(self, base_route: str, folder, mode="noext", secure=False, **kwargs):
        """
        Host all files of a folder at a certain endpoint collection. Using ``mode`` you can host it with three
        different modes:
        1. ``noext``: strips extensions for cleaner paths
        2. ``ext``: paths are exactly as the file name
        3. ``dict``: dict mode, where you can say which file has which path
        """
        if base_route.startswith("/"):
            base_route = base_route[1:]
        if os.path.isdir(folder):
            for f in os.listdir(folder):
                if f.startswith("."):
                    continue
                if kwargs and kwargs.get("exclude") and f in kwargs.get("exclude"):
                    continue
                if os.path.isdir(os.path.join(folder, f)):
                    continue
                match mode:
                    case "noext":
                        f_name = Path(f).stem
                        if path_registered(self.app, f"/{base_route}/{f_name}"):
                            f_name = f
                    case "ext":
                        f_name = f
                    case "dict":
                        if f in kwargs["paths"]:
                            f_name = kwargs["paths"][f]
                        else:
                            continue
                    case _:
                        raise ValueError("Entered unfit mode. Available modes: 'noext', 'ext' and 'dict'")
                ext = f.split(".")[-1]
                if ext in MIME_TYPE_MAP:
                    mt = MIME_TYPE_MAP[ext]
                else:
                    mt = "text/plain"
                path = Path(f"{folder}/{f}")
                if secure:
                    @self.requires_perm(kwargs.get("perm", 10))
                    async def serve(path=path, mt=mt):
                        return self.quart.Response(path.read_bytes(), mimetype=mt)
                else:
                    async def serve(path=path, mt=mt):
                        return self.quart.Response(path.read_bytes(), mimetype=mt)

                self.app.add_url_rule(f"/{base_route}/{f_name}", f"{base_route}_{f_name}", serve)
        else:
            raise NotADirectoryError("The folder turned out to not be a folder.")

    def createRegister(self, route: str, html: str = None, referal: str = None, **kwargs):

        route = sani_route(route)
        referal = sani_route(referal) if referal else "/login"

        def createSchema():
            return {
                "title": kwargs.get("title", "Sign up"),
                "psw_length": kwargs.get("psw_length", 10),
                "mail_reg": kwargs.get("mail_reg", False),
                "login": kwargs.get("login", "login")
            }

        async def getRegister():
            form = await self.quart.request.form
            ruser = form.get("user")
            schema = createSchema()
            if schema.get("mail_reg"):
                if not "@" in ruser:
                    return self.quart.jsonify({"reason": "malformed_mail"}), 400
            rpassword = form.get("password", type=str)
            if len(rpassword) < schema.get("psw_length", 10):
                return self.quart.jsonify({"reason": "short_psw", "ml": schema.get("psw_length", 10)}), 400
            if await dh.user_exists(ruser):
                return self.quart.jsonify({"reason": "username_taken"}), 400
            try:
                await dh.register_user(ruser, rpassword)
            except Exception:
                return self.quart.jsonify({"reason": "unknown"}), 400
            if referal:
                return self.quart.jsonify({"reason": "redirect", "path": f"{referal}"}), 200
            return self.quart.jsonify({"reason": "success"}), 200

            

        async def registerPage():
            schema = createSchema()
            if html:
                return await self.quart.render_template(html, schema=schema)
            return await self.quart.render_template_string(
                '<link id="base_style" rel="stylesheet" href="{{ style }}">'
                '<register-form>{{ schema | tojson }}</register-form>'
                '<script src="{{ register }}"></script>', schema=schema
            )
        self.app.add_url_rule(f"{route}", f"{route}_register_get", registerPage, methods=["GET"])
        self.app.add_url_rule(f"{route}", f"{route}_register_post", getRegister, methods=["POST"])

    
    def createLogin(self, route: str, html: str = None, referal: str = "/", mail_reg: bool = False, **kwargs):
        """
        Registers a login endpoint and, if not already present, a /logout endpoint.

        GET serves the login form. POST checks the submitted credentials (against
        the database if one is configured, otherwise against DEF_USER/DEF_PASS from
        .env) and, on success, logs the user in via quart-auth.

        Requires auth to be configured (DEF_USER/DEF_PASS and therefore SECRET_KEY
        in .env), otherwise a RuntimeError is raised.

        :param route: Path the login page lives at. A leading "/" is added if
            missing and spaces are replaced with "-".
        :param html: Optional login template. If omitted, a built-in
            <login-form> component is rendered instead.
        :param referal: Path to redirect to after a successful login.
        :param **kwargs:
        :param title: Title shown on the login form.
        :param register: Route of a register page (truthy value also enables
            the register link/flow).
        :param psw_length: Minimum password length shown/enforced by the form.
        :param c_reg: If truthy together with `register`, createRegister() is
            called to create the register endpoint as well.
        :param reg_html: Template for the register page (used with `c_reg`).
        :param reg_ref: Redirect target after successful registration (used with
            `c_reg`).
        :param reg_title: Title of the register page

        :raises RuntimeError: if auth is not configured.
        """
        if not self.auth:
            raise RuntimeError(
                "createLogin() requires DEF_USER and DEF_PASS to be set in .env"
            )

        def parse_login_schema():
            return {
                "title": kwargs.get("title", None),
                "register": kwargs.get("register", False),
                "psw_length": kwargs.get("psw_length", None),
                "mail_reg": mail_reg
            }
        if kwargs.get("register") and kwargs.get("c_reg"):
            print(f"Creating register for {route}")
            self.createRegister(kwargs.get("register"), kwargs.get("reg_html", None), kwargs.get("reg_ref"), psw_length=kwargs.get("psw_length", 10), title=kwargs.get("reg_title", "Register"), mail_reg=mail_reg, login=route)

        route = sani_route(route)
        referal = sani_route(referal)

        async def login_page():
            schema = parse_login_schema()
            print(f"Creating login with {schema}")
            if html:
                return await self.quart.render_template(html, schema=schema)
            return await self.quart.render_template_string(
                '<link id="base_style" rel="stylesheet" href="{{ style }}">'
                '<login-form>{{ schema | tojson }}</login-form>'
                '<script src="{{ login }}" defer></script>', schema=schema
            )

        async def logout():
            html = "<h1>Logged out</h1><p>You should be redirected to <a href='/'>here<a>.</p><script>window.location.href='/';</script>"
            logout_user()
            return self.quart.Response(html, 200, headers={"Location": "/"})


        async def login():
            form = await self.quart.request.form
            luser = form.get("user")
            lpassword = form.get("password")

            # Login form → submit → rerouted/logged in
            # Login form → submit → send response email → new database entry → ...

            if not luser or not lpassword:
                return self.quart.abort(400)

            if self.db_flag:
                valid = await dh.check_login(luser, lpassword)
            else:
                # Fix for issue https://github.com/SpionQuark/SimpleSite/issues/1
                # Old approach (if new one does not work or has some other issues)
                # valid = luser == getenv("DEF_USER") and lpassword == getenv("DEF_PASS")
                valid = hmac.compare_digest(luser, getenv("DEF_USER")) and hmac.compare_digest(lpassword, getenv("DEF_PASS"))

            if not valid:
                return self.quart.abort(401)

            login_user(AuthUser(luser))
            return self.quart.redirect(f"{referal if referal.startswith('/') else '/'+referal}")

        self.app.add_url_rule(route, f"{route}_login_get", login_page, methods=["GET"])
        self.app.add_url_rule(route, f"{route}_login_post", login, methods=["POST"])
        if not path_registered(self.app, "/logout"):
            self.app.add_url_rule("/logout", f"{route}_logout", logout)

    def _init_necessary_paths(self):
        @self.app.route("/favicon.ico")
        async def favicon():
            return self.quart.abort(404)

    def createForm(self, route:str, html: str = None, **kwargs):
        if not self.db_flag:
            raise DatabaseNotAllowedError("Set USE_DB=True in your .env file to use forms!")

        route = sani_route(route)

        def parseArgsToSchema(**kwargs):
            fields = []
            for name, default in kwargs.items():
                py_type = type(default) if default is not None else str
                fields.append({
                    "name": name,
                    "type": TYPE_MAP.get(py_type, "text"),
                    "default": default,
                    "required": default is None
                })
            return {
                "endpoint": f"{route}/submit",
                "fields": fields
            }

        async def make_schema_view():
            schema = parseArgsToSchema(**kwargs)
            if not html:
                return await self.quart.render_template_string('''
                <link id="base_style" rel="stylesheet" href="{{ style }}">
                <auto-form>{{ schema | tojson }}</auto-form>
                <script src={{ auto_form }}></script>
                ''', schema=schema)
            if os.path.isfile(html):
                return await self.quart.render_template(html, schema=schema)
            else:
                return await self.quart.render_template_string(html, schema=schema)

        async def receive_answer():
            data = await self.quart.request.form
            print(data["data"])
            inputs = json.loads(data["data"])

            _data = dict()

            for input in inputs["fields"]:
                _data[input["name"]] = data[input["name"]]
            print(_data)
            return self.quart.redirect("/form")

        self.app.add_url_rule(
            route, f"{route}", make_schema_view
        )
        self.app.add_url_rule(
            rule=f"{route}/submit", endpoint=f"{route}_form_submit", methods=["POST"], view_func=receive_answer
        )

    async def inject_snippet(self, response):
        if response.mimetype == "text/html":
            data = await response.get_data()
            if b"</head>" in data:
                if not b"base_style" in data:
                    snippet = await self.quart.render_template_string(
                    '<link id="base_style" rel="stylesheet" href="{{ style }}">'
                    )
                    data = data.replace(b"</head>", snippet.encode() + b"</head>", 1)
                    response.set_data(data)
        return response

    def run(self, host='127.0.0.1', port=5000, debug=True):
        """
        Runs the Quart app.
        param host: The host to run the app on. Default is '127.0.0.1'.
        param port: The port to run the app on. Default is 5000.
        param debug: Whether to run the app in debug mode. Default is True.
        """

        self._init_necessary_paths()
        
        self.app.after_request(self.inject_snippet)

        @self.app.before_serving
        async def initRequirements():
            if self.db_flag:
                await dh.start()
                if self.auth and not await dh.user_exists(getenv("DEF_USER")):
                    await dh.register_user(getenv("DEF_USER"), getenv("DEF_PASS"), 10)

        @self.app.after_serving
        async def shutdown():
            if self.db_flag:
                await dh.db.close()

        from SimpleSite.blueprints import bp_scripts

        self.app.register_blueprint(bp_scripts)

        @self.app.context_processor
        def inject_simplesite_assets() -> dict[str, str]:
            from quart import url_for
            return {
                "login": url_for(endpoint="any_inject.static", filename="js/login.js"),
                "auto_form": url_for(endpoint="any_inject.static", filename="js/auto-form.js"),
                "style": url_for(endpoint="any_inject.static", filename=f"css/{self.style}.css"),
                "register": url_for(endpoint="any_inject.static", filename="js/register.js")
            }

        from uvicorn import run
        run(self.app, host=host, port=port, reload=debug)
