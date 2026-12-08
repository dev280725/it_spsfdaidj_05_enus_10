"""Training secret scanner (offline stand-in for tools such as gitleaks).

Usage: python secret_scan.py <repo-folder>   (exit code 1 if findings). Scans current files, not git history.
"""
import fnmatch
import re
import sys
from pathlib import Path

RULES = [
    # scheme://user:password@host
    ("connection-string-credentials",
     re.compile(r"[A-Za-z][A-Za-z0-9+.\-]*://[^\s:/@\"']+:(?P<secret>[^\s@\"'/]+)@")),
    # password = "literal", DB_PASSWORD: 'literal', "api_key": "literal"
    ("hardcoded-credential",
     re.compile(r"""(?i)\w*(?:password|passwd|pwd|secret|token|api[_-]?key|access[_-]?key)\w*["']?\s*[:=]\s*(?P<q>["'])(?P<secret>[^"'\s]{6,})(?P=q)""")),
    ("private-key-block", re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----")),
    ("aws-access-key-id", re.compile(r"\b(?P<secret>AKIA[0-9A-Z]{16})\b")),
]
SKIP_DIRS = {".git", "__pycache__", "node_modules"}
MAX_BYTES = 1_000_000


def _is_reference(value):
    # ${VAR}, <placeholder>, {name} and %s are references, not literal secrets
    return value[:1] in "${<%" if value else True


def _ignored(rel_path, patterns):
    for pattern in patterns:
        if pattern.endswith("/"):
            if pattern.rstrip("/") in rel_path.parts[:-1]:
                return True
        elif fnmatch.fnmatch(rel_path.name, pattern) or fnmatch.fnmatch(rel_path.as_posix(), pattern):
            return True
    return False


def _gitignore(root):
    path = root / ".gitignore"
    if not path.is_file():
        return []
    lines = [l.strip() for l in path.read_text(encoding="utf-8", errors="replace").splitlines()]
    return [l for l in lines if l and not l.startswith("#")]


def scan(root):
    root = Path(root).resolve()
    patterns = _gitignore(root)
    findings, scanned = [], 0
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        rel = path.relative_to(root)
        if SKIP_DIRS & set(rel.parts) or _ignored(rel, patterns):
            continue
        try:
            raw = path.read_bytes()
        except OSError:
            continue
        if len(raw) > MAX_BYTES or b"\0" in raw[:2048]:
            continue
        scanned += 1
        for number, line in enumerate(raw.decode("utf-8", errors="replace").splitlines(), start=1):
            for rule, regex in RULES:
                for match in regex.finditer(line):
                    secret = match.groupdict().get("secret")
                    if secret is not None and _is_reference(secret):
                        continue
                    shown = line if secret is None else line[:match.start("secret")] + "****" + line[match.end("secret"):]
                    findings.append({"file": rel.as_posix(), "line": number, "rule": rule,
                                     "match": shown.strip()[:140]})
    return {"files_scanned": scanned, "findings": findings}


def main(argv):
    if len(argv) != 2:
        print("usage: python secret_scan.py <repo-folder>")
        return 2
    result = scan(argv[1])
    print(f"Repository secret scan: {argv[1]}")
    for f in result["findings"]:
        print(f"  {f['file']}:{f['line']}  [{f['rule']}]  {f['match']}")
    n = len(result["findings"])
    print(f"\nScanned {result['files_scanned']} files: {n} finding(s)." + ("" if n else " Repository is clean."))
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
