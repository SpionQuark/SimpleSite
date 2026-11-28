from SimpleSite.easyhost import App

app = App()

app.createLogin("/login", "login.html", referal="/s")

app.createLogin("/secondary", referal="/s", title="Secondary", register="/register", psw_length=12)

app.hostStatic("/", "<h1>Index</h1>")

app.hostStatic("/s", "<h1>Secure Part</h1>", True)

# app.hostFolder("/files", "stuff", "noext", True)

# app.createForm("/form", name="Something")

app.run()