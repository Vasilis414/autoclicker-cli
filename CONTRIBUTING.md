# Contributing to autoclicker-cli

Thanks for taking the time to help! Bug reports, questions, documentation fixes
and code are all welcome, and first-time contributors are too.

## Reporting a problem

Open an [issue](https://github.com/Vasilis414/autoclicker-cli/issues) with the command you ran, what you expected, what
happened instead, and your operating system and Python version.

## Working on the code

```sh
git clone https://github.com/Vasilis414/autoclicker-cli.git
cd autoclicker-cli
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
python -m pip install -e ".[test]"
python -m pytest
```

Tests use a fake mouse and a fake clock, so they never click anything and do not
need pynput or a display.

## Pull requests

- Keep each pull request to one topic, and add a test for changed behaviour.
- Stay compatible with Python 3.9 and avoid new required dependencies.
- For anything large, open an issue first so we can agree on the direction.

Especially useful: reports from different desktops, clearer messages, and accessibility improvements. Features meant to
hide automation or to gain an advantage in games are out of scope.
