from app.core.circuit_breaker import CircuitBreaker, State


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def make_breaker(clock: FakeClock | None = None):
    return CircuitBreaker(
        failure_threshold=3, cooldown_seconds=30.0, clock=clock or FakeClock()
    )


def test_starts_closed_and_allows_requests():
    breaker = make_breaker()

    assert breaker.state == State.CLOSED
    assert breaker.allow_request() is True


def test_opens_after_threshold_failures():
    breaker = make_breaker()

    breaker.record_failure()
    breaker.record_failure()
    assert breaker.state == State.CLOSED

    breaker.record_failure()
    assert breaker.state == State.OPEN
    assert breaker.allow_request() is False


def test_half_open_after_cooldown():
    clock = FakeClock()
    breaker = make_breaker(clock)

    for i in range(3):
        breaker.record_failure()

    clock.advance(30)

    assert breaker.allow_request() is True
    assert breaker.state == State.HALF_OPEN


def test_success_in_half_open_closes():
    clock = FakeClock()
    breaker = make_breaker(clock)

    for _ in range(3):
        breaker.record_failure()

    clock.advance(30)
    breaker.allow_request()
    assert breaker.state == State.HALF_OPEN
    breaker.record_success()

    assert breaker.state == State.CLOSED
    assert breaker.failures == 0


def test_failure_in_half_open_reopens():
    clock = FakeClock()
    breaker = make_breaker(clock)

    for _ in range(3):
        breaker.record_failure()

    clock.advance(30)
    breaker.allow_request()
    assert breaker.state == State.HALF_OPEN
    breaker.record_failure()

    assert breaker.state == State.OPEN
    assert breaker.allow_request() is False
