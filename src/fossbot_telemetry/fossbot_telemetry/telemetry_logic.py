"""Logika bufora telemetrii i przedziałów skupienia; bez ROS-a i GUI."""

from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    """Pojedyncza próbka telemetrii prędkości i stanu skupienia."""

    t: float
    linear_v: float
    angular_v: float
    focused: bool


class TelemetryBuffer:
    """Przesuwne okno czasowe próbek prędkości i skupienia operatora."""

    def __init__(self, window_sec: float = 30.0):
        self.window_sec = max(1.0, float(window_sec))
        self._samples: deque[Sample] = deque()

    def append(self, t: float, linear_v: float, angular_v: float, focused: bool) -> None:
        """Dodaj próbkę i usuń dane starsze niż okno czasowe."""
        self._samples.append(Sample(t, linear_v, angular_v, bool(focused)))
        cutoff = t - self.window_sec
        # Zostawiamy jedną próbkę tuż przed lewą krawędzią okna, żeby tło i wykres
        # ciągnęły się bez przerwy od samej krawędzi.
        while len(self._samples) >= 2 and self._samples[1].t < cutoff:
            self._samples.popleft()

    def window_bounds(self) -> tuple[float, float]:
        """Zwróć granice (x_min, x_max) widocznego okna czasu."""
        if not self._samples:
            return (0.0, self.window_sec)
        x_max = max(self.window_sec, self._samples[-1].t)
        x_min = max(0.0, x_max - self.window_sec)
        return (x_min, x_max)

    def series(self) -> tuple[list[float], list[float], list[float], list[bool]]:
        """Zwróć równoległe listy (times, linear_v, angular_v, focused)."""
        times = [s.t for s in self._samples]
        linear = [s.linear_v for s in self._samples]
        angular = [s.angular_v for s in self._samples]
        focused = [s.focused for s in self._samples]
        return times, linear, angular, focused

    def __len__(self) -> int:
        return len(self._samples)


def focus_segments(
    times: list[float],
    focused_flags: list[bool],
) -> list[tuple[float, float, bool]]:
    """Połącz kolejne próbki o tym samym stanie w ciągłe przedziały (start, end, state)."""
    if len(times) < 2:
        return []

    segments: list[tuple[float, float, bool]] = []
    seg_start = times[0]
    seg_state = bool(focused_flags[0])

    for t, flag in zip(times[1:], focused_flags[1:]):
        state = bool(flag)
        if state != seg_state:
            if t > seg_start:
                segments.append((seg_start, t, seg_state))
            seg_start = t
            seg_state = state

    if times[-1] > seg_start:
        segments.append((seg_start, times[-1], seg_state))

    return segments


def symmetric_limits(
    values: list[float],
    min_half_span: float,
    margin: float = 1.15,
) -> tuple[float, float]:
    """Policz symetryczne granice osi Y wokół zera z minimalnym zakresem."""
    peak = max((abs(v) for v in values), default=0.0)
    bound = max(min_half_span, peak * margin)
    return (-bound, bound)
