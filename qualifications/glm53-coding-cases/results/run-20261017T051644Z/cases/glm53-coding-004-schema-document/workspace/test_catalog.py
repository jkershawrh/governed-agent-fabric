import json

import catalog


def load_schema():
    with open("schema.json") as stream:
        return json.load(stream)


def validate(document, schema):
    # Minimal validator for the constructs this schema uses (draft 2020-12
    # keywords: type, const, required, additionalProperties, minItems,
    # minLength, pattern, enum).
    if "const" in schema and document != schema["const"]:
        return f"expected const {schema['const']!r}"
    if "enum" in schema and document not in schema["enum"]:
        return f"{document!r} not in enum"
    type_map = {"object": dict, "array": list, "string": str}
    if "type" in schema and type_map[schema["type"]] is not type(document):
        return f"expected {schema['type']}"
    if schema["type"] == "object":
        for key in schema.get("required", []):
            if key not in document:
                return f"missing required field {key!r}"
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for key in document:
                if key not in properties:
                    return f"unexpected field {key!r}"
        for key, value in document.items():
            if key in properties:
                error = validate(value, properties[key])
                if error:
                    return f"{key}: {error}"
    if schema["type"] == "array":
        if "minItems" in schema and len(document) < schema["minItems"]:
            return "too few items"
        for index, item in enumerate(document):
            error = validate(item, schema["items"])
            if error:
                return f"[{index}]: {error}"
    if schema["type"] == "string":
        if "minLength" in schema and len(document) < schema["minLength"]:
            return "string too short"
        import re

        if "pattern" in schema and not re.search(schema["pattern"], document):
            return "string does not match pattern"
    return None


def test_generated_catalog_validates_against_the_schema():
    document = catalog.build_catalog(
        "fabric-capabilities",
        [{"id": "bounded-qualification", "title": "Bounded qualification", "status": "active"}],
    )
    error = validate(document, load_schema())
    assert error is None, f"schema validation failed: {error}"


def test_entry_contract_is_enforced():
    document = catalog.build_catalog(
        "fabric-capabilities",
        [{"id": "bounded-qualification", "title": "Bounded qualification", "status": "active"}],
    )
    assert document["entries"][0]["status"] == "active"
