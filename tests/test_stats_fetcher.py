# tests/test_stats_fetcher.py
"""
Unit tests for src/fetchers/stats_fetcher.py -- commit counting.

No network access: the GraphQL call is replaced with a canned response.
"""

import pytest

from fetchers import stats_fetcher


def _response(public_commits: int, private_contributions: int) -> dict:
    return {
        "data": {
            "user": {
                "name": "Test User",
                "contributionsCollection": {
                    "totalCommitContributions": public_commits,
                    "restrictedContributionsCount": private_contributions,
                    "totalPullRequestReviewContributions": 0,
                },
                "repositoriesContributedTo": {"totalCount": 0},
                "pullRequests": {"totalCount": 0},
                "mergedPullRequests": {"totalCount": 0},
                "openIssues": {"totalCount": 0},
                "closedIssues": {"totalCount": 0},
                "followers": {"totalCount": 0},
                "repositoryDiscussions": {"totalCount": 0},
                "repositoryDiscussionComments": {"totalCount": 0},
                "repositories": {"totalCount": 0, "nodes": []},
            }
        }
    }


@pytest.fixture
def canned(monkeypatch):
    monkeypatch.setattr(
        stats_fetcher, "graphql", lambda query, variables, token: _response(171, 790)
    )


class TestCountPrivate:
    def test_default_counts_public_commits_only(self, canned):
        data = stats_fetcher.fetch_stats("someone", token="t")
        assert data["totalCommits"] == 171
        assert data["privateContributions"] is None

    def test_count_private_keeps_private_activity_out_of_commits(self, canned):
        # restrictedContributionsCount mixes private commits, PRs and issues,
        # so it must not be reported as commits.
        data = stats_fetcher.fetch_stats("someone", count_private=True, token="t")
        assert data["totalCommits"] == 171
        assert data["privateContributions"] == 790

    def test_count_private_still_raises_rank(self, canned):
        public = stats_fetcher.fetch_stats("someone", token="t")
        private = stats_fetcher.fetch_stats("someone", count_private=True, token="t")
        assert private["rank"]["percentile"] < public["rank"]["percentile"]

    def test_query_asks_for_restricted_count(self):
        assert "restrictedContributionsCount" in stats_fetcher._STATS_QUERY


class TestStars:
    def test_sums_stargazer_count_and_skips_excluded(self, monkeypatch):
        body = _response(0, 0)
        body["data"]["user"]["repositories"]["nodes"] = [
            {"name": "a", "stargazerCount": 4},
            {"name": "b", "stargazerCount": 2},
            {"name": "skip", "stargazerCount": 100},
        ]
        monkeypatch.setattr(stats_fetcher, "graphql", lambda query, variables, token: body)
        data = stats_fetcher.fetch_stats("someone", exclude_repo=["skip"], token="t")
        assert data["totalStars"] == 6

    def test_query_avoids_stargazers_connection(self):
        # Fine-grained tokens are refused the stargazers connection; the plain count works.
        assert "stargazers {" not in stats_fetcher._STATS_QUERY
