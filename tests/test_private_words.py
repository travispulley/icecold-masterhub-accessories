"""Nothing private may be in this repo: it is public from its first commit.

The list of private words is never kept here. It is read from the file named by $PRIVATE_WORDS, else from
../masterhub/tools/private-words.txt beside this clone. Each line that is not blank and does not start with '#'
is a regular expression, matched without regard to case.
"""
import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def hits(files: list[Path], patterns: list[str]) -> list[str]:
    """One entry per place a pattern matches: a file's name, or one line of its contents (bytes with a NUL in the
    first 8000 read as latin-1). Each names the file, the line number and the pattern, never the line itself."""
    compiled = [re.compile(p, re.IGNORECASE) for p in patterns]
    found = []
    for file in files:
        for rx in compiled:
            if rx.search(file.as_posix()):
                found.append(f"{file}: its name matches /{rx.pattern}/")
        data = file.read_bytes()
        text = data.decode("latin-1" if b"\0" in data[:8000] else "utf-8", errors="replace")
        for number, line in enumerate(text.split("\n"), start=1):
            for rx in compiled:
                if rx.search(line):
                    found.append(f"{file}:{number}: matches /{rx.pattern}/")
    return found


def list_path() -> Path:
    return Path(os.environ.get("PRIVATE_WORDS") or ROOT.parent / "masterhub" / "tools" / "private-words.txt")


def test_no_file_holds_a_private_word(monkeypatch):
    path = list_path()
    if not path.is_file():
        message = "no private-words list here: set PRIVATE_WORDS, or put the list at ../masterhub/tools/private-words.txt"
        if os.environ.get("PRIVATE_WORDS_REQUIRED"):
            pytest.fail(message)
        pytest.skip(message)
    patterns = [line.strip() for line in path.read_text().split("\n")]
    patterns = [p for p in patterns if p and not p.startswith("#")]
    listed = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    monkeypatch.chdir(ROOT)  # so a file is named, and its name matched, by its path in the repo and not by where the clone is
    files = [Path(name) for name in listed.decode().split("\0") if name and Path(name).is_file()]
    found = hits(files, patterns)
    assert not found, "private words in the repo:\n" + "\n".join(sorted(set(found)))


def test_the_check_catches_a_planted_word(tmp_path):
    planted = tmp_path / "a.txt"
    planted.write_text("the Xyzzy host\n")
    assert hits([planted], [r"\bxyzzy\b"]) == [f"{planted}:1: matches /\\bxyzzy\\b/"]
