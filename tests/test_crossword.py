#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-02 - 클로드 스마트 보카 - 낱말 퍼즐 단위 테스트 (단어 고르기, 교차 배치 규칙, 채점)
# 파일 위치: tests/test_crossword.py

import random
import sys
import unittest
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC_DIR))

from crossword import (  # noqa: E402
    ACROSS, DOWN, VECTORS, build_crossword, grade_crossword, puzzle_candidates, word_cells,
)
from vocab import WordEntry  # noqa: E402

SAMPLE_WORDS = [
    "cat", "tea", "apple", "table", "river", "stone", "light", "green", "house", "water",
    "paper", "sugar", "music", "night", "bread", "chair", "dream", "horse", "bottle", "window",
    "garden", "planet", "orange", "pencil", "rocket", "silver", "forest", "castle", "ladder", "mirror",
]


def make_entry(word, meanings=("뜻",)):
    return WordEntry(word=word, pos="noun", meanings=list(meanings))


def check_puzzle(testcase, puzzle):
    """퍼즐 규칙 검사: 글자 일치, 교차 칸만 두 단어가 겹침, 옆 칸과 끝 칸은 비어 있음."""
    letters = puzzle["letters"]
    covered = {}
    for item in puzzle["words"]:
        cells = word_cells(item["word"], item["row"], item["col"], item["direction"])
        for cell, char in zip(cells, item["word"]):
            testcase.assertEqual(letters[cell], char)
            covered.setdefault(cell, []).append(item["direction"])
    testcase.assertEqual(set(covered), set(letters))
    for directions in covered.values():
        testcase.assertLessEqual(len(directions), 2)
        if len(directions) == 2:
            testcase.assertEqual(set(directions), {ACROSS, DOWN})
    for item in puzzle["words"]:
        cells = word_cells(item["word"], item["row"], item["col"], item["direction"])
        dr, dc = VECTORS[item["direction"]]
        for cell in cells:
            if len(covered[cell]) == 1:
                for sign in (-1, 1):
                    testcase.assertNotIn((cell[0] + dc * sign, cell[1] + dr * sign), letters)
        before = (item["row"] - dr, item["col"] - dc)
        after = (item["row"] + dr * item["length"], item["col"] + dc * item["length"])
        testcase.assertNotIn(before, letters)
        testcase.assertNotIn(after, letters)


class CrosswordTests(unittest.TestCase):
    def test_candidates_keep_only_plain_words_with_meanings(self):
        pool = {
            "cat": make_entry("cat"),
            "new york": make_entry("new york"),
            "ab": make_entry("ab"),
            "abcdefghijk": make_entry("abcdefghijk"),
            "dog": make_entry("dog", meanings=()),
        }
        words = [entry.word for entry in puzzle_candidates(pool)]
        self.assertEqual(words, ["cat"])

    def test_built_puzzles_follow_crossing_rules(self):
        candidates = [make_entry(word) for word in SAMPLE_WORDS]
        for count in (5, 8):
            for seed in range(10):
                puzzle = build_crossword(candidates, count, random.Random(seed))
                self.assertEqual(len(puzzle["words"]), count)
                self.assertEqual(len({item["word"] for item in puzzle["words"]}), count)
                check_puzzle(self, puzzle)

    def test_numbers_follow_reading_order_of_word_starts(self):
        candidates = [make_entry(word) for word in SAMPLE_WORDS]
        puzzle = build_crossword(candidates, 6, random.Random(4))
        starts = sorted(puzzle["numbers"], key=lambda cell: puzzle["numbers"][cell])
        self.assertEqual(starts, sorted(starts))
        for item in puzzle["words"]:
            self.assertEqual(puzzle["numbers"][(item["row"], item["col"])], item["number"])

    def test_too_few_candidates_is_rejected(self):
        with self.assertRaises(ValueError):
            build_crossword([make_entry("cat")], 5, random.Random(1))

    def test_grading_counts_cells_and_solved_words(self):
        # cat (가로, 1번)과 tea (세로, 2번)가 (0,2)의 t를 공유하는 퍼즐
        puzzle = {
            "rows": 3, "cols": 3,
            "letters": {(0, 0): "c", (0, 1): "a", (0, 2): "t", (1, 2): "e", (2, 2): "a"},
            "numbers": {(0, 0): 1, (0, 2): 2},
            "words": [
                {"number": 1, "direction": ACROSS, "row": 0, "col": 0, "length": 3, "word": "cat", "clue": "고양이"},
                {"number": 2, "direction": DOWN, "row": 0, "col": 2, "length": 3, "word": "tea", "clue": "차"},
            ],
        }
        result = grade_crossword(puzzle, {(0, 0): "c", (0, 1): "a", (0, 2): "t", (2, 2): "a"})
        self.assertEqual((result["score"], result["total"], result["solved"]), (4, 5, 1))
        by_cell = {(cell["r"], cell["c"]): cell["is_correct"] for cell in result["cells"]}
        self.assertTrue(by_cell[(0, 0)])
        self.assertFalse(by_cell[(1, 2)])
        words = {item["word"]: item["is_correct"] for item in result["words"]}
        self.assertEqual(words, {"cat": True, "tea": False})

    def test_blank_cells_are_wrong_and_show_the_answer(self):
        puzzle = {
            "rows": 1, "cols": 3,
            "letters": {(0, 0): "d", (0, 1): "o", (0, 2): "g"},
            "numbers": {(0, 0): 1},
            "words": [{"number": 1, "direction": ACROSS, "row": 0, "col": 0, "length": 3, "word": "dog", "clue": "개"}],
        }
        result = grade_crossword(puzzle, {})
        self.assertEqual(result["score"], 0)
        self.assertEqual({cell["letter"] for cell in result["cells"]}, {"d", "o", "g"})
        self.assertEqual(result["solved"], 0)


if __name__ == "__main__":
    unittest.main()
