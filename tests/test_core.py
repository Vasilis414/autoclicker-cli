import pytest
from fakes import FakeMouse, FakeTime

from autoclicker_cli.core import Clicker, ClickPlan, RunResult, parse_duration, parse_position


@pytest.fixture
def time():
    return FakeTime()


def run(mouse, **plan):
    return Clicker(mouse, mouse.time.clock, mouse.time.sleep).run(ClickPlan(**plan))


# --- parsing and validation ----------------------------------------------


@pytest.mark.parametrize(
    "text, seconds",
    [("250ms", 0.25), ("1.5s", 1.5), (".5s", 0.5), ("2m", 120), ("10 S", 10), ("0s", 0)],
)
def test_parse_duration(text, seconds):
    assert parse_duration(text) == pytest.approx(seconds)


@pytest.mark.parametrize("text", ["", "100", "ms", "-1s", "1h", "1,5s", "1s2ms", "nans", "1.s"])
def test_parse_duration_rejects(text):
    with pytest.raises(ValueError, match="invalid time"):
        parse_duration(text)


def test_parse_position():
    assert parse_position("640,480") == (640, 480)
    assert parse_position(" -1200 , 30 ") == (-1200, 30)
    for bad in ("640", "640x480", "1.5,2", "1,2,3", ""):
        with pytest.raises(ValueError, match="invalid position"):
            parse_position(bad)


@pytest.mark.parametrize(
    "change, message",
    [
        ({"interval": 0}, "at least 10ms"),
        ({"interval": 0.009}, "at least 10ms"),
        ({"interval": float("nan")}, "at least 10ms"),
        ({"count": None}, "either a count or a duration"),
        ({"duration": 5}, "either a count or a duration"),
        ({"count": 0}, "count must be"),
        ({"count": None, "duration": 0}, "duration must be"),
        ({"button": "fourth"}, "button must be"),
        ({"start_delay": -1}, "start delay"),
    ],
)
def test_plan_validation(change, message):
    with pytest.raises(ValueError, match=message):
        ClickPlan(**{"interval": 1, "count": 1, **change})


def test_shortest_interval_is_accepted():
    assert ClickPlan(interval=parse_duration("10ms"), count=1).interval == 0.01


# --- the click loop ------------------------------------------------------


def test_count(time):
    mouse = FakeMouse(time)
    assert run(mouse, interval=0.25, count=4) == RunResult(4, "finished")
    assert mouse.times == [0, 0.25, 0.5, 0.75]
    assert {button for _, button, _ in mouse.clicks} == {"left"}


@pytest.mark.parametrize(
    "interval, duration, clicks", [(0.25, 1, 4), (0.3, 1, 4), (0.1, 0.3, 3), (5, 1, 1)]
)
def test_duration_matches_the_estimate(time, interval, duration, clicks):
    mouse = FakeMouse(time)
    assert run(mouse, interval=interval, duration=duration).clicks == clicks
    assert ClickPlan(interval=interval, duration=duration).expected_clicks == clicks


def test_start_delay_button_and_position(time):
    mouse = FakeMouse(time)
    run(mouse, interval=1, count=2, start_delay=3, button="right", position=(10, 20))
    assert mouse.clicks == [(3, "right", (10, 20)), (4, "right", (10, 20))]


def test_slow_clicks_do_not_shift_the_schedule(time):
    mouse = FakeMouse(time, on_click=lambda m: time.sleep(0.04))
    run(mouse, interval=0.1, count=4)
    assert mouse.times == [0, 0.1, 0.2, 0.3]


def test_no_burst_after_a_stall(time):
    def stall_once(mouse):
        if len(mouse.clicks) == 1:
            time.sleep(5)

    mouse = FakeMouse(time, on_click=stall_once)
    run(mouse, interval=1, count=3)
    assert mouse.times == [0, 5, 6]


# --- stopping early ------------------------------------------------------


def test_corner_failsafe(time):
    def push_to_corner(mouse):
        if len(mouse.clicks) == 2:
            mouse.at = (0, 0)

    assert run(FakeMouse(time, on_click=push_to_corner), interval=1, count=9) == RunResult(
        2, "failsafe"
    )


def test_corner_failsafe_during_the_start_delay(time):
    result = run(FakeMouse(time, at=(1, 1)), interval=1, count=9, start_delay=3)
    assert result == RunResult(0, "failsafe")


def test_leaving_the_target_triggers_the_failsafe(time):
    def nudge_then_leave(mouse):
        mouse.at = (105, 100) if len(mouse.clicks) < 3 else (200, 100)

    mouse = FakeMouse(time, on_click=nudge_then_leave)
    assert run(mouse, interval=1, count=9, position=(100, 100)) == RunResult(3, "failsafe")


def test_target_in_the_corner_is_allowed(time):
    result = run(FakeMouse(time), interval=1, count=2, position=(0, 0))
    assert result == RunResult(2, "finished")


def test_failsafe_can_be_disabled(time):
    result = run(FakeMouse(time, at=(0, 0)), interval=1, count=2, failsafe=False)
    assert result == RunResult(2, "finished")


def test_ctrl_c_reports_the_clicks_made(time):
    mouse = FakeMouse(time)

    def sleep(seconds):
        if len(mouse.clicks) == 2:
            raise KeyboardInterrupt
        time.sleep(seconds)

    result = Clicker(mouse, time.clock, sleep).run(ClickPlan(interval=1, count=9))
    assert result == RunResult(2, "interrupt")
