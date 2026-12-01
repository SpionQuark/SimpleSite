def path_registered(app, path: str) -> bool:
    return any(rule.rule == path for rule in app.url_map.iter_rules())

def check_by_name(app, name):
    return name in app.view_functions

def list_all_routes(app):
    for rule in app.url_map.iter_rules():
        print(rule.rule, sorted(rule.methods), rule.endpoint)

def is_file(path):
    import os
    return os.path.isfile(path)

def sani_route(route: str):
    if not route.startswith("/"):
        route = "/" + route
    route = route.replace(" ", "-")
    return route.lower()