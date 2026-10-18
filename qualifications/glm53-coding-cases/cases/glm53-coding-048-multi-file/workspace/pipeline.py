"""Ingestion pipeline over audit events."""

from collections import Counter

from events import Event


class Pipeline:
    def __init__(self):
        self.events = []

    def process(self, lines):
        for line in lines:
            self.events.append(Event.parse(line))
        return len(self.events)

    def counts_by_type(self):
        return dict(Counter(e.type for e in self.events))
