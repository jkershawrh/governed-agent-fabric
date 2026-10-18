"""Layered settings for the report service."""

import json


class ConfigError(Exception):
    """Raised when a setting has the wrong type."""


def load(path):
    with open(path) as stream:
        return json.load(stream)


def get(settings, key, default=None):
    return settings.get(key, default)
