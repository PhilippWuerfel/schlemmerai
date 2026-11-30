import asyncio
from concurrent.futures import ThreadPoolExecutor

import pytest
from asgiref.sync import sync_to_async
from django.db import connections
from pydantic_ai import models

from accounts.tests.factories import UserFactory
from llm.schemas import GenerationRequest


@pytest.fixture(autouse=True)
def no_model_requests(settings):
    """Tests never reach a real provider, even with a key in the environment."""
    settings.ANTHROPIC_API_KEY = ""
    models.ALLOW_MODEL_REQUESTS = False


@pytest.fixture
def user(db):
    return UserFactory()


@pytest.fixture
def request_():
    return GenerationRequest(
        wish="Something with tomatoes",
        language="en",
        pantry=["Salt", "Tomatoes", "Pasta", "Olive oil", "Garlic"],
        pantry_only=False,
        excluded=["Coriander"],
        diet="vegetarian",
        servings=2,
        max_minutes=30,
    )


def run_async(function):
    """Run in a fresh thread: Playwright keeps an event loop running in the
    test thread once an E2E test has started, so asyncio.run fails there."""

    async def run():
        try:
            return await function()
        finally:
            # The services' database work ran in sync_to_async's thread; close
            # its connection, or the test database cannot be dropped.
            await sync_to_async(connections.close_all)()

    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, run()).result()


async def collect(iterator, log=None):
    events = []
    async for event in iterator:
        events.append(event)
        if log is not None:
            log.append(event)
    return events
