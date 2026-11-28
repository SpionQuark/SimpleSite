def path_registered(app, path: str) -> bool:
    return any(rule.rule == path for rule in app.url_map.iter_rules())

def check_by_name(app, name):
    return name in app.view_functions

def list_all_routes(app):
    for rule in app.quart.url_map.iter_rules():
        print(rule.rule, sorted(rule.methods), rule.endpoint)