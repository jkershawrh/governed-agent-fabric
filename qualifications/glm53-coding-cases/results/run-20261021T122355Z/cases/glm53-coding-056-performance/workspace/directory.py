"""Staff directory lookups for the intranet."""


class Directory:
    """Lookup staff by entry id."""

    def __init__(self):
        # Maps each entry id to the first name stored under it, giving
        # O(1) lookups. Keeping only the first name preserves the
        # first-match-wins behaviour of the old linear scan when the
        # same id is added more than once.
        self._by_id = {}
        # Holds entries whose ids are not hashable (the old list scan
        # accepted any id). This stays empty for normal string/int
        # ids, so it never slows down the lookup fast path.
        self._unhashable = []
        # Total number of entries added, duplicate ids included, so
        # add() and size() return exactly what they used to.
        self._count = 0

    def add(self, entry_id, name):
        try:
            if entry_id not in self._by_id:
                self._by_id[entry_id] = name
        except TypeError:
            self._unhashable.append((entry_id, name))
        self._count += 1
        return self._count

    def find(self, entry_id):
        try:
            if entry_id in self._by_id:
                return self._by_id[entry_id]
        except TypeError:
            pass
        # Only reached for ids absent from the map (or ids that cannot
        # be hashed at all); the list is empty in normal use.
        for stored_id, stored_name in self._unhashable:
            if stored_id == entry_id:
                return stored_name
        return None

    def size(self):
        return self._count
