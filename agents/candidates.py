"""candidates.py - username-mutation candidate generation."""

LEET_MAP = {"a": "4", "e": "3", "i": "1", "o": "0", "s": "5"}


def leetspeak(word):
    return "".join(LEET_MAP.get(c, c) for c in word.lower())


def mutate(word):
    variants = {word, word.lower(), word.upper(), word.capitalize(), word[::-1]}
    leet = leetspeak(word)
    variants.add(leet)
    variants.add(leet.capitalize())
    suffixes = ["", "1", "12", "123", "!", "@", "#", "01", "99", "2024", "2025", "2026"]
    out = set()
    for v in variants:
        for suf in suffixes:
            out.add(v + suf)
    return out
