#!/usr/bin/env python3
"""Pre-publish scan for Python distributions (sdist/wheel).

Blocks a release when the artifact contains secrets, internal host paths, or
customer data. Usage:

    python3 tools/prepublish_scan.py dist/*.tar.gz dist/*.whl
    python3 tools/prepublish_scan.py --staged .        # scan a source tree

Exit code 1 on any BLOCK finding, 0 otherwise. Only the standard library.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import tarfile
import zipfile

HIGH = "BLOCK"
MED = "WARN"

def _own_terms() -> str:
    """Internal hostnames/schema names, from `GAMA_PREPUBLISH_TERMS` (comma list) or `prepublish_terms.txt`.

    Neither is committed. With no terms the rule matches nothing; secret, token, e-mail and private-IP
    rules still run.
    """
    import os
    terms = []
    env = os.environ.get("GAMA_PREPUBLISH_TERMS", "").strip()
    if env:
        terms = [t.strip() for t in env.split(",") if t.strip()]
    else:
        try:
            with open("prepublish_terms.txt", encoding="utf-8") as fh:
                terms = [line.strip() for line in fh
                         if line.strip() and not line.strip().startswith("#")]
        except OSError:
            pass
    if not terms:
        return r"(?!)"
    return r"(?i)\b(" + "|".join(re.escape(t) for t in terms) + r")\b"


_OWN_TERMS = _own_terms()


RULES = [
    (HIGH, "private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    (HIGH, "openai/anthropic key", re.compile(r"\bsk-(ant-)?[A-Za-z0-9_-]{20,}")),
    (HIGH, "github token", re.compile(r"\b(ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,})")),
    (HIGH, "huggingface token", re.compile(r"\bhf_[A-Za-z0-9]{30,}")),
    (HIGH, "aws access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    (HIGH, "google api key", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}")),
    (HIGH, "slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}")),
    (HIGH, "assigned secret literal",
     re.compile(r"(?i)\b(api_key|apikey|secret|password|passwd|token)\b\s*[:=]\s*[\"'][^\"'\s]{12,}[\"']")),
    (HIGH, "internal absolute path", re.compile(r"/(root|home/[a-z0-9._-]+)/")),
    # Your own internal names are loaded at runtime, never committed: a scanner that ships the list of
    # names it considers secret is the leak it is trying to prevent (2026-12-03).
    (HIGH, "internal name", re.compile(_OWN_TERMS)),
    (MED, "customer word", re.compile(r"(?i)\bkupac\b")),
    (MED, "non-example email", re.compile(r"\b[A-Za-z0-9._%+-]+@(?!example\.)[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    (MED, "private ip", re.compile(r"\b(192\.168\.\d+\.\d+|10\.\d{1,3}\.\d{1,3}\.\d{1,3})\b")),
    (MED, "hpc/lab marker", re.compile(r"(?i)(lumi-multitorch|Local-LAIF|/project/project_\d+|firecracker pool)")),
]

SKIP_SUFFIX = (".png", ".jpg", ".jpeg", ".gif", ".ico", ".mp4", ".pdf", ".docx", ".xlsx",
               ".whl", ".gz", ".zip", ".so", ".pyc", ".sqlite", ".db")


def files_from_artifact(path: str):
    if path.endswith((".tar.gz", ".tgz")):
        with tarfile.open(path) as tf:
            for m in tf.getmembers():
                if m.isfile() and not m.name.endswith(SKIP_SUFFIX):
                    yield m.name, tf.extractfile(m).read()
    elif path.endswith(".whl"):
        with zipfile.ZipFile(path) as zf:
            for n in zf.namelist():
                if not n.endswith(SKIP_SUFFIX):
                    yield n, zf.read(n)


def files_from_tree(root: str):
    """Yield (relative name, bytes) for text-like files under *root*."""
    skip_dirs = {".git", "__pycache__", ".pytest_cache", ".ruff_cache", "build", "dist",
                 "node_modules", ".venv", "venv", "runs"}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in skip_dirs]
        for fn in filenames:
            if fn.endswith(SKIP_SUFFIX) or fn == ".env":
                continue
            path = os.path.join(dirpath, fn)
            if os.path.abspath(path) == os.path.abspath(__file__):
                continue  # this file has to contain the patterns it looks for
            try:
                with open(path, "rb") as fh:
                    yield os.path.relpath(path, root), fh.read()
            except OSError:
                continue


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("artifacts", nargs="*")
    ap.add_argument("--staged", nargs="?", const=".", metavar="DIR",
                    help="scan a source tree instead of built artifacts")
    args = ap.parse_args()
    if args.staged is not None:
        sources = [(args.staged, files_from_tree(args.staged))]
    elif args.artifacts:
        sources = [(a, files_from_artifact(a)) for a in args.artifacts]
    else:
        ap.error("give one or more artifacts, or --staged DIR")
    blocks = warns = 0
    for art, files in sources:
        for name, raw in files:
            try:
                text = raw.decode("utf-8", "ignore")
            except Exception:
                continue
            for sev, label, rx in RULES:
                for m in rx.finditer(text):
                    line = text.count("\n", 0, m.start()) + 1
                    snippet = m.group(0)[:80].replace("\n", " ")
                    print(f"{sev:5} {art}:{name}:{line} [{label}] {snippet}")
                    if sev == HIGH:
                        blocks += 1
                    else:
                        warns += 1
                    break
    print(f"\nsummary: {blocks} blocking, {warns} warnings")
    return 1 if blocks else 0


if __name__ == "__main__":
    sys.exit(main())
