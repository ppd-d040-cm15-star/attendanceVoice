"""Turn a spoken roll-call transcript into a set of present roll numbers.

A student is marked present if EITHER their roll number OR their name is
detected in the transcript, so the teacher can call out either one (or both).
Names are matched fuzzily to tolerate Whisper's spelling of Indian names, etc.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from rapidfuzz import fuzz

# Spoken number words -> value, enough to cover a class roster (0-99).
_ONES = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19,
}
_TENS = {
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}

# Filler words that appear in roll-calls but aren't part of a name.
_STOPWORDS = {"roll", "number", "no", "and", "present", "here", "sir", "maam", "ma'am"}


@dataclass
class MatchResult:
    present_rolls: set[int]
    matched_numbers: set[int]      # roll numbers heard literally in the speech
    matched_names: dict[int, int]  # roll_no -> best fuzzy score for the name


def _words_to_numbers(text: str) -> list[int]:
    """Extract integers from text, handling both digits and spoken words."""
    found: list[int] = []

    # 1) Plain digit sequences: "roll number 12".
    found.extend(int(m) for m in re.findall(r"\d+", text))

    # 2) Spoken words: "twenty three", "seven".
    tokens = re.findall(r"[a-z]+", text.lower())
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok in _TENS:
            value = _TENS[tok]
            if i + 1 < len(tokens) and tokens[i + 1] in _ONES and _ONES[tokens[i + 1]] < 10:
                value += _ONES[tokens[i + 1]]
                i += 1
            found.append(value)
        elif tok in _ONES:
            found.append(_ONES[tok])
        i += 1

    return found


def _clean_name_tokens(text: str) -> str:
    tokens = [t for t in re.findall(r"[a-z']+", text.lower()) if t not in _STOPWORDS]
    return " ".join(tokens)


def match_transcript(transcript: str, roster, name_threshold: int = 82) -> MatchResult:
    """Match a transcript against the roster.

    ``roster`` is an iterable of (roll_no, name) pairs.
    """
    transcript = transcript or ""
    heard_numbers = set(_words_to_numbers(transcript))
    cleaned = _clean_name_tokens(transcript)

    present: set[int] = set()
    matched_numbers: set[int] = set()
    matched_names: dict[int, int] = {}

    for roll_no, name in roster:
        roll_no = int(roll_no)
        hit = False

        if roll_no in heard_numbers:
            matched_numbers.add(roll_no)
            hit = True

        # Fuzzy-match the name against the whole cleaned transcript. token_set_ratio
        # handles word order and extra words around the name.
        name_norm = _clean_name_tokens(str(name))
        if name_norm and cleaned:
            score = int(fuzz.token_set_ratio(name_norm, cleaned))
            # Also try partial against the strongest single first-name match.
            score = max(score, int(fuzz.partial_ratio(name_norm, cleaned)))
            if score >= name_threshold:
                matched_names[roll_no] = score
                hit = True

        if hit:
            present.add(roll_no)

    return MatchResult(
        present_rolls=present,
        matched_numbers=matched_numbers,
        matched_names=matched_names,
    )
