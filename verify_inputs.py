"""Check the supplied course inputs against the private package manifest."""
from hashlib import sha256
from pathlib import Path

root = Path(__file__).resolve().parent
lines = (root / "data" / "sha256.txt").read_text(encoding="ascii").splitlines()
errors = []
for line in lines:
    digest, filename = line.split("  ", 1)
    path = root / "data" / "raw" / filename
    if not path.is_file() or sha256(path.read_bytes()).hexdigest() != digest:
        errors.append(filename)
if errors:
    raise SystemExit("Missing or different files: " + ", ".join(errors))
print(f"Verified all {len(lines)} original files against the packaged SHA-256 manifest.")
