import random

import pytest
import torch

from arabic_ocr.model import Reader
from arabic_ocr.text import ALPHABET, FORMS, as_seen, as_written, decode, distance, encode, shape
from arabic_ocr.words import Writer, split_words


@pytest.mark.parametrize("word, forms", [
    ("كتاب", ["initial", "medial", "final", "isolated"]),
    ("ورد", ["isolated", "isolated", "isolated"]),
    ("سماء", ["initial", "medial", "final", "isolated"]),
    ("بيت", ["initial", "medial", "final"]),
    ("مدرسة", ["initial", "final", "isolated", "initial", "final"]),
])
def test_letters_take_the_shape_of_their_place(word, forms):
    assert shape(word) == "".join(FORMS[letter][form] for letter, form in zip(word, forms))


def test_lam_and_alef_become_one_shape():
    assert shape("لا") == FORMS["لا"]["isolated"]
    assert shape("سلام") == FORMS["س"]["initial"] + FORMS["لا"]["final"] + FORMS["م"]["isolated"]
    assert len(shape("الآن")) == 3


def test_numbers_and_marks_are_left_alone():
    assert shape("15/10") == "15/10" and shape("بيت.")[-1] == "."


def test_numbers_are_turned_and_come_back():
    assert as_seen("يوم 15/10/2026 مساء") == "يوم 6202/01/51 مساء"
    chance = random.Random(1)
    writer = Writer(split_words()[0], chance, invented=0.3)
    for _ in range(500):
        line = writer.line()
        assert set(line) <= set(ALPHABET) and as_written(as_seen(line)) == line
        assert decode([step for letter in encode(line) for step in (letter, letter, 0)]) == line


def test_repeats_need_a_blank_between_them():
    meem = ALPHABET.index("م") + 1
    assert decode([meem, meem, 0, 0]) == "م" and decode([meem, 0, meem]) == "مم"


def test_distance():
    assert distance("كتاب", "كتاب") == 0 and distance("كتاب", "كتب") == 1 and distance("", "بيت") == 3 and distance("قلم", "علم") == 1


def test_the_words_of_the_test_are_never_trained_on():
    known, held_out = split_words()
    assert len(held_out) > 80 and not set(known) & set(held_out)


def test_the_network_names_two_letters_for_each_column():
    model = Reader().eval()
    for width in (16, 100, 403):
        assert model(torch.zeros(2, 1, 48, width)).shape == (2, Reader.steps(width), len(ALPHABET) + 1)
