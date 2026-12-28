from SimpleSite.easyhost import App

app = App()

app.createLogin("/login", html=None, referal="/s", mail_req=False, c_reg=True, register="/register", reg_ref="/login")

app.hostStatic("/", "<h1>Index</h1>")

app.hostStatic("/s", "<h1>Secure Part</h1>", True, perm=10)

# app.hostFolder("/files", "stuff", "noext", True)

# app.createForm("/form", name="Something")

app.run()