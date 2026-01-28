#!/usr/bin/env python3
"""
Generate phonewords using an external dictionary (wordfreq).

Examples:
  python3 phoneword.py 8016361308
  python3 phoneword.py "(801) 636-1308" --max-suffix-digits 2
  python3 phoneword.py 8016361308 --all --min-length 4
"""
from __future__ import annotations

import argparse
import itertools
import re
import sys
from typing import Dict, Iterable, List, Set, Tuple

try:
    import wordfreq
except ImportError:  # pragma: no cover - runtime dependency
    print(
        "Missing dependency: wordfreq. Install with:\n"
        "  python3 -m pip install wordfreq",
        file=sys.stderr,
    )
    sys.exit(2)


DEFAULT_DIGIT_MAP: Dict[str, str] = {
    "2": "abc",
    "3": "def",
    "4": "ghi",
    "5": "jkl",
    "6": "mno",
    "7": "pqrs",
    "8": "tuv",
    "9": "wxyz",
    "0": "o",
    "1": "il",
}


def normalize_number(raw: str) -> str:
    digits = re.sub(r"\D", "", raw)
    if not digits:
        raise ValueError("No digits found in input.")
    return digits


def format_result(prefix: str, word: str, suffix: str) -> str:
    parts: List[str] = []
    if prefix:
        parts.append(prefix)
    parts.append(word.upper())
    if suffix:
        parts.append(suffix)
    return "-".join(parts)


def words_for_digits(
    digits: str,
    digit_map: Dict[str, str],
    wordlist: str,
    cache: Dict[str, Set[str]],
) -> Set[str]:
    if digits in cache:
        return cache[digits]

    choices: List[str] = []
    for digit in digits:
        letters = digit_map.get(digit, "")
        if not letters:
            cache[digits] = set()
            return cache[digits]
        choices.append(letters)

    words: Set[str] = set()
    for letters in itertools.product(*choices):
        candidate = "".join(letters)
        if wordfreq.word_frequency(candidate, "en", wordlist=wordlist) > 0:
            words.add(candidate)

    cache[digits] = words
    return words


def find_phonewords(
    number: str,
    min_length: int,
    max_suffix_digits: int | None,
    wordlist: str,
    digit_map: Dict[str, str],
) -> List[Tuple[int, str]]:
    cache: Dict[str, Set[str]] = {}
    results: List[Tuple[int, str]] = []

    for start in range(len(number)):
        for end in range(start + min_length, len(number) + 1):
            suffix = number[end:]
            if max_suffix_digits is not None and len(suffix) > max_suffix_digits:
                continue

            digits = number[start:end]
            words = words_for_digits(digits, digit_map, wordlist, cache)
            if not words:
                continue

            prefix = number[:start]
            for word in words:
                results.append((len(digits), format_result(prefix, word, suffix)))

    return results


def main(argv: Iterable[str]) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Find phonewords using the wordfreq dictionary. "
            "Outputs the longest word matches by default."
        )
    )
    parser.add_argument("number", help="Phone number (digits or formatted).")
    parser.add_argument(
        "--min-length",
        type=int,
        default=3,
        help="Minimum word length to consider (default: 3).",
    )
    parser.add_argument(
        "--max-suffix-digits",
        type=int,
        default=2,
        help="Maximum digits allowed after the word (default: 2).",
    )
    parser.add_argument(
        "--wordlist",
        choices=["large", "best", "small"],
        default="large",
        help="Wordfreq dictionary to use (default: large).",
    )
    parser.add_argument(
        "--zero-letters",
        default=DEFAULT_DIGIT_MAP["0"],
        help="Letters to map digit 0 to (default: o).",
    )
    parser.add_argument(
        "--one-letters",
        default=DEFAULT_DIGIT_MAP["1"],
        help="Letters to map digit 1 to (default: il).",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Show all matches instead of only the longest words.",
    )

    args = parser.parse_args(list(argv))

    try:
        number = normalize_number(args.number)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    digit_map = dict(DEFAULT_DIGIT_MAP)
    digit_map["0"] = args.zero_letters
    digit_map["1"] = args.one_letters

    results = find_phonewords(
        number=number,
        min_length=max(1, args.min_length),
        max_suffix_digits=args.max_suffix_digits,
        wordlist=args.wordlist,
        digit_map=digit_map,
    )

    if not results:
        print("No dictionary words found for that number.")
        return 0

    if args.all:
        output = sorted({entry for _, entry in results})
    else:
        max_len = max(length for length, _ in results)
        output = sorted({entry for length, entry in results if length == max_len})

    for line in output:
        print(line)

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
