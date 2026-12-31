# -*- coding: utf-8 -*-
"""Shared pytest setup: load the checker script and build the made-up tree."""
import importlib.util
import io
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import fixture_repo  # noqa: E402


def load_checker():
    """Import scripts/check_consistency.py without running its checks."""
    path = REPO_ROOT / "scripts" / "check_consistency.py"
    spec = importlib.util.spec_from_file_location("check_consistency", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="session")
def checker():
    return load_checker()


@pytest.fixture
def repo(tmp_path):
    """A fresh copy of the made-up tree. Every rule passes on it."""
    return fixture_repo.build(tmp_path)


@pytest.fixture(scope="session")
def baseline(checker, tmp_path_factory):
    """The report for the untouched made-up tree, built once per session."""
    root = fixture_repo.build(tmp_path_factory.mktemp("baseline"))
    return checker.run(root, out=io.StringIO())


@pytest.fixture
def run(checker):
    """Run every check against a tree and return the report, without printing."""
    def _run(root):
        return checker.run(root, out=io.StringIO())
    return _run
