from brinco import config
from brinco.behavior.physics import Physics, Rect, nearest_area

SCREEN = Rect(0, 0, 1920, 1040)
WINDOW_SIZE = 95


def run_frames(physics, x, y, frames, areas=(SCREEN,), **kwargs):
    events = []
    for _ in range(frames):
        result = physics.step(Rect(int(x), int(y), WINDOW_SIZE, WINDOW_SIZE), list(areas), 0, **kwargs)
        x, y = result.x, result.y
        events += result.events
    return x, y, events


def test_falls_and_stays_inside_screen():
    x, y, events = run_frames(Physics(), 500, 0, 600)
    assert 0 <= x <= SCREEN.right - WINDOW_SIZE
    assert 0 <= y <= SCREEN.bottom - WINDOW_SIZE
    assert "land" in events


def test_crouches_before_jumping():
    _, _, events = run_frames(Physics(), 500, SCREEN.bottom - WINDOW_SIZE, 1000)
    assert "crouch" in events and "jump" in events
    assert events.index("crouch") < events.index("jump")


def test_bounces_off_left_wall():
    physics = Physics()
    physics.impulse(-50, 0)
    x, _, _ = run_frames(physics, 10, 500, 5)
    assert x >= 0
    assert physics.vx >= 0


def test_impulse_is_clamped():
    physics = Physics()
    physics.impulse(9999, -9999)
    assert physics.vx == config.MAX_SPEED and physics.vy == -config.MAX_SPEED


def test_goes_home():
    physics = Physics()
    home_x = SCREEN.right - config.HOME_INSET
    x, _, _ = run_frames(physics, 200, SCREEN.bottom - WINDOW_SIZE, 3000, home_x=home_x)
    assert x > 200   # se movió hacia la casita (derecha)


def test_nearest_area_multi_monitor():
    left, right = Rect(0, 0, 1920, 1080), Rect(1920, 0, 1280, 720)
    assert nearest_area(2000, 100, [left, right]) == right
    assert nearest_area(2100, 750, [left, right]) == right   # justo debajo del monitor chico
    assert nearest_area(1950, 1000, [left, right]) == left   # más cerca del grande
    assert nearest_area(100, 100, [left, right]) == left


def test_follow_probability_stays_in_range():
    physics = Physics()
    for _ in range(500):
        physics.drift_follow_probability()
        assert config.FOLLOW_MIN <= physics.follow_probability <= config.FOLLOW_MAX
