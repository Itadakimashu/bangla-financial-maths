import json
from collections import Counter

from src.generator import TEMPLATES
from src.generator.build import (
    FRESH_TEST,
    FRESH_TEST_2,
    PATHS,
    TRAIN_V2,
    TRAIN_V3,
    build_all,
    build_fresh,
    build_fresh_2,
    build_train_v2,
    check_leakage,
)
from src.generator.core import FRESH, FRESH_2


def load(path):
    return [json.loads(line) for line in open(path, encoding="utf-8")]


def test_fresh_files_are_current_paired_and_balanced():
    splits = build_all()
    splits["train_v2"] = build_train_v2(splits)
    splits["train_v3"] = build_train_v2(splits, version=3)
    splits[FRESH] = build_fresh(splits)
    assert load(FRESH_TEST) == splits[FRESH]
    assert load(FRESH_TEST_2) == build_fresh_2(splits)
    for path in (FRESH_TEST, FRESH_TEST_2):
        check_balance(load(path))


def check_balance(rows):
    assert len(rows) == 240 and len({r["question_bn"] for r in rows}) == 240
    assert set(Counter(r["family"] for r in rows).values()) == {24}
    pairs = Counter(r["pair_id"] for r in rows)
    assert len(pairs) == 120 and set(pairs.values()) == {2}
    assert Counter(r["digit_script"] for r in rows) == {"bn": 120, "en": 120}


def test_fresh_shares_nothing_with_any_other_file():
    fresh = {FRESH: load(FRESH_TEST), FRESH_2: load(FRESH_TEST_2)}
    for train in (PATHS["train"], TRAIN_V2, TRAIN_V3):
        check_leakage({"train": load(train), "val": load(PATHS["val"]), "test": load(PATHS["test"]), **fresh})


def test_fresh_templates_are_only_in_their_own_set():
    for split, version in ((FRESH, 4), (FRESH_2, 5)):
        new = [t for t in TEMPLATES.values() if t.version == version]
        assert len(new) == 20 and all(t.split == split for t in new)
        assert set(Counter(t.family for t in new).values()) == {2}
    assert all(t.split not in (FRESH, FRESH_2) for t in TEMPLATES.values() if t.version < 4)
