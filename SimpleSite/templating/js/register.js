/* Usage:
 *
 *   <register-form>{{ schema | tojson }}</register-form>
 *
 */

const safeUrl = (u) => {
    try {
        const url = new URL(u, location.origin);
        return ["http:", "https:"].includes(url.protocol) ? u : "#";
    } catch {
        return "#";
    }
};

customElements.define(
    "register-form",
    class RegisterForm extends HTMLElement {
        #ac = null;
        #rendered = false;
        #minLen = 6;

        connectedCallback() {
            if (!this.#rendered) {
                this.#render();
                this.#rendered = true;
            }
            this.#bind();
        }

        disconnectedCallback() {
            this.#ac?.abort();
            this.#ac = null;
        }

        #render() {
            let schema = {};
            try {
                schema = JSON.parse(this.textContent.trim() || "{}");
            } catch (e) {
                console.error("Building register-form failed", e);
            }

            const esc = (s) =>
                String(s ?? "").replace(
                    /[&<>"']/g,
                    (c) =>
                        ({
                            "&": "&amp;",
                            "<": "&lt;",
                            ">": "&gt;",
                            '"': "&quot;",
                            "'": "&#39;",
                        })[c],
                );

            this.#minLen = Number(schema.psw_length) || 6;
            const loginUrl = safeUrl(schema.login || "#");

            this.innerHTML = `
              <div class="form-card mt-2">
                ${schema.title ? `<h2>${esc(schema.title)}</h2>` : ""}
                <form method="post" id="reg-form">
                  <div class="form-group">
                    <input class="mt-1 ips" name="user" id="rn"
                           type="${schema.mail_reg ? "email" : "text"}"
                           autocomplete="${schema.mail_reg ? "email" : "username"}"
                           placeholder="${schema.mail_reg ? "Email address" : "Username"}">
                    <input class="mt-1 ips" name="password" id="rp" type="password"
                           autocomplete="new-password" placeholder="Password"
                           minlength="${this.#minLen}">
                    <input class="mt-1 ips" name="confirm" id="crp" type="password"
                           autocomplete="new-password" placeholder="Confirm Password">
                    <p class="form-hint" role="status" aria-live="polite"></p>
                    <button class="btn-block mt-1" id="rs" type="submit" disabled>Sign up</button>
                  </div>
                </form>
                <div class="form-footer">Have an account? <a href="${esc(loginUrl)}">Login</a></div>
              </div>`;
        }

        #bind() {
            this.#ac?.abort();
            this.#ac = new AbortController();
            const { signal } = this.#ac;

            const form = this.querySelector("#reg-form");
            const submit = this.querySelector("#rs");
            const hint = this.querySelector(".form-hint");

            const validate = () => {
                const data = Object.fromEntries(new FormData(form));
                submit.disabled = !(
                    data.user?.trim() &&
                    data.password.length >= this.#minLen &&
                    data.password === data.confirm
                );
            };

            form.addEventListener(
                "submit",
                async (e) => {
                    e.preventDefault();
                    submit.disabled = true;
                    hint.textContent = "";

                    try {
                        const res = await fetch(form.action, {
                            method: form.method,
                            body: new FormData(form),
                        });
                        const resp = await res.json();

                        switch (resp.reason) {
                            case undefined:
                                break; // no error reported
                            case "redirect": {
                                const a = document.createElement("a");
                                a.href = safeUrl(resp.path);
                                a.textContent = "redirected";
                                hint.replaceChildren(
                                    "Registration succeeded. You should be ",
                                    a,
                                    ".",
                                );
                                window.location.href = a.href;
                                break;
                            }
                            case "unknown":
                                hint.textContent = "Your input seems incorrect!";
                                break;
                            case "username_taken":
                                hint.textContent = "That name is already taken!";
                                break;
                            case "short_psw":
                                hint.textContent = `Your password is too short. It must be at least ${resp.ml} characters long!`;
                                break;
                            case "malformed_mail":
                                hint.textContent =
                                    "Your email address seems to be malformed. Check the address format!";
                                break;
                            default:
                                hint.textContent = "Something went wrong. Try again later!";
                        }
                    } catch (err) {
                        console.error("Registration request failed", err);
                        hint.textContent = "Something went wrong. Try again later!";
                    } finally {
                        validate();
                    }
                },
                { signal },
            );

            form.addEventListener("input", validate, { signal });
            validate();
        }
    },
);