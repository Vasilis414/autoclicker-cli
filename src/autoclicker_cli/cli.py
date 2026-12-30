"""Command-line interface."""

from __future__ import annotations

import argparse
import sys
from typing import Callable, Optional, Sequence

from autoclicker_cli import __version__
from autoclicker_cli.core import (
    BUTTONS,
    ClickBackend,
    Clicker,
    ClickPlan,
    parse_duration,
    parse_position,
)
from autoclicker_cli.mouse import BackendUnavailable, PynputBackend

EXIT_CODES = {"finished": 0, "failsafe": 3, "interrupt": 130}


def _argument(parse: Callable) -> Callable:
    """Let argparse show the message of a ValueError raised by ``parse``."""

    def convert(text: str):
        try:
            return parse(text)
        except ValueError as exc:
            raise argparse.ArgumentTypeError(str(exc)) from exc

    return convert


def build_parser() -> argparse.ArgumentParser:
    duration = _argument(parse_duration)
    parser = argparse.ArgumentParser(
        prog="autoclicker",
        description="Click the mouse at a steady interval.",
        epilog="Times need a unit: 250ms, 1.5s or 2m. To stop early, press Ctrl+C, or push the "
        "pointer into the top-left screen corner (with --position: move it off the target).",
    )
    parser.add_argument(
        "-i", "--interval", type=duration, required=True, metavar="TIME",
        help="time between clicks (at least 10ms)",
    )
    length = parser.add_mutually_exclusive_group(required=True)
    length.add_argument("-n", "--count", type=int, metavar="N", help="stop after N clicks")
    length.add_argument(
        "-d", "--duration", type=duration, metavar="TIME", help="stop after this much time"
    )
    parser.add_argument(
        "-b", "--button", choices=BUTTONS, default="left", help="mouse button (default: left)"
    )
    parser.add_argument(
        "-p", "--position", type=_argument(parse_position), metavar="X,Y",
        help="click at this screen position (default: wherever the pointer is)",
    )
    parser.add_argument(
        "-s", "--start-delay", type=duration, default=3.0, metavar="TIME",
        help="wait before the first click (default: 3s)",
    )
    parser.add_argument(
        "--no-failsafe", action="store_true", help="do not stop when the pointer is moved away"
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="describe the run without clicking"
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def describe(plan: ClickPlan) -> str:
    clicks = plan.expected_clicks
    where = "the pointer" if plan.position is None else "{},{}".format(*plan.position)
    return (
        f"{clicks} {plan.button} click{'' if clicks == 1 else 's'} at {where}, "
        f"every {plan.interval:g}s, starting in {plan.start_delay:g}s"
    )


def main(
    argv: Optional[Sequence[str]] = None,
    get_backend: Callable[[], ClickBackend] = PynputBackend,
    make_clicker: Callable[[ClickBackend], Clicker] = Clicker,
) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        plan = ClickPlan(
            interval=args.interval,
            count=args.count,
            duration=args.duration,
            button=args.button,
            position=args.position,
            start_delay=args.start_delay,
            failsafe=not args.no_failsafe,
        )
    except ValueError as exc:
        parser.error(str(exc))

    if args.dry_run:
        print(f"Dry run: {describe(plan)}")
        return 0

    try:
        backend = get_backend()
    except BackendUnavailable as exc:
        print(f"autoclicker: error: {exc}", file=sys.stderr)
        return 1

    print(describe(plan))
    if not plan.failsafe:
        print("Press Ctrl+C to stop.", flush=True)
    elif plan.position is None:
        print("To stop: Ctrl+C, or push the pointer into the top-left corner.", flush=True)
    else:
        print("To stop: Ctrl+C, or move the pointer off the target.", flush=True)

    result = make_clicker(backend).run(plan)
    reason = {"finished": "Done", "failsafe": "Stopped by failsafe", "interrupt": "Interrupted"}
    print(f"{reason[result.stopped_by]}: {result.clicks} of {plan.expected_clicks} clicks.")
    return EXIT_CODES[result.stopped_by]
