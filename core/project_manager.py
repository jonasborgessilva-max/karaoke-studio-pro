import json
import os


class ProjectManager:
    def __init__(self):
        self.data = {
            "video": "",
            "audio": "",
            "subtitle": "",
            "preset": "1080p"
        }

    def set(self, key, value):
        self.data[key] = value

    def save(self, path):
        with open(path, "w") as f:
            json.dump(self.data, f, indent=4)

    def load(self, path):
        if not os.path.exists(path):
            return

        with open(path, "r") as f:
            self.data = json.load(f)

    def get(self, key):
        return self.data.get(key)
