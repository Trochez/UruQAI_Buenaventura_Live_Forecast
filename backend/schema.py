"""Validate strict versioned JSON contracts with format checking."""
import json
from pathlib import Path
from functools import lru_cache
from jsonschema import Draft202012Validator, FormatChecker

@lru_cache(maxsize=7)
def validator(name):
    if name not in ("receipt","issue","prediction","label","evaluation","health","snapshot"):
        raise ValueError("unknown schema")
    root=Path(__file__).resolve().parents[1]
    schema=json.loads((root/"schemas"/(name+".schema.json")).read_text())
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema,format_checker=FormatChecker())

def validate(name, data):
    validator(name).validate(data)
    return data
