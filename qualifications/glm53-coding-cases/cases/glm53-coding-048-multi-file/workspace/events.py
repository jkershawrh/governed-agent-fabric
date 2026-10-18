"""Audit event records for the ingestion pipeline.

Wire format: ``type|payload|timestamp`` (three pipe-separated fields).
"""


class Event:
    def __init__(self, type, payload, timestamp):
        self.type = type
        self.payload = payload
        self.timestamp = timestamp

    def to_line(self):
        return f"{self.type}|{self.payload}|{self.timestamp}"

    @classmethod
    def parse(cls, line):
        parts = line.rstrip("\n").split("|")
        if len(parts) != 3:
            raise ValueError(f"malformed event line: {line!r}")
        return cls(parts[0], parts[1], parts[2])

    def as_dict(self):
        return {"type": self.type, "payload": self.payload, "timestamp": self.timestamp}

    def __eq__(self, other):
        return isinstance(other, Event) and self.as_dict() == other.as_dict()
