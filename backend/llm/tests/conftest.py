import pytest
from pydantic_ai import models


@pytest.fixture(autouse=True)
def no_model_requests(settings):
    """Tests never reach a real provider, even with a key in the environment."""
    settings.ANTHROPIC_API_KEY = ""
    models.ALLOW_MODEL_REQUESTS = False
