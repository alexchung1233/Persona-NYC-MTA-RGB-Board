from itertools import cycle

from matrix_factory import create_matrix
from views.mta_display import MtaDisplay
from views.knicks_display import KnicksDisplay
from views.gif_anim_display import SnowmanAnimDisplay
from views.ateez_display import AteezDisplay

MTA_DURATION = 5 * 60  # seconds of MTA train times between interludes
INTERLUDE_DURATION = 10  # minimum seconds each interlude plays (gifs always finish a full loop)
STARTUP_INTERLUDE_DURATION = 30  # the first interlude plays right at startup, for longer

matrix = create_matrix()
mta_display = MtaDisplay(matrix)

# Add more display classes here to rotate them in as interludes.
interludes = cycle([
    SnowmanAnimDisplay(matrix),  # first, so it plays at startup; swap back to SoccerAnimDisplay after the holidays
    KnicksDisplay(matrix),
    AteezDisplay(matrix),
])


def play_interlude(min_duration):
    interlude = next(interludes)
    interlude.run(duration=max(min_duration, getattr(interlude, "loop_seconds", 0)))


try:
    play_interlude(STARTUP_INTERLUDE_DURATION)
    while True:
        mta_display.run(duration=MTA_DURATION)
        play_interlude(INTERLUDE_DURATION)
except KeyboardInterrupt:
    matrix.Clear()
