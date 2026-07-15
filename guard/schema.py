"""Small JSON Schema subset used to guard model responses.

Only the keywords that model output contracts tend to use are implemented:
type, enum, required, properties, additionalProperties, items, minimum,
maximum, minLength, maxLength, minItems and maxItems. Unknown keywords are
ignored so a newer contract still loads.
"""

from typing import Any

_OBJECT = dict
_ARRAY = list


def _is_integer(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def type_matches(value: Any, name: str) -> bool:
    """Return True when value satisfies the named JSON type."""
    if name == "integer":
        return _is_integer(value)
    if name == "number":
        return _is_number(value)
    if name == "object":
        return isinstance(value, _OBJECT)
    if name == "array":
        return isinstance(value, _ARRAY)
    if name == "string":
        return isinstance(value, str)
    if name == "boolean":
        return isinstance(value, bool)
    if name == "null":
        return value is None
    return True


def validate(value: Any, schema: dict, path: str = "$") -> list:
    """Collect human readable errors for value against schema."""
    errors = []
    if not isinstance(schema, dict):
        return errors

    expected = schema.get("type")
    if expected is not None:
        names = expected if isinstance(expected, list) else [expected]
        if not any(type_matches(value, name) for name in names):
            errors.append("%s: expected %s" % (path, " or ".join(names)))
            return errors

    options = schema.get("enum")
    if isinstance(options, list) and value not in options:
        errors.append("%s: %r is not one of %r" % (path, value, options))

    if isinstance(value, str):
        errors.extend(_check_string(value, schema, path))
    if _is_number(value):
        errors.extend(_check_number(value, schema, path))
    if isinstance(value, dict):
        errors.extend(_check_object(value, schema, path))
    if isinstance(value, list):
        errors.extend(_check_array(value, schema, path))
    return errors


def _check_string(value: str, schema: dict, path: str) -> list:
    errors = []
    minimum = schema.get("minLength")
    if isinstance(minimum, int) and len(value) < minimum:
        errors.append("%s: shorter than %d characters" % (path, minimum))
    maximum = schema.get("maxLength")
    if isinstance(maximum, int) and len(value) > maximum:
        errors.append("%s: longer than %d characters" % (path, maximum))
    return errors


def _check_number(value: float, schema: dict, path: str) -> list:
    errors = []
    minimum = schema.get("minimum")
    if isinstance(minimum, (int, float)) and value < minimum:
        errors.append("%s: below minimum %s" % (path, minimum))
    maximum = schema.get("maximum")
    if isinstance(maximum, (int, float)) and value > maximum:
        errors.append("%s: above maximum %s" % (path, maximum))
    return errors


def _check_object(value: dict, schema: dict, path: str) -> list:
    errors = []
    for key in schema.get("required", []):
        if key not in value:
            errors.append("%s: missing required key %r" % (path, key))
    properties = schema.get("properties", {})
    for key, subschema in properties.items():
        if key in value:
            errors.extend(validate(value[key], subschema, "%s.%s" % (path, key)))
    extra = schema.get("additionalProperties", True)
    if extra is False:
        for key in value:
            if key not in properties:
                errors.append("%s: unexpected key %r" % (path, key))
    elif isinstance(extra, dict):
        for key in value:
            if key not in properties:
                errors.extend(validate(value[key], extra, "%s.%s" % (path, key)))
    return errors


def _check_array(value: list, schema: dict, path: str) -> list:
    errors = []
    items = schema.get("items")
    if isinstance(items, dict):
        for index, item in enumerate(value):
            errors.extend(validate(item, items, "%s[%d]" % (path, index)))
    minimum = schema.get("minItems")
    if isinstance(minimum, int) and len(value) < minimum:
        errors.append("%s: fewer than %d items" % (path, minimum))
    maximum = schema.get("maxItems")
    if isinstance(maximum, int) and len(value) > maximum:
        errors.append("%s: more than %d items" % (path, maximum))
    return errors


def summarize(errors: list, limit: int = 3) -> str:
    """Join the first errors into a single line for storage."""
    if not errors:
        return "ok"
    head = "; ".join(errors[:limit])
    if len(errors) > limit:
        head += "; (+%d more)" % (len(errors) - limit)
    return head
