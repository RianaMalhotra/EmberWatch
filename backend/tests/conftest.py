import pytest


@pytest.fixture(autouse=True)
def fresh_rate_limits():
    """The in-memory limiters (Sprint 7, #59) live as long as the process, so
    clear them before each test; otherwise one test's requests would count
    against the next."""
    import app as api
    import report_moderation

    api.ash_limiter.reset()
    report_moderation.staff_limiter.reset()
    yield
