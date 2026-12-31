from types import SimpleNamespace

import pytest
from fakes import FakeMouse, FakeTime

from autoclicker_cli.cli import build_parser, main
from autoclicker_cli.core import Clicker
from autoclicker_cli.mouse import BackendUnavailable, PynputBackend


def run_main(argv, mouse):
    return main(
        argv, lambda: mouse, lambda backend: Clicker(backend, mouse.time.clock, mouse.time.sleep)
    )


def test_defaults():
    args = build_parser().parse_args(["-i", "100ms", "-n", "5"])
    assert args.interval == pytest.approx(0.1)
    assert (args.count, args.duration, args.button) == (5, None, "left")
    assert (args.position, args.start_delay, args.no_failsafe) == (None, 3.0, False)


def test_all_options():
    args = build_parser().parse_args(
        "--interval 2s --duration 1m --button middle --position 5,6 --start-delay 0s".split()
    )
    assert (args.interval, args.duration, args.button) == (2, 60, "middle")
    assert (args.position, args.start_delay) == ((5, 6), 0)


def test_negative_position_for_a_second_monitor():
    args = build_parser().parse_args(["-i", "1s", "-n", "1", "--position=-800,40"])
    assert args.position == (-800, 40)


@pytest.mark.parametrize(
    "argv, message",
    [
        ("-n 5", "--interval"),
        ("-i 1s", "one of the arguments"),
        ("-i 1s -n 5 -d 5s", "not allowed with"),
        ("-i 100 -n 5", "use a number with a unit"),
        ("-i 1ms -n 5", "at least 10ms"),
        ("-i 1s -n 0", "count must be"),
        ("-i 1s -n 1 -b side", "invalid choice"),
        ("-i 1s -n 1 -p here", "invalid position"),
    ],
)
def test_usage_errors(capsys, argv, message):
    with pytest.raises(SystemExit) as info:
        main(argv.split())
    assert info.value.code == 2
    assert message in capsys.readouterr().err


def test_run(capsys):
    mouse = FakeMouse(FakeTime())
    assert run_main(["-i", "500ms", "-n", "3", "-b", "right"], mouse) == 0
    assert mouse.times == [3, 3.5, 4]
    out = capsys.readouterr().out
    assert "3 right clicks at the pointer, every 0.5s" in out
    assert "Done: 3 of 3 clicks." in out


def test_failsafe_has_its_own_exit_code(capsys):
    assert run_main(["-i", "1s", "-n", "3"], FakeMouse(FakeTime(), at=(0, 0))) == 3
    assert "Stopped by failsafe: 0 of 3" in capsys.readouterr().out


def test_dry_run_needs_no_backend(capsys):
    def unavailable():
        raise AssertionError("must not be called")

    assert main(["-i", "1s", "-d", "10s", "-p", "1,2", "--dry-run"], unavailable) == 0
    assert "10 left clicks at 1,2" in capsys.readouterr().out


# --- pynput --------------------------------------------------------------


def test_missing_pynput(capsys):
    def import_module(name):
        raise ModuleNotFoundError(f"No module named {name!r}", name=name)

    assert main(["-i", "1s", "-n", "1"], lambda: PynputBackend(import_module)) == 1
    assert 'pip install "autoclicker-cli[click]"' in capsys.readouterr().err


def test_missing_display_is_not_reported_as_missing_pynput():
    def import_module(name):
        raise ImportError("this platform is not supported: no display")

    with pytest.raises(BackendUnavailable, match="cannot reach the display.*no display"):
        PynputBackend(import_module)


def test_pynput_calls():
    clicked = []
    controller = SimpleNamespace(position=(1.7, 2.2), click=clicked.append)
    module = SimpleNamespace(
        Controller=lambda: controller, Button=SimpleNamespace(left="L", right="R", middle="M")
    )
    backend = PynputBackend(lambda name: module)
    assert backend.position() == (1, 2)
    backend.move((30, 40))
    assert controller.position == (30, 40)
    backend.click("middle")
    assert clicked == ["M"]


def test_dry_run_never_constructs_backend_or_clicker(capsys):
    def forbidden(*args):
        pytest.fail("dry run must never initialize the mouse or scheduler")

    assert main(
        ["-i", "500ms", "-d", "1100ms", "--position=-800,40", "--dry-run"],
        forbidden,
        forbidden,
    ) == 0
    assert capsys.readouterr().out == (
        "Dry run: 3 left clicks at -800,40, every 0.5s, starting in 3s\n"
    )
