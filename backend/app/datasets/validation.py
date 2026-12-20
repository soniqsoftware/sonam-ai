"""Validate/clean instruction datasets. Pure stdlib — no model downloads."""
import hashlib
import json
import random
import re
from collections import Counter

SINHALA_RE = re.compile(r"[\u0D80-\u0DFF]")
MIN_CHARS = 2
MAX_CHARS = 100_000


def detect_language(text: str) -> str:
    """Cheap script-based guess: Sinhala block vs Latin vs other."""
    if SINHALA_RE.search(text or ""):
        return "si"
    if re.search(r"[A-Za-z]", text or ""):
        return "en"
    return "other"


def _fingerprint(instruction: str, output: str) -> str:
    return hashlib.sha256(f"{instruction.strip()}\n{output.strip()}".encode()).hexdigest()


def validate_rows(rows: list[dict]) -> dict:
    """Rows must have non-empty instruction+output strings. Reports dupes/lang/errors."""
    seen: set[str] = set()
    errors: list[str] = []
    languages: Counter = Counter()
    valid = 0
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            errors.append(f"row {i}: not an object")
            continue
        inst, out = row.get("instruction"), row.get("output")
        if not isinstance(inst, str) or not isinstance(out, str):
            errors.append(f"row {i}: instruction/output must be strings")
            continue
        if not (MIN_CHARS <= len(inst.strip()) <= MAX_CHARS and MIN_CHARS <= len(out.strip()) <= MAX_CHARS):
            errors.append(f"row {i}: empty or oversized text")
            continue
        fp = _fingerprint(inst, out)
        if fp in seen:
            errors.append(f"row {i}: duplicate")
            continue
        seen.add(fp)
        valid += 1
        languages[detect_language(inst + " " + out)] += 1
    return {
        "total_rows": len(rows),
        "valid_rows": valid,
        "invalid_rows": len(rows) - valid,
        "duplicates_removed": sum(1 for e in errors if e.endswith("duplicate")),
        "languages": dict(languages),
        "errors": errors[:50],
    }


def validate_jsonl_text(text: str) -> dict:
    rows, parse_errors = [], []
    for i, line in enumerate(text.splitlines()):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            parse_errors.append(f"line {i}: invalid JSON")
    report = validate_rows(rows)
    report["parse_errors"] = parse_errors[:50]
    report["invalid_rows"] += len(parse_errors)
    return report


def split_rows(rows: list[dict], seed: int = 42,
               ratios: tuple[float, float, float] = (0.8, 0.1, 0.1)) -> dict:
    if abs(sum(ratios) - 1.0) > 1e-9:
        raise ValueError("ratios must sum to 1.0")
    shuffled = list(rows)
    random.Random(seed).shuffle(shuffled)
    n = len(shuffled)
    n_train = int(n * ratios[0]); n_val = int(n * ratios[1])
    return {
        "train": shuffled[:n_train],
        "validation": shuffled[n_train:n_train + n_val],
        "test": shuffled[n_train + n_val:],
    }
