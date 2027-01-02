from fossbot_telemetry.telemetry_logic import (
    focus_segments, symmetric_limits, TelemetryBuffer)
import pytest


def test_focus_segments_merges_contiguous_states():
    times = [0.0, 1.0, 2.0, 3.0, 4.0, 5.0]
    flags = [False, False, True, True, False, False]
    assert focus_segments(times, flags) == [
        (0.0, 2.0, False),
        (2.0, 4.0, True),
        (4.0, 5.0, False),
    ]


def test_focus_segments_empty_and_single():
    assert focus_segments([], []) == []
    assert focus_segments([1.0], [True]) == []


def test_focus_segments_constant_state():
    assert focus_segments([1.0, 2.0, 3.5], [True, True, True]) == [
        (1.0, 3.5, True),
    ]


def test_buffer_trims_old_samples_keeping_left_anchor():
    buf = TelemetryBuffer(window_sec=10.0)
    for sec in range(0, 16):
        buf.append(float(sec), 0.2, 0.0, sec >= 10)

    times, _, _, _ = buf.series()
    assert times[0] == 4.0
    assert times[-1] == 15.0
    assert buf.window_bounds() == (5.0, 15.0)


def test_buffer_window_bounds_initial():
    buf = TelemetryBuffer(window_sec=20.0)
    assert buf.window_bounds() == (0.0, 20.0)
    buf.append(3.0, 0.1, -0.2, True)
    assert buf.window_bounds() == (0.0, 20.0)


def test_symmetric_limits():
    assert symmetric_limits([], 0.35) == (-0.35, 0.35)
    assert symmetric_limits([0.1, -0.2], 0.35) == (-0.35, 0.35)
    low, high = symmetric_limits([0.1, -1.0], 0.35, margin=1.2)
    assert (low, high) == pytest.approx((-1.2, 1.2))
