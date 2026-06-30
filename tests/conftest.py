"""Shared pytest fixtures."""
from __future__ import annotations

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.data_loader import get_dataset


@pytest.fixture(scope="session")
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture(scope="session")
def dataset_df() -> pd.DataFrame:
    return get_dataset().df
