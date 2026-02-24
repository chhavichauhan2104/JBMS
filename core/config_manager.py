import json
import os

CONFIG_FILE = os.path.join("core", "config.json")


def save_config(base_url, username, password):
    data = {
        "base_url": base_url,
        "username": username,
        "password": password
    }

    with open(CONFIG_FILE, "w") as f:
        json.dump(data, f, indent=4)


def load_config():
    if not os.path.exists(CONFIG_FILE):
        return None

    with open(CONFIG_FILE, "r") as f:
        return json.load(f)
