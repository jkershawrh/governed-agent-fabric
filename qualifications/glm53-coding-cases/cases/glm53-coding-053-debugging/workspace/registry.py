"""Feature registry for the rollout console."""


class Registry:
    def __init__(self):
        self._features = {}

    def register(self, name, tags=[]):
        """Register a feature with optional tags."""
        self._features[name] = tags
        return name

    def tags(self, name):
        return list(self._features[name])

    def add_tag(self, name, tag):
        self._features[name].append(tag)
        return self.tags(name)
