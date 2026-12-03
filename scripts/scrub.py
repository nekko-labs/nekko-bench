"""Scrub private paths from run folders before sharing.

Rewrites every text file under the given root (default: the repo root):
- Replaces absolute home-directory paths with ~ in all their spellings
  (Windows backslash, escaped JSON backslash, forward slash, /c/ POSIX)
  for the users whose data is in this repo (phili, N3-T5, gomi on macOS).
- Drops busiest_other_processes and gpu_processes keys from manifest.json
  files (they hold full command lines of unrelated processes).

Re-runnable and idempotent: running it twice gives the same result.
Skips binary files (detected by a null byte in the first 8 KB).

Usage:
  python scripts/scrub.py                    # scrub the whole repo
  python scripts/scrub.py runs/my-run-folder # scrub one folder
  python scripts/scrub.py --dry-run          # report what would change, touch nothing
  python scripts/scrub.py --verify           # exit 1 if any private path remains
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Home-path patterns to replace with ~
# Order matters: replace the double-backslash (JSON-escaped) form before
# the single-backslash form, so we do not double-replace.
_PATTERNS = [
    # Windows JSON-escaped double backslash
    (re.compile(r"C:\\\\Users\\\\phili", re.IGNORECASE), "~"),
    (re.compile(r"C:\\\\Users\\\\N3-T5", re.IGNORECASE), "~"),
    # Windows single backslash (raw paths in non-JSON text or already-escaped JSON that read back)
    (re.compile(r"C:\\Users\\phili", re.IGNORECASE), "~"),
    (re.compile(r"C:\\Users\\N3-T5", re.IGNORECASE), "~"),
    # Forward slashes (URLs, Python strings, POSIX)
    (re.compile(r"C:/Users/phili", re.IGNORECASE), "~"),
    (re.compile(r"C:/Users/N3-T5", re.IGNORECASE), "~"),
    # POSIX /c/ form (Git Bash)
    (re.compile(r"/c/Users/phili", re.IGNORECASE), "~"),
    (re.compile(r"/c/Users/N3-T5", re.IGNORECASE), "~"),
    # macOS home
    (re.compile(r"/Users/gomi"), "~"),
    # Residual username in path segments (e.g. rs\\N3-T5\\ after a partial earlier match)
    (re.compile(r"(?<=[\\/])phili(?=[\\/])", re.IGNORECASE), "<user>"),
    (re.compile(r"(?<=[\\/])N3-T5(?=[\\/])", re.IGNORECASE), "<user>"),
]

# Keys to drop from every JSON object in manifest.json (recursively)
_DROP_KEYS = {"busiest_other_processes", "gpu_processes"}

# File extensions treated as text (everything else gets a binary check)
_TEXT_EXTENSIONS = {
    ".json", ".jsonl", ".md", ".txt", ".py", ".sh", ".yml", ".yaml",
    ".js", ".ts", ".toml", ".cfg", ".ini", ".log", ".csv",
}

# Verify-only patterns: match if any private path is still present
# These look for path-like occurrences, not bare name mentions.
_VERIFY_PATTERNS = [
    re.compile(r"Users[/\\]+phili", re.IGNORECASE),
    re.compile(r"Users[/\\]+N3-T5", re.IGNORECASE),
    re.compile(r"/Users/gomi"),
    re.compile(r"[/\\]phili[/\\]", re.IGNORECASE),
    re.compile(r"[/\\]N3-T5[/\\]", re.IGNORECASE),
]


def is_binary(path: Path) -> bool:
    try:
        chunk = path.read_bytes()[:8192]
        return b"\x00" in chunk
    except OSError:
        return True


def _drop_keys(obj: object) -> object:
    """Recursively drop _DROP_KEYS from dicts."""
    if isinstance(obj, dict):
        return {k: _drop_keys(v) for k, v in obj.items() if k not in _DROP_KEYS}
    if isinstance(obj, list):
        return [_drop_keys(v) for v in obj]
    return obj


def scrub_text(text: str) -> str:
    for pattern, replacement in _PATTERNS:
        text = pattern.sub(replacement, text)
    return text


def scrub_manifest(path: Path, dry_run: bool) -> bool:
    """Parse, drop private keys, scrub paths, re-serialise. Returns True if changed."""
    try:
        original = path.read_bytes()
        text = original.decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        # Not valid JSON: treat as plain text
        return scrub_file(path, dry_run)
    cleaned = _drop_keys(data)
    new_text = scrub_text(json.dumps(cleaned, indent=2, ensure_ascii=False)) + "\n"
    new_bytes = new_text.encode("utf-8")
    if new_bytes == original:
        return False
    if not dry_run:
        path.write_bytes(new_bytes)
    return True


def scrub_file(path: Path, dry_run: bool) -> bool:
    """Scrub a plain text file in place. Returns True if changed."""
    try:
        original = path.read_bytes()
    except OSError:
        return False
    # Detect line ending to preserve it
    if b"\r\n" in original:
        le = "\r\n"
    else:
        le = "\n"
    try:
        text = original.decode("utf-8", errors="replace")
    except Exception:
        return False
    new_text = scrub_text(text)
    new_bytes = new_text.encode("utf-8")
    if new_bytes == original:
        return False
    if not dry_run:
        # Write preserving original line endings if the content used them
        path.write_bytes(new_bytes)
    return True


def process(root: Path, dry_run: bool, verify: bool) -> tuple[int, int, list[str]]:
    """Walk root and scrub every text file. Returns (checked, changed, violations)."""
    checked = changed = 0
    violations: list[str] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        # Skip .git internals
        if ".git" in path.parts:
            continue
        # Skip this script itself (it contains the patterns as literals)
        if path.resolve() == Path(__file__).resolve():
            continue
        suffix = path.suffix.lower()
        if suffix not in _TEXT_EXTENSIONS:
            if is_binary(path):
                continue
        checked += 1
        if path.name == "manifest.json":
            did_change = scrub_manifest(path, dry_run)
        else:
            did_change = scrub_file(path, dry_run)
        if did_change:
            changed += 1
            if dry_run:
                print(f"  would change: {path.relative_to(root)}")
        if verify:
            try:
                text = path.read_bytes().decode("utf-8", errors="replace")
            except OSError:
                continue
            for pat in _VERIFY_PATTERNS:
                m = pat.search(text)
                if m:
                    violations.append(f"{path.relative_to(root)}: found '{m.group()}'")
                    break
    return checked, changed, violations


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("root", nargs="?", default=str(ROOT), help="directory to scrub (default: repo root)")
    parser.add_argument("--dry-run", action="store_true", help="report what would change, touch nothing")
    parser.add_argument("--verify", action="store_true", help="exit 1 if any private path remains after scrub")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not root.is_dir():
        sys.exit(f"not a directory: {root}")

    if args.dry_run:
        print(f"Dry run over {root}")
    else:
        print(f"Scrubbing {root}")

    checked, changed, violations = process(root, args.dry_run, args.verify)
    action = "would change" if args.dry_run else "changed"
    print(f"Checked {checked} files, {action} {changed}.")

    if violations:
        print(f"\nVerification FAILED: {len(violations)} file(s) still contain private paths:")
        for v in violations:
            print(f"  {v}")
        sys.exit(1)
    elif args.verify:
        print("Verification passed: no private paths found.")


if __name__ == "__main__":
    main()
