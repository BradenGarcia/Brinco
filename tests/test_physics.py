from brinco import config
from brinco.behavior.physics import Physics, Platform, Rect, nearest_area

SCREEN = Rect(0, 0, 1920, 1040)
WINDOW_SIZE = 95


def run_frames(physics, x, y, frames, areas=(SCREEN,), **kwargs):
    events = []
    for _ in range(frames):
        result = physics.step(Rect(round(x), round(y), WINDOW_SIZE, WINDOW_SIZE), list(areas), 0, **kwargs)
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
    assert x > 1000   # llegó cerca de la casita (derecha)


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


# --- Bugs de saltos corregidos en la v2.1 --------------------------------------
LEFT = Rect(-1920, 418, 1920, 1080)      # monitor horizontal más abajo (como el del dueño)
RIGHT = Rect(0, 0, 1080, 1920)           # monitor vertical principal


def test_no_teleport_between_misaligned_monitors():
    """Antes, al cruzar al otro monitor saltaba 400 px hacia arriba de golpe."""
    physics = Physics()
    x, y = 5, RIGHT.bottom - WINDOW_SIZE  # en el piso del monitor vertical (más bajo que el otro)
    physics.impulse(-30, 0)
    for _ in range(60):
        result = physics.step(Rect(round(x), round(y), WINDOW_SIZE, WINDOW_SIZE), [LEFT, RIGHT], 0)
        assert abs(result.y - y) < 60     # nunca un salto vertical instantáneo
        x, y = result.x, result.y
    assert x >= 0                         # el borde del otro monitor es una pared


def test_rescued_from_gap_between_monitors():
    x, y, _ = run_frames(Physics(), -500, 100, 1, areas=(LEFT, RIGHT))   # zona sin pantalla
    assert y >= LEFT.y


def test_lands_and_rests_on_window_platform():
    platform = Platform(300, 900, 800)
    physics = Physics()
    physics.vx = 0                        # cae derecho (con velocidad lateral se cae por el borde)
    x, y = 500, 300
    for _ in range(300):
        result = physics.step(Rect(round(x), round(y), WINDOW_SIZE, WINDOW_SIZE), [SCREEN], 0,
                              platforms=[platform], can_jump=False)
        x, y = result.x, result.y
    assert y + WINDOW_SIZE == platform.top
    assert result.on_platform


def test_passes_through_platform_from_below():
    platform = Platform(300, 900, 800)
    physics = Physics()
    physics.impulse(0, -30)
    result = physics.step(Rect(500, 820, WINDOW_SIZE, WINDOW_SIZE), [SCREEN], 0, platforms=[platform])
    assert result.y < 820


def test_stops_at_home_instead_of_hopping_forever():
    """Antes saltaba sin parar alrededor de la casita."""
    physics = Physics()
    home_x = SCREEN.right - config.HOME_INSET
    x, y = home_x - WINDOW_SIZE / 2 - 300, SCREEN.bottom - WINDOW_SIZE
    jumps_at_home = 0
    for frame in range(4000):
        result = physics.step(Rect(round(x), round(y), WINDOW_SIZE, WINDOW_SIZE), [SCREEN], 0, home_x=home_x)
        x, y = result.x, result.y
        if frame > 3000:
            jumps_at_home += "jump" in result.events
    assert abs(x + WINDOW_SIZE / 2 - home_x) <= Physics.HOME_TOLERANCE + 5
    assert jumps_at_home == 0


def test_no_jumps_while_chat_is_open():
    events = []
    physics = Physics()
    for _ in range(600):
        events += physics.step(Rect(500, SCREEN.bottom - WINDOW_SIZE, WINDOW_SIZE, WINDOW_SIZE), [SCREEN], 0,
                               can_jump=False).events
    assert "jump" not in events


def test_walks_off_window_edge_and_falls():
    platform = Platform(300, 600, 800)
    physics = Physics()
    physics.vx = 8
    x, y = 480, 800 - WINDOW_SIZE
    for _ in range(200):
        result = physics.step(Rect(round(x), round(y), WINDOW_SIZE, WINDOW_SIZE), [SCREEN], 0,
                              platforms=[platform], can_jump=False)
        x, y = result.x, result.y
    assert y == SCREEN.bottom - WINDOW_SIZE   # terminó en el piso de la pantalla
