import pytest

from crate_designer.config import load_settings


@pytest.fixture(scope="session")
def settings_default():
    return load_settings()
