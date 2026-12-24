# tests/test_stats_card.py
"""
Unit tests for src/cards/stats_card.py -- the private activity row.
"""

from cards.stats_card import render_stats_card


def _stats(private=None) -> dict:
    return {
        "name": "Test User",
        "username": "someone",
        "totalStars": 1,
        "totalCommits": 171,
        "privateContributions": private,
        "totalPRs": 2,
        "totalPRsMerged": 1,
        "mergedPRsPercentage": 50.0,
        "totalReviews": 0,
        "totalIssues": 3,
        "totalDiscussionsStarted": 0,
        "totalDiscussionsAnswered": 0,
        "contributedTo": 4,
        "followers": 0,
        "rank": {"level": "B", "percentile": 40.0},
    }


class TestPrivateActivityRow:
    def test_no_row_without_count_private(self):
        svg = render_stats_card(_stats(), {})
        assert "Private Activity" not in svg

    def test_own_row_next_to_public_commits(self):
        svg = render_stats_card(_stats(private=790), {})
        assert "Private Activity (this year)" in svg
        assert ">790<" in svg
        assert ">171<" in svg

    def test_row_adds_height(self):
        without = render_stats_card(_stats(), {})
        with_row = render_stats_card(_stats(private=790), {})
        height = lambda svg: int(svg.split('height="', 1)[1].split('"', 1)[0])
        assert height(with_row) == height(without) + 25

    def test_hide_private(self):
        svg = render_stats_card(_stats(private=790), {"hide": ["private"]})
        assert "Private Activity (this year)" not in svg
