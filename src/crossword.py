#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-02 - 클로드 스마트 보카 - 낱말 퍼즐: 가로·세로 단어가 글자를 공유하도록 배치하고 채점
# 파일 위치: src/crossword.py

import re

ACROSS = "가로"
DOWN = "세로"
OPPOSITE = {ACROSS: DOWN, DOWN: ACROSS}
# 방향별 한 칸 이동 (행, 열)
VECTORS = {ACROSS: (0, 1), DOWN: (1, 0)}

PUZZLE_WORD = re.compile(r"[a-z]{3,10}")
MAX_GRID = 20
MAX_ATTEMPTS = 100
CANDIDATES_PER_STEP = 80


def puzzle_candidates(pool):
    """퍼즐에 쓸 수 있는 단어: 소문자 알파벳 3~10자이고 뜻이 있는 단어."""
    return [entry for entry in pool.values() if entry.meanings and PUZZLE_WORD.fullmatch(entry.word)]


def meaning_text(entry):
    return ", ".join(entry.meanings)


def word_cells(word, row, col, direction):
    """단어가 놓이는 칸 목록 (행, 열)."""
    dr, dc = VECTORS[direction]
    return [(row + dr * index, col + dc * index) for index in range(len(word))]


class _Board:
    """배치 중인 퍼즐. letters는 칸별 글자, dirs는 칸을 지나는 방향 집합이다."""

    def __init__(self):
        self.letters = {}
        self.dirs = {}
        self.placements = []
        self.bounds = None  # (최소 행, 최대 행, 최소 열, 최대 열)

    def _bounds_with(self, word, row, col, direction):
        cells = word_cells(word, row, col, direction)
        rows = [cell[0] for cell in cells]
        cols = [cell[1] for cell in cells]
        if self.bounds is None:
            return min(rows), max(rows), min(cols), max(cols)
        min_r, max_r, min_c, max_c = self.bounds
        return min(min_r, *rows), max(max_r, *rows), min(min_c, *cols), max(max_c, *cols)

    def can_place(self, word, row, col, direction):
        other = OPPOSITE[direction]
        dr, dc = VECTORS[direction]
        # 새 칸의 옆(단어와 직각 방향)에는 다른 글자가 있으면 안 된다.
        side_r, side_c = dc, dr
        crossings = 0
        for cell, letter in zip(word_cells(word, row, col, direction), word):
            if cell in self.letters:
                # 교차는 기존 단어와 직각으로만 가능하고, 글자가 같아야 한다.
                if self.letters[cell] != letter or self.dirs[cell] != {other}:
                    return False
                crossings += 1
            else:
                for sign in (-1, 1):
                    neighbor = (cell[0] + side_r * sign, cell[1] + side_c * sign)
                    if neighbor in self.letters:
                        return False
        # 교차가 하나도 없거나 모두 겹치면 배치하지 않는다.
        if crossings == 0 or crossings == len(word):
            return False
        # 단어의 앞뒤 칸은 비어 있어야 한다 (단어 끝이 붙지 않게).
        before = (row - dr, col - dc)
        after = (row + dr * len(word), col + dc * len(word))
        if before in self.letters or after in self.letters:
            return False
        min_r, max_r, min_c, max_c = self._bounds_with(word, row, col, direction)
        return max_r - min_r < MAX_GRID and max_c - min_c < MAX_GRID

    def place(self, entry, row, col, direction):
        for cell, letter in zip(word_cells(entry.word, row, col, direction), entry.word):
            self.letters[cell] = letter
            self.dirs.setdefault(cell, set()).add(direction)
        self.placements.append((entry, row, col, direction))
        self.bounds = self._bounds_with(entry.word, row, col, direction)

    def options_for(self, entry):
        """이 단어를 넣을 수 있는 (행, 열, 방향) 목록. 기존 글자 한 개 이상과 직각으로 만난다."""
        found = set()
        for cell, letter in self.letters.items():
            covered = self.dirs[cell]
            if len(covered) != 1:
                continue
            direction = OPPOSITE[next(iter(covered))]
            dr, dc = VECTORS[direction]
            for index, char in enumerate(entry.word):
                if char != letter:
                    continue
                row, col = cell[0] - dr * index, cell[1] - dc * index
                if (row, col, direction) not in found and self.can_place(entry.word, row, col, direction):
                    found.add((row, col, direction))
        return sorted(found)


def _attempt(candidates, count, rng):
    board = _Board()
    first = rng.choice(candidates)
    board.place(first, 0, 0, ACROSS)
    used = {first.word}
    order = rng.sample(candidates, len(candidates))
    while len(board.placements) < count:
        placed = False
        examined = 0
        for entry in order:
            if entry.word in used:
                continue
            examined += 1
            if examined > CANDIDATES_PER_STEP:
                break
            options = board.options_for(entry)
            if options:
                row, col, direction = rng.choice(options)
                board.place(entry, row, col, direction)
                used.add(entry.word)
                placed = True
                break
        if not placed:
            return None
    return board


def _to_puzzle(board):
    min_r = min(row for row, _ in board.letters)
    min_c = min(col for _, col in board.letters)
    max_r = max(row for row, _ in board.letters)
    max_c = max(col for _, col in board.letters)

    def shift(row, col):
        return row - min_r, col - min_c

    letters = {shift(*cell): letter for cell, letter in board.letters.items()}
    starts = sorted({shift(row, col) for _, row, col, _ in board.placements})
    numbers = {cell: number for number, cell in enumerate(starts, start=1)}
    words = []
    for entry, row, col, direction in board.placements:
        start = shift(row, col)
        words.append({
            "number": numbers[start],
            "direction": direction,
            "row": start[0],
            "col": start[1],
            "length": len(entry.word),
            "word": entry.word,
            "clue": meaning_text(entry),
        })
    words.sort(key=lambda item: (item["direction"] != ACROSS, item["number"]))
    return {
        "rows": max_r - min_r + 1,
        "cols": max_c - min_c + 1,
        "letters": letters,
        "numbers": numbers,
        "words": words,
    }


def build_crossword(candidates, count, rng):
    """단어 count개가 서로 글자를 공유하는 퍼즐을 만든다. 실패하면 ValueError."""
    if len(candidates) < count:
        raise ValueError(f"단어가 {len(candidates)}개뿐이라 {count}개짜리 퍼즐을 만들 수 없습니다.")
    for _ in range(MAX_ATTEMPTS):
        board = _attempt(candidates, count, rng)
        if board is not None:
            return _to_puzzle(board)
    raise ValueError("낱말 퍼즐을 만들지 못했습니다. 다시 시도하세요.")


def grade_crossword(puzzle, typed):
    """typed는 {(행, 열): 입력 글자}. 칸마다 맞았는지 보고, 단어는 모든 칸이 맞아야 맞은 것으로 본다."""
    cells = []
    correct = set()
    for cell, letter in sorted(puzzle["letters"].items()):
        user_letter = typed.get(cell, "")
        is_correct = user_letter == letter
        if is_correct:
            correct.add(cell)
        cells.append({
            "r": cell[0],
            "c": cell[1],
            "letter": letter,
            "user_letter": user_letter,
            "is_correct": is_correct,
        })
    words = []
    for item in puzzle["words"]:
        cover = word_cells(item["word"], item["row"], item["col"], item["direction"])
        words.append({
            "number": item["number"],
            "direction": item["direction"],
            "word": item["word"],
            "is_correct": all(cell in correct for cell in cover),
        })
    return {
        "score": len(correct),
        "total": len(cells),
        "solved": sum(1 for item in words if item["is_correct"]),
        "cells": cells,
        "words": words,
    }
