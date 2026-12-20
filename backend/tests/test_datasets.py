import json

from app.datasets.validation import detect_language, split_rows, validate_jsonl_text, validate_rows

H = {"x-sonam-user-id": "test-user"}


def test_detect_sinhala_and_english():
    assert detect_language("මෙය සිංහල වාක්‍යයකි") == "si"
    assert detect_language("This is English") == "en"


def test_validate_rows_counts_duplicates():
    rows = [
        {"instruction": "Say hi", "output": "Hi there"},
        {"instruction": "Say hi", "output": "Hi there"},
        {"instruction": "", "output": "x"},
        {"bad": True},
    ]
    rep = validate_rows(rows)
    assert rep["valid_rows"] == 1
    assert rep["duplicates_removed"] == 1
    assert rep["languages"] == {"en": 1}


def test_validate_jsonl_text_bad_line():
    text = json.dumps({"instruction": "Q?", "output": "A."}) + "\nnot-json\n"
    rep = validate_jsonl_text(text)
    assert rep["valid_rows"] == 1
    assert len(rep["parse_errors"]) == 1


def test_split_rows_sizes():
    rows = [{"instruction": str(i), "output": "x"} for i in range(100)]
    parts = split_rows(rows)
    assert (len(parts["train"]), len(parts["validation"]), len(parts["test"])) == (80, 10, 10)


def test_api_dataset_validate_endpoint():
    from fastapi.testclient import TestClient
    from app.main import app
    client = TestClient(app)
    payload = {"jsonl_text": json.dumps({"instruction": "ප්‍රශ්නය කුමක්ද", "output": "පිළිතුර මෙයයි"})}
    r = client.post("/api/v1/datasets/validate", json=payload, headers=H)
    assert r.status_code == 200
    assert r.json()["languages"] == {"si": 1}
