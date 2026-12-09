import pytest
from jsonschema import ValidationError
from backend.schema import validate,validator
from test_labels_metrics import row

def test_all_schemas():
    for name in ("receipt","issue","prediction","label","evaluation","health","snapshot"):
        validator(name)

def test_label_schema():
    validate("label",row())
    with pytest.raises(ValidationError): validate("label",row(unknown_field=True))
    with pytest.raises(ValidationError): validate("label",row(rain_mm=-1))
    with pytest.raises(ValidationError): validate("label",row(issue_time="2026-12-09"))
