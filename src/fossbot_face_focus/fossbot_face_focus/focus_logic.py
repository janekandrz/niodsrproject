"""Ocena skupienia na podstawie wyniku modelu; bez ROS-a i bez kamery."""
from math import atan2, degrees

FOCUSED = 'focused'
AWAY = 'away'
NO_FACE = 'no_face'


def gaze_angles(matrix, eyes, eye_range):
    """
    Policz kierunek patrzenia (yaw, pitch) w stopniach.

    Kąt głowy i kąt oczu się sumują: głowa w bok z oczami na ekranie to nadal
    patrzenie na ekran. Yaw rośnie w prawo na obrazie z kamery, pitch w górę.
    matrix to macierz pozy twarzy, eyes to blendshape'y z modelu (0-1),
    a eye_range to kąt odpowiadający pełnemu wychyleniu oczu.
    """
    # Trzecia kolumna macierzy to kierunek, w którym zwrócona jest twarz.
    x, y, z = (matrix[row][2] for row in range(3))
    # Lewe oko osoby jest po prawej stronie obrazu.
    eye_x = (eyes['eyeLookOutLeft'] + eyes['eyeLookInRight']
             - eyes['eyeLookInLeft'] - eyes['eyeLookOutRight']) / 2
    eye_y = (eyes['eyeLookUpLeft'] + eyes['eyeLookUpRight']
             - eyes['eyeLookDownLeft'] - eyes['eyeLookDownRight']) / 2
    return (degrees(atan2(x, z)) + eye_x * eye_range,
            degrees(atan2(y, z)) + eye_y * eye_range)


def classify(gaze, center, limits):
    """Porównaj kierunek patrzenia ze środkiem ekranu; None to brak twarzy."""
    if gaze is None:
        return NO_FACE
    on_screen = all(abs(angle - middle) <= limit
                    for angle, middle, limit in zip(gaze, center, limits))
    return FOCUSED if on_screen else AWAY


class StateFilter:
    """Zmienia stan dopiero, gdy stary nie wystąpił ani razu przez hold s."""

    def __init__(self):
        self.state = NO_FACE
        self.last_seen = None

    def update(self, observed, now, hold):
        if self.last_seen is None or observed == self.state:
            self.last_seen = now
        if now - self.last_seen >= hold:
            self.state = observed
            self.last_seen = now
        return self.state
