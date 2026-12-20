from app.core.rate_limit import SlidingWindowRateLimiter


def test_limiter_allows_up_to_limit_then_blocks():
    lim = SlidingWindowRateLimiter(limit_per_minute=3, window_seconds=60)
    assert [lim.allow("u1", now=1000.0 + i) for i in range(3)] == [True, True, True]
    assert lim.allow("u1", now=1003.0) is False
    assert lim.allow("other-user", now=1003.0) is True


def test_limiter_window_slides():
    lim = SlidingWindowRateLimiter(limit_per_minute=2, window_seconds=60)
    assert lim.allow("u", now=0.0)
    assert lim.allow("u", now=1.0)
    assert not lim.allow("u", now=2.0)
    assert lim.allow("u", now=61.0)  # first hit expired
