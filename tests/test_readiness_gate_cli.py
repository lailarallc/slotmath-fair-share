"""readiness_gate --as-of reaches run() as a date, so the window math works.

run() computes wstart = wend - timedelta(weeks=...). A raw string from argparse
raised TypeError there, after the DB connection had opened. No DB is touched:
run() is replaced with a recorder.
"""

import pathlib
import sys
from datetime import date, timedelta

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "analysis"))

import readiness_gate  # noqa: E402


def _main_args(monkeypatch, argv):
    seen = {}
    monkeypatch.setattr(sys, "argv", ["readiness_gate.py", *argv])
    monkeypatch.setattr(readiness_gate, "run",
                        lambda weeks, as_of, gap_threshold, save_csv: seen.update(weeks=weeks, as_of=as_of))
    readiness_gate.main()
    return seen


def test_as_of_is_parsed_to_a_date(monkeypatch):
    seen = _main_args(monkeypatch, ["--as-of", "2025-12-27", "--no-csv"])
    assert seen["as_of"] == date(2025, 12, 27)
    # the exact expression run() uses must now work
    assert seen["as_of"] - timedelta(weeks=seen["weeks"]) == date(2024, 12, 28)


def test_as_of_defaults_to_none(monkeypatch):
    assert _main_args(monkeypatch, ["--no-csv"])["as_of"] is None


def test_bad_as_of_fails_before_any_connection(monkeypatch):
    monkeypatch.setattr(readiness_gate, "connect", lambda cfg: pytest.fail("connected"))
    with pytest.raises(SystemExit):
        _main_args(monkeypatch, ["--as-of", "12/27/2025"])


def test_user_comes_from_the_env_file(monkeypatch, tmp_path):
    pytest.importorskip("dotenv")
    env = tmp_path / ".env"
    env.write_text("POSTGRES_USER=some_reader\nPOSTGRES_PASSWORD=unused\n")
    monkeypatch.setattr(readiness_gate, "REPO_ENV", str(env))
    assert readiness_gate.load_env()["user"] == "some_reader"


def test_no_user_in_the_env_file_stops(monkeypatch, tmp_path):
    pytest.importorskip("dotenv")
    env = tmp_path / ".env"
    env.write_text("POSTGRES_PASSWORD=unused\n")
    monkeypatch.setattr(readiness_gate, "REPO_ENV", str(env))
    with pytest.raises(SystemExit, match="POSTGRES_USER"):
        readiness_gate.load_env()
