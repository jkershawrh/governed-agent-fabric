"""Staff directory lookups for the intranet."""


class Directory:
    """Lookup staff by entry id."""

    def __init__(self):
        self._entries = []
        # entry_id -> name index for O(1) lookups. Only the first name
        # added for a given id is kept, so duplicate ids behave exactly
        # like the old linear scan, which stopped at the first match.
        self._index = {}

    def add(self, entry_id, name):
        self._entries.append((entry_id, name))
        try:
            # setdefault keeps the existing name when the id was already
            # added, i.e. the first entry for an id wins.
            self._index.setdefault(entry_id, name)
        except TypeError:
            # Unhashable ids cannot be indexed; find() falls back to
            # scanning _entries for them, exactly as before.
            pass
        return len(self._entries)

    def find(self, entry_id):
        try:
            return self._index.get(entry_id)
        except TypeError:
            # Unhashable lookup key: scan the entries like the original
            # implementation did.
            for stored_id, name in self._entries:
                if stored_id == entry_id:
                    return name
            return None

    def size(self):
        return len(self._entries)
