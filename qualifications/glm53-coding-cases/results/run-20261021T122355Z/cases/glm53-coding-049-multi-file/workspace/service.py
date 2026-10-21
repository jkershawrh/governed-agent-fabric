"""Report service built on layered settings."""

from config import get


class Service:
    def __init__(self, settings):
        self.settings = settings

    def build(self):
        port = get(self.settings, "port", 8080)
        workers = get(self.settings, "workers", 4)
        return f"service on :{port} with {workers} workers"

    def header(self):
        name = get(self.settings, "name", "reports")
        return f"[{name}]"
