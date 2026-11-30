"""Prepare the next stable DevsLLM version locally.

Example:
    python scripts/prepare_release.py 1.0.1 --notes "Improve provider handling"

This edits version files and the changelog only. It does not run tests, contact
GitHub/PyPI, commit, create a tag, or push anything.
"""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
PROJECT_FILE = ROOT / "pyproject.toml"
VERSION_FILE = ROOT / "devsllm" / "version.py"
CHANGELOG_FILE = ROOT / "CHANGELOG.md"
VERSION_RE = re.compile(r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\Z")
PROJECT_VERSION_RE = re.compile(r'(?m)^(version\s*=\s*")([^"]+)("\s*)$')
RUNTIME_VERSION_RE = re.compile(r'(?m)^(__version__\s*=\s*")([^"]+)("\s*)$')


def one_match(pattern: re.Pattern[str], text: str, filename: Path) -> re.Match[str]:
    matches = list(pattern.finditer(text))
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one version declaration in {filename.name}")
    return matches[0]


def replace_version(text: str, match: re.Match[str], version: str) -> str:
    return text[:match.start(2)] + version + text[match.end(2):]


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare a stable DevsLLM release locally")
    parser.add_argument("version", help="New stable version, e.g. 1.0.1")
    parser.add_argument("--notes", required=True, help="Short changelog entry")
    args = parser.parse_args()
    version = args.version
    if not VERSION_RE.fullmatch(version):
        parser.error("version must be a stable X.Y.Z version, e.g. 1.0.1")
    notes = " ".join(args.notes.split())
    if not notes:
        parser.error("--notes must not be empty")

    project_text = PROJECT_FILE.read_text(encoding="utf-8")
    runtime_text = VERSION_FILE.read_text(encoding="utf-8")
    changelog_text = CHANGELOG_FILE.read_text(encoding="utf-8")
    project_match = one_match(PROJECT_VERSION_RE, project_text, PROJECT_FILE)
    runtime_match = one_match(RUNTIME_VERSION_RE, runtime_text, VERSION_FILE)
    current = project_match.group(2)
    if current != runtime_match.group(2):
        raise ValueError("Existing version declarations do not match; resolve them first")
    if not VERSION_RE.fullmatch(current):
        raise ValueError("The current version is not stable X.Y.Z; update it manually")
    if tuple(map(int, version.split("."))) <= tuple(map(int, current.split("."))):
        raise ValueError(f"New version must be greater than {current}")
    if re.search(rf"(?m)^## \[{re.escape(version)}\]", changelog_text):
        raise ValueError(f"CHANGELOG.md already contains version {version}")

    release_header = re.search(r"(?m)^## \[\d+\.\d+\.\d+\]", changelog_text)
    entry = f"## [{version}] — {date.today().isoformat()}\n\n- {notes}\n\n"
    if release_header:
        new_changelog = changelog_text[:release_header.start()] + entry + changelog_text[release_header.start():]
    else:
        new_changelog = changelog_text.rstrip() + "\n\n" + entry

    PROJECT_FILE.write_text(replace_version(project_text, project_match, version), encoding="utf-8")
    VERSION_FILE.write_text(replace_version(runtime_text, runtime_match, version), encoding="utf-8")
    CHANGELOG_FILE.write_text(new_changelog, encoding="utf-8")
    print(f"Prepared DevsLLM {version}. Review the changes, then commit and push tag v{version}.")
    print("This script did not commit, create a tag, push, or publish.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as error:
        print(f"Could not prepare release: {error}", file=sys.stderr)
        raise SystemExit(1)
