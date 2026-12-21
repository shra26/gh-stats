# tests/test_repo_card.py
"""
Layout tests for src/cards/repo_card.py -- the repository pin card.
"""

import re

import pytest

from cards.repo_card import render_repo_card


def _repo(description):
    return {
        "name": "tool",
        "nameWithOwner": "someone/tool",
        "description": description,
        "primaryLanguage": {"color": "#3572A5", "name": "Python"},
        "starCount": 17400,
        "forkCount": 4800,
    }


def _height(svg: str) -> float:
    return float(re.search(r'<svg width="400" height="([0-9.]+)"', svg).group(1))


def _footer_y(svg: str) -> float:
    # Body is offset by 25px; the footer group is the last translate in it.
    ys = re.findall(r'<g transform="translate\(0, ([0-9.]+)\)">', svg)
    return 25 + float(ys[-1])


@pytest.mark.parametrize(
    "description",
    [None, "Short one", "A description long enough to wrap onto a second line of the card"],
)
def test_footer_fits_inside_card(description):
    svg = render_repo_card(_repo(description), {"theme": "tokyonight"})
    # The footer baseline needs room below it for the text and the bottom padding.
    assert _footer_y(svg) + 15 <= _height(svg)


def test_longer_description_makes_a_taller_card():
    short = render_repo_card(_repo("Short one"), {})
    long_ = render_repo_card(
        _repo("A description long enough to wrap onto a second line of the card"), {}
    )
    assert _height(long_) > _height(short)


def test_footer_shows_language_stars_and_forks():
    svg = render_repo_card(_repo("Short one"), {})
    assert "Python" in svg
    assert "17.4k" in svg
    assert "4.8k" in svg


def test_forks_use_the_fork_icon_not_the_repo_icon():
    from common.icons import ICONS

    svg = render_repo_card(_repo("Short one"), {})
    assert ICONS["fork"] in svg
    # The repo icon appears once, in the title row only.
    assert svg.count(ICONS["repos"]) == 1
