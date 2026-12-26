from math import cos, radians, sin

from fossbot_face_focus.focus_logic import (
    AWAY, classify, FOCUSED, gaze_angles, NO_FACE, StateFilter)
import pytest

NO_EYES = {f'eyeLook{way}{side}': 0.0
           for way in ('In', 'Out', 'Up', 'Down') for side in ('Left', 'Right')}
EYES_RIGHT = {**NO_EYES, 'eyeLookOutLeft': 1.0, 'eyeLookInRight': 1.0}
EYES_LEFT = {**NO_EYES, 'eyeLookInLeft': 1.0, 'eyeLookOutRight': 1.0}
EYES_DOWN = {**NO_EYES, 'eyeLookDownLeft': 1.0, 'eyeLookDownRight': 1.0}
LIMITS = (20.0, 15.0)


def head(yaw):
    c, s = cos(radians(yaw)), sin(radians(yaw))
    return [[c, 0, s], [0, 1, 0], [-s, 0, c]]


@pytest.mark.parametrize('yaw, eyes, expected', [
    (0, NO_EYES, (0, 0)),
    (40, NO_EYES, (40, 0)),
    (0, EYES_RIGHT, (30, 0)),
    (0, EYES_LEFT, (-30, 0)),
    (0, EYES_DOWN, (0, -30)),
    (30, EYES_LEFT, (0, 0)),  # głowa w bok, oczy wracają na ekran
])
def test_gaze_angles(yaw, eyes, expected):
    assert gaze_angles(head(yaw), eyes, 30.0) == pytest.approx(expected)


@pytest.mark.parametrize('gaze, expected', [
    (None, NO_FACE),
    ((0, -10), FOCUSED),
    ((19, -10), FOCUSED),
    ((-25, -10), AWAY),
    ((0, 10), AWAY),
])
def test_classify(gaze, expected):
    assert classify(gaze, (0, -10), LIMITS) == expected


def run(samples, hold=0.5):
    state_filter = StateFilter()
    return [state_filter.update(state, now, hold) for state, now in samples]


def test_filter_ignores_blink():
    states = run([(FOCUSED, 0.0), (FOCUSED, 0.6),
                  (AWAY, 0.7), (AWAY, 0.9), (FOCUSED, 1.0), (AWAY, 1.3)])
    assert states == [NO_FACE] + [FOCUSED] * 5


def test_filter_leaves_focused_when_away_and_no_face_alternate():
    states = run([(FOCUSED, 0.0), (FOCUSED, 0.6), (AWAY, 0.8),
                  (NO_FACE, 1.0), (AWAY, 1.2)])
    assert states[-1] == AWAY
