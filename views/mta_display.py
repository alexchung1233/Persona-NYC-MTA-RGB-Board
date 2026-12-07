from rgbmatrix import graphics
from PIL import Image

import time
from datetime import datetime

import mta_api_lib as api
import route_constants
import screen

from .clock_display import ClockDisplay, load_theme
from .weather_display import WeatherDisplay
from .wedding_countdown_display import WeddingCountdownDisplay

FONT_PATH = "fonts/helvetica-9.bdf"
LOGO_SIZE = 9
DIRECTION_SLEEP = 3  # seconds each direction's trains are shown
CLOCK_DURATION = 3  # seconds the clock shows after each direction
WEATHER_DURATION = 3  # seconds the weather shows right after the clock
COUNTDOWN_DURATION = 3  # seconds the wedding countdown shows right after the weather
# Every cycle shows both: Flushing-bound (N), then Manhattan-bound (S).
DIRECTIONS = ("N", "S")
TRAINS_PER_DIRECTION = 2
ROW_BASELINES = (10, 22)

CORNER_TIME_FONT_PATH = "fonts/tom-thumb.bdf"  # tiny 4x6 font, below the second train row
CORNER_TIME_MARGIN = 1  # pixels from the bottom-right corner


class MtaDisplay:
    def __init__(self, matrix, route="7"):
        self.matrix = matrix
        self.route_config = route_constants.ROUTES[route]

        self.font = graphics.Font()
        self.font.LoadFont(FONT_PATH)

        self.logo = Image.open(self.route_config["logo"]).convert("RGB")
        self.logo = self.logo.resize((LOGO_SIZE, LOGO_SIZE), Image.LANCZOS)

        self.corner_font = graphics.Font()
        self.corner_font.LoadFont(CORNER_TIME_FONT_PATH)
        # Same color as the clock's minutes, so it follows the clock theme.
        self.corner_color = graphics.Color(*load_theme()["minute"])

        self.clock = ClockDisplay(matrix)
        self.weather = WeatherDisplay(matrix)
        self.countdown = WeddingCountdownDisplay(matrix)

    def draw_direction(self, train_data, direction):
        """Draw up to TRAINS_PER_DIRECTION trains for one direction. A direction
        with no upcoming trains still gets a screen, saying so."""
        canvas = screen.back_buffer(self.matrix)
        canvas.Clear()
        route_color = graphics.Color(*self.route_config["color"])
        white = graphics.Color(255, 255, 255)

        destination = self.route_config["uptown"] if direction == "N" else self.route_config["downtown"]
        trains = train_data.get(direction, [])[:TRAINS_PER_DIRECTION]

        if trains:
            for label, (y, train) in enumerate(zip(ROW_BASELINES, trains), start=1):
                self._draw_row(canvas, y, label, f"{train['minutes']} min", destination, route_color, white)
        else:
            self._draw_row(canvas, ROW_BASELINES[0], 1, "none", destination, route_color, white)

        self._draw_corner_time(canvas)
        screen.show(self.matrix)

    def _draw_corner_time(self, canvas):
        """Small current time, e.g. "11:14 PM", in the bottom-right corner."""
        text = datetime.now().strftime("%-I:%M %p")
        width = sum(self.corner_font.CharacterWidth(ord(char)) for char in text)
        x = self.matrix.width - CORNER_TIME_MARGIN - width
        y = self.matrix.height - CORNER_TIME_MARGIN - (self.corner_font.height - self.corner_font.baseline)
        graphics.DrawText(canvas, self.corner_font, x, y, self.corner_color, text)

    def _draw_row(self, canvas, y, label, when, destination, route_color, white):
        # Order: index, route logo, destination, time -- e.g. "1 (7) Hudson Yards  3 min"
        x = graphics.DrawText(canvas, self.font, 0, y, white, f"{label} ")

        canvas.SetImage(self.logo, x, y - LOGO_SIZE)
        x += LOGO_SIZE + 2

        x += graphics.DrawText(canvas, self.font, x, y, route_color, f"{destination} ")
        graphics.DrawText(canvas, self.font, x, y, white, when)

    def run(self, duration=None):
        """Cycle Flushing-bound then Manhattan-bound trains, each followed by
        the clock, the weather and the wedding countdown. Refetches trains
        once per full cycle.

        Runs forever if duration is None, otherwise stops once duration
        seconds have elapsed (mid-cycle if need be).
        """
        deadline = time.monotonic() + duration if duration is not None else None

        def time_up():
            return deadline is not None and time.monotonic() >= deadline

        while not time_up():
            train_data = api.get_next_trains(num=TRAINS_PER_DIRECTION)

            for direction in DIRECTIONS:
                if time_up():
                    return
                self.draw_direction(train_data, direction)
                time.sleep(DIRECTION_SLEEP)

                for display, seconds in (
                    (self.clock, CLOCK_DURATION),
                    (self.weather, WEATHER_DURATION),
                    (self.countdown, COUNTDOWN_DURATION),
                ):
                    if time_up():
                        return
                    display.run(duration=seconds)
