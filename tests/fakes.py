class FakeTime:
    """A clock that only moves when something sleeps."""

    def __init__(self):
        self.now = 100.0

    def clock(self):
        return self.now

    def sleep(self, seconds):
        assert seconds > 0
        self.now += seconds


class FakeMouse:
    """Record clicks; ``on_click`` can simulate the user or a slow system."""

    def __init__(self, time, at=(500, 500), on_click=None):
        self.time = time
        self.at = at
        self.on_click = on_click
        self.clicks = []

    def position(self):
        return self.at

    def move(self, point):
        self.at = point

    def click(self, button):
        self.clicks.append((round(self.time.now - 100.0, 6), button, self.at))
        if self.on_click:
            self.on_click(self)

    @property
    def times(self):
        return [moment for moment, _, _ in self.clicks]
