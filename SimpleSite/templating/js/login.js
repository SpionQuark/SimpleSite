/* Usage:
*
*   <login-form>{ schema | tojson }<login-form>
*
*/

customElements.define(
    "login-form",
    class LoginForm extends HTMLElement {
        constructor() {
            super();
        }
        // Moved build to connectedCallback()
        // so we can use schema

        renderSnippet(html){
            html = html.replace(/\{\{.*?\}\}/g, '');
            this.innerHTML = html
        }

        connectedCallback(){
            let html = `
            <div class=form-card>
            {{ title }}
            <form method="post">
            <input name="user" placeholder="{{ user_place }}">
            <input name="password" type="password" placeholder="Password" min-length="{{ min_leng }}">
            <button type="submit">Log in</button>
            </form>
            {{ register }}
            </div>
            `;
            try{
                const schema = JSON.parse(this.textContent.trim());
                if(schema.register){
                    html = html.replace("{{ register }}", `<a href="${schema.register}">Click here to register</a>`);
                }
                if(schema.title){
                    html = html.replace("{{ title }}", `<h2>${schema.title}</h2>`);
                }
                html = html.replace("{{ min_leng }}", schema.psw_length || 6);
            }
            catch (e) {
                console.log('Building login-form failed', e);
            }
            this.renderSnippet(html);
        }
});
