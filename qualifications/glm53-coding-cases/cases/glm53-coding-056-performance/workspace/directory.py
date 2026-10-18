"""Staff directory lookups for the intranet."""


class Directory:
    """Lookup staff by entry id."""

    def __init__(self):
        self._entries = []

    def add(self, entry_id, name):
        self._entries.append((entry_id, name))
        return len(self._entries)

    def find(self, entry_id):
        for stored_id, name in self._entries:
            if stored_id == entry_id:
                return name
        return None

    def size(self):
        return len(self._entries)
