import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import loader


def make_example(long_start=1, long_end=4, short=("Paris",), yes_no=-1):
    return {
        "id": "123",
        "question": {"text": "capital of france"},
        "document": {
            "title": "France",
            "url": "http://x",
            "tokens": {
                "token": ["<p>", "Paris", "is", "big", "</p>"],
                "is_html": [True, False, False, False, True],
            },
        },
        "annotations": {
            "long_answer": [{"start_token": long_start, "end_token": long_end}],
            "short_answers": [{"text": list(short)}],
            "yes_no_answer": [yes_no],
        },
    }


def test_slim_with_answer():
    out = loader.slim(make_example())
    assert out["question"] == "capital of france"
    assert out["title"] == "France"
    assert out["long_answer"] == "Paris is big"
    assert out["short_answers"] == ["Paris"]
    assert out["has_answer"] is True


def test_slim_strips_html():
    out = loader.slim(make_example(long_start=0, long_end=5))
    assert "<p>" not in out["long_answer"]


def test_slim_no_answer():
    out = loader.slim(make_example(long_start=-1, long_end=-1, short=()))
    assert out["long_answer"] == ""
    assert out["short_answers"] == []
    assert out["has_answer"] is False


def test_slim_yes_no_counts_as_answer():
    out = loader.slim(make_example(long_start=-1, long_end=-1, short=(), yes_no=1))
    assert out["has_answer"] is True


def test_get_data_uses_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(loader, "SAVE_DIR", tmp_path)
    monkeypatch.setattr(loader, "load_from_disk", lambda p: "cached")
    monkeypatch.setattr(loader, "build", lambda: "built")
    assert loader.get_data() == "cached"
    assert loader.get_data(rebuild=True) == "built"


def test_get_data_builds_when_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(loader, "SAVE_DIR", tmp_path / "missing")
    monkeypatch.setattr(loader, "build", lambda: "built")
    assert loader.get_data() == "built"
