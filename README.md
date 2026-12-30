# autoclicker-cli

[![CI](https://github.com/Vasilis414/autoclicker-cli/actions/workflows/ci.yml/badge.svg)](https://github.com/Vasilis414/autoclicker-cli/actions/workflows/ci.yml)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
<!-- Enable after the first PyPI release:
[![PyPI](https://img.shields.io/pypi/v/autoclicker-cli)](https://pypi.org/project/autoclicker-cli/)
-->

A small, predictable autoclicker for the command line. It clicks at a steady
interval, for a set number of clicks or a set time, and then stops.

Made for honest repetitive work: testing your own interfaces, clicking through
tedious dialogs, and helping people for whom repeated clicking is painful or
difficult.

```console
$ autoclicker --interval 500ms --count 20
20 left clicks at the pointer, every 0.5s, starting in 3s
To stop: Ctrl+C, or push the pointer into the top-left corner.
Done: 20 of 20 clicks.
```

## Features

- Left, right or middle button, at the pointer or at a fixed position
- Every run ends by itself, after a count or a duration
- Steady timing: small delays do not add up, and a stall is not followed by a burst
- Failsafe: move the mouse to stop
- `--dry-run` to check the settings first

## Install

Clicking needs [pynput](https://pypi.org/project/pynput/), which the `click`
extra installs. With [pipx](https://pipx.pypa.io/):

```sh
pipx install "autoclicker-cli[click] @ git+https://github.com/Vasilis414/autoclicker-cli"
```

Or with pip:

```sh
python -m pip install "autoclicker-cli[click] @ git+https://github.com/Vasilis414/autoclicker-cli"
```

Without the extra, only `--dry-run` works.

On Linux, pynput may need to compile its `evdev` dependency. If the installation
fails there, install a C compiler and the Linux headers first (on Debian and
Ubuntu: `sudo apt install build-essential python3-dev linux-libc-dev`).

## Usage

```sh
# 20 clicks, two per second, wherever the pointer is
autoclicker -i 500ms -n 20

# Right-click at a fixed position for one minute
autoclicker -i 2s -d 1m -b right -p 640,480

# Check the settings without clicking
autoclicker -i 250ms -d 30s --dry-run
```

| Option | Meaning |
| --- | --- |
| `-i`, `--interval TIME` | Time between clicks, at least `10ms` (required) |
| `-n`, `--count N` | Stop after N clicks |
| `-d`, `--duration TIME` | Stop after this much time |
| `-b`, `--button` | `left` (default), `right` or `middle` |
| `-p`, `--position X,Y` | Click here instead of at the pointer |
| `-s`, `--start-delay TIME` | Wait before the first click (default `3s`) |
| `--no-failsafe` | Do not stop when the pointer is moved away |
| `--dry-run` | Describe the run without clicking |

Give either `--count` or `--duration`. Times always need a unit: `250ms`,
`1.5s` or `2m`. For a screen left of the main one, write negative positions
with an equals sign: `--position=-800,40`.

## Stopping early

- Press **Ctrl+C** in the terminal, or
- push the pointer into the **top-left corner** of the main screen, or
- with `--position`, move the pointer **away from the target**.

The exit code is `0` when the run finished, `3` when the failsafe stopped it,
`130` after Ctrl+C, `1` if the mouse cannot be controlled, and `2` for wrong usage.

## System notes

- **macOS:** allow your terminal under System Settings → Privacy & Security →
  Accessibility, otherwise clicks are silently ignored.
- **Linux:** needs an X11 session. Under Wayland, pynput generally reaches only
  apps that run through XWayland.
- **Windows:** clicks do not reach programs running as administrator unless the
  terminal does too.

Please use it only where automated input is allowed. The timing is deliberately
regular, and features to disguise automation will not be added.

## Contributing

Contributions are welcome, see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE) © 2026 Vasilis Papaspyrou
