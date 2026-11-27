from mezzanine.api.limits import RateLimiter


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def test_allows_up_to_the_limit_per_window():
    clock = Clock()
    limiter = RateLimiter(2, 10.0, clock)
    assert [limiter.allow("a"), limiter.allow("a"), limiter.allow("a")] == [True, True, False]
    assert limiter.allow("b")  # each client has its own count
    clock.now = 10.5  # the window slid past the first requests
    assert limiter.allow("a")


def test_rejected_requests_do_not_count():
    clock = Clock()
    limiter = RateLimiter(1, 10.0, clock)
    limiter.allow("a")
    clock.now = 5.0
    assert not limiter.allow("a")
    clock.now = 10.1  # only the accepted request at 0 counted
    assert limiter.allow("a")
