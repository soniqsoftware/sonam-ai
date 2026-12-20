"""Fail CI if token-shaped strings appear in the repo (excluding .git)."""
import re, sys
from pathlib import Path

PATTERNS = {
    "github_pat": re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    "service_role_like": re.compile(r"SUPABASE_SERVICE_ROLE_KEY\s*=\s*(?!server-only|your-)\S+"),
    "hf_token_like": re.compile(r"hf_[A-Za-z0-9]{30,}"),
}
SKIP_DIRS = {".git", "node_modules", ".venv", "__pycache__", "dist"}
root = Path(__file__).resolve().parent.parent
bad = []
for p in root.rglob("*"):
    if any(part in SKIP_DIRS for part in p.parts) or not p.is_file():
        continue
    if p.suffix in {".png", ".jpg", ".safetensors", ".bin", ".lock"}:
        continue
    try:
        text = p.read_text(errors="ignore")
    except OSError:
        continue
    # allowlist: this checker file itself + env example
    if p.name in {"check_no_secrets.py", ".env.example"}:
        text = re.sub(r"gh\[pousr\].*?\)", "", text)
    for name, pat in PATTERNS.items():
        if pat.search(text):
            # .env.example placeholders are fine
            if p.name == ".env.example":
                continue
            bad.append(f"{p.relative_to(root)}: {name}")
if bad:
    print("SECRET-SHAPED STRINGS FOUND:\n" + "\n".join(sorted(set(bad))))
    sys.exit(1)
print("OK: no secret-shaped strings found.")
