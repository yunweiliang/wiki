import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import loader


LONG_NEG = " ".join(f"w{i}" for i in range(25))
PARAS = [
    "<P>Paris is the &amp; capital</P>",   # 0: the long answer
    f"<P>{LONG_NEG}</P>",                  # 1: long <P>, kept as negative
    "<P>too short</P>",                    # 2: <= 20 words, dropped
    f"<Li>{LONG_NEG}</Li>",                # 3: not a <P>, dropped
    f"<P>{LONG_NEG}</P>",                  # 4: not top level, dropped
]
TOP_LEVEL = [True, True, True, True, False]


def make_example(has_long=True, short=("Paris",), yes_no=-1):
    html, starts, ends = "<H1>France</H1>", [], []
    for para in PARAS:
        starts.append(len(html.encode()))
        html += para
        ends.append(len(html.encode()))
    return {
        "id": "123",
        "question": {"text": "capital of france"},
        "document": {"title": "France", "url": "http://x", "html": html},
        "long_answer_candidates": {
            "start_byte": starts,
            "end_byte": ends,
            "top_level": TOP_LEVEL,
        },
        "annotations": {
            "long_answer": [{
                "start_byte": starts[0] if has_long else -1,
                "end_byte": ends[0] if has_long else -1,
                "candidate_index": 0 if has_long else -1,
            }],
            "short_answers": [{"text": list(short)}],
            "yes_no_answer": [yes_no],
        },
    }


def test_slim_with_answer():
    out = loader.slim(make_example())
    assert out["question"] == "capital of france"
    assert out["title"] == "France"
    assert out["long_answer"] == "Paris is the & capital"
    assert out["short_answers"] == ["Paris"]
    assert out["has_answer"] is True


def test_slim_strips_html():
    out = loader.slim(make_example())
    assert "<" not in out["long_answer"]
    assert "&amp;" not in out["long_answer"]


def test_slim_negatives():
    out = loader.slim(make_example())
    assert out["negatives"] == [LONG_NEG]


def test_slim_no_answer():
    out = loader.slim(make_example(has_long=False, short=()))
    assert out["long_answer"] == ""
    assert out["short_answers"] == []
    assert out["has_answer"] is False


def test_slim_yes_no_counts_as_answer():
    out = loader.slim(make_example(has_long=False, short=(), yes_no=1))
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
