/* Usage:
 *
 *   <register-form>{{ schema | tojson }}</register-form>
 *
 */

customElements.define(
    "register-form",
    class RegisterForm extends HTMLElement {
        #ac = null;
        #rendered = false;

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

            this.minLen = Number(schema.psw_length) || 6;
            const loginUrl = /^\s*javascript:/i.test(schema.login || "")
                ? "#"
                : schema.login || "#";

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
                           minlength="${this.minLen}">
                    <input class="mt-1 ips" name="confirm" id="crp" type="password"
                           autocomplete="new-password" placeholder="Confirm Password">
                    <button class="btn-block mt-1" id="rs" type="submit" disabled>Sign up</button>
                  </div>
                </form>
                <div class="form-footer">Have an account? <a href="${esc(loginUrl)}">Login</a></div>
              </div>`;
        }

        #bind() {
            this.#ac?.abort();
            this.#ac = new AbortController();

            const form = this.querySelector("#reg-form");
            const submit = this.querySelector("#rs");

            const validate = () => {
                const data = Object.fromEntries(new FormData(form));
                submit.disabled = !(
                    data.user?.trim() &&
                    data.password.length >= this.minLen &&
                    data.password === data.confirm
                );
            };

            form.addEventListener("input", validate, { signal: this.#ac.signal });
            validate();
        }
    },
);