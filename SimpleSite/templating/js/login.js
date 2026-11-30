/* Usage:
*
*   <login-form>{{ schema | tojson }}</login-form>
*
*/

customElements.define(
    "login-form",
    class LoginForm extends HTMLElement {
      connectedCallback() {
        if (this._rendered) return;
        this._rendered = true;
  
        let schema = {};
        try {
          schema = JSON.parse(this.textContent.trim() || "{}");
        } catch (e) {
          console.error("Building login-form failed", e);
        }
  
        const esc = (s) =>
          String(s).replace(/[&<>"']/g, (c) => ({
            "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
          }[c]));
        console.log(schema)
        this.innerHTML = `
          <div class="form-card mt-2">
            ${schema.title ? `<h2>${esc(schema.title)}</h2>` : ""}
            <form method="post">
              <div class="form-group">
                <input class="mt-1" name="user" placeholder="${esc(schema.user_place || "Username")}">
                <input class="mt-1" name="password" type="password" placeholder="Password"
                       minlength="${Number(schema.psw_length) || 6}">
                <button class="btn-block mt-1" type="submit">Log in</button>
              </div>
            </form>
            ${schema.register != null
              ? `<div class="form-footer">No account? <a href="${esc(schema.register)}">Register</a></div>`
              : ""}
          </div>`;
      }
    }
  );