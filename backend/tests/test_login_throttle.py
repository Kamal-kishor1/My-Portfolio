import pytest

from app.services.login_throttle import email_identifier, failure_delay_seconds


@pytest.mark.parametrize(
    ("failures", "delay"),
    [(1, 1), (2, 2), (3, 4), (4, 8), (5, 16), (6, 30), (7, 30), (20, 30)],
)
def test_failed_login_delay_grows_and_has_a_cap(failures: int, delay: int):
    assert failure_delay_seconds(failures) == delay


def test_email_identifier_is_case_and_whitespace_normalized():
    assert email_identifier("  Admin@Example.com ") == email_identifier("admin@example.com")
    assert email_identifier("admin@example.com") != email_identifier("other@example.com")
