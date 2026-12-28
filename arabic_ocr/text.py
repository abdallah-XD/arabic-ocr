"""Arabic letters: which ones are read, how they join, and the order they appear in on paper."""
import re
import unicodedata

LETTERS = "ءآأؤإئابةتثجحخدذرزسشصضطظعغفقكلمنهوىي"
DIGITS = "0123456789٠١٢٣٤٥٦٧٨٩"
MARKS = " .،؟:!-/"
ALPHABET = LETTERS + DIGITS + MARKS
BLANK = 0
INDEX = {letter: number for number, letter in enumerate(ALPHABET, 1)}

_NUMBER = re.compile(f"[{DIGITS}]+(?:[./:][{DIGITS}]+)*")


def _joined_forms():
    """Unicode names the shape of every letter in every position, so the table does not have to be typed by hand."""
    forms = {}
    for code in range(0xFE80, 0xFEFD):
        position, *letters = unicodedata.decomposition(chr(code)).split()
        forms.setdefault("".join(chr(int(letter, 16)) for letter in letters), {})[position.strip("<>")] = chr(code)
    return forms


FORMS = _joined_forms()


def shape(word: str) -> str:
    """Replaces every letter by the shape it takes between its neighbours. Lam and alef become one shape."""
    pieces, i = [], 0
    while i < len(word):
        pair = word[i:i + 2]
        pieces.append(pair if len(pair) == 2 and pair in FORMS else word[i])
        i += len(pieces[-1])
    ties_on = lambda piece: "initial" in FORMS.get(piece, {})
    ties_back = lambda piece: "final" in FORMS.get(piece, {})
    shaped = []
    for k, piece in enumerate(pieces):
        if piece not in FORMS:
            shaped.append(piece)
            continue
        before = k > 0 and ties_on(pieces[k - 1]) and ties_back(piece)
        after = k + 1 < len(pieces) and ties_on(piece) and ties_back(pieces[k + 1])
        shaped.append(FORMS[piece]["medial" if before and after else "final" if before else "initial" if after else "isolated"])
    return "".join(shaped)


def as_seen(text: str) -> str:
    """The line in the order it is met from the right edge of the paper. Arabic is already in that order; numbers are written the other way."""
    return _NUMBER.sub(lambda number: number.group()[::-1], text)


def as_written(seen: str) -> str:
    """The way back from `as_seen`."""
    return _NUMBER.sub(lambda number: number.group()[::-1], seen)


def encode(text: str) -> list[int]:
    return [INDEX[letter] for letter in as_seen(text)]


def decode(steps) -> str:
    """Turns the best class of every step into text: repeats are merged and blanks are dropped."""
    seen, last = [], BLANK
    for step in steps:
        if step != last and step != BLANK:
            seen.append(ALPHABET[step - 1])
        last = step
    return re.sub(" +", " ", as_written("".join(seen))).strip()


def distance(a, b) -> int:
    """How many letters have to be changed, added or removed to turn one text into the other."""
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        before, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            before, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, before + (x != y))
    return row[-1]
