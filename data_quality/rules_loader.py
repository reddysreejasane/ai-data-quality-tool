import json

def load_rules(path="rules.json"):
    return json.load(open(path))
