"""Feature registry for the rollout console."""


class Registry:
    def __init__(self):
        self._features = {}

    def register(self, name, tags=None):
        """Register a feature with optional tags."""
        if tags is None:
            self._features[name] = []
        else:
            self._features[name] = list(tags)
        return name

    def tags(self, name):
        return list(self._features[name])

    def add_tag(self, name, tag):
        self._features[name].append(tag)
        return self.tags(name)
