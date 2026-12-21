# tests/test_repo_fetcher.py
"""
Unit tests for src/fetchers/repo_fetcher.py.

No network access: the GraphQL call is replaced with a canned response.
"""

import pytest

from common.http_client import GraphQLError
from fetchers import repo_fetcher


def _repo(**overrides) -> dict:
    repo = {
        "name": "tool",
        "nameWithOwner": "someone/tool",
        "isPrivate": False,
        "isArchived": False,
        "isTemplate": False,
        "stargazerCount": 4,
        "description": "A tool",
        "primaryLanguage": {"color": "#00ADD8", "id": "x", "name": "Go"},
        "forkCount": 1,
    }
    repo.update(overrides)
    return repo


def _patch(monkeypatch, data: dict) -> None:
    monkeypatch.setattr(
        repo_fetcher, "graphql", lambda query, variables, token: {"data": data}
    )


class TestFetchRepo:
    def test_query_uses_repository_owner_only(self):
        # Asking user and organization together errors for one of them on every login.
        assert "repositoryOwner(login: $login)" in repo_fetcher._REPO_QUERY
        assert "organization(" not in repo_fetcher._REPO_QUERY
        assert "user(" not in repo_fetcher._REPO_QUERY

    def test_returns_repo(self, monkeypatch):
        _patch(monkeypatch, {"repositoryOwner": {"repository": _repo()}})
        data = repo_fetcher.fetch_repo("someone", "tool", token="t")
        assert data["nameWithOwner"] == "someone/tool"
        assert data["starCount"] == 4
        assert data["forkCount"] == 1

    def test_missing_owner_raises(self, monkeypatch):
        _patch(monkeypatch, {"repositoryOwner": None})
        with pytest.raises(GraphQLError, match="not found"):
            repo_fetcher.fetch_repo("nobody", "tool", token="t")

    def test_missing_repo_raises(self, monkeypatch):
        _patch(monkeypatch, {"repositoryOwner": {"repository": None}})
        with pytest.raises(GraphQLError, match="not found"):
            repo_fetcher.fetch_repo("someone", "nope", token="t")

    def test_private_repo_raises(self, monkeypatch):
        _patch(monkeypatch, {"repositoryOwner": {"repository": _repo(isPrivate=True)}})
        with pytest.raises(GraphQLError, match="private"):
            repo_fetcher.fetch_repo("someone", "tool", token="t")
