from rgbmatrix import graphics
from PIL import Image, ImageFilter

import time
from datetime import datetime

import screen

WEDDING_DATE = datetime(2027, 4, 17)  # counts down to midnight, local time
RINGS_PATH = "assets/wedding-rings.png"  # white ring outlines on black, cropped from ring-weddinga.jpg
RINGS_HEIGHT = 26  # pixels
RINGS_COLOR = (255, 190, 40)  # gold
LINE_THICKEN = 9  # px max-filter on the full-size art so outlines survive the downscale
GAP = 5  # pixels between the rings and the text

DAYS_FONT_PATH = "fonts/7x13B.bdf"
DAYS_COLOR = graphics.Color(255, 150, 190)  # blush pink
DAYS_BASELINE = 13
CLOCK_FONT_PATH = "fonts/6x10.bdf"
CLOCK_COLOR = graphics.Color(255, 190, 40)  # gold, matching the rings
CLOCK_BASELINE = 26
REFRESH = 0.25  # seconds; fast enough that the seconds tick on time


def _load_rings():
    art = Image.open(RINGS_PATH).convert("L").filter(ImageFilter.MaxFilter(LINE_THICKEN))
    width = round(art.width * RINGS_HEIGHT / art.height)
    mask = art.resize((width, RINGS_HEIGHT), Image.LANCZOS)
    # Push mid-grays up so the thin outlines read as solid lines on the panel.
    mask = mask.point(lambda v: min(255, v * 2))
    rings = Image.new("RGB", mask.size, (0, 0, 0))
    rings.paste(RINGS_COLOR, mask=mask)
    return rings


class WeddingCountdownDisplay:
    def __init__(self, matrix):
        self.matrix = matrix
        self.rings = _load_rings()

        self.days_font = graphics.Font()
        self.days_font.LoadFont(DAYS_FONT_PATH)
        self.clock_font = graphics.Font()
        self.clock_font.LoadFont(CLOCK_FONT_PATH)

    @staticmethod
    def _text_width(font, text):
        return sum(font.CharacterWidth(ord(char)) for char in text)

    @staticmethod
    def _countdown_text(now):
        remaining = int((WEDDING_DATE - now).total_seconds())
        if remaining <= 0:
            return "Married!", "Apr 17 2027"
        days, rest = divmod(remaining, 86400)
        hours, rest = divmod(rest, 3600)
        minutes, seconds = divmod(rest, 60)
        return f"{days} day{'s' if days != 1 else ''}", f"{hours:02}h {minutes:02}m {seconds:02}s"

    def draw(self, now):
        top, bottom = self._countdown_text(now)
        text_width = max(self._text_width(self.days_font, top), self._text_width(self.clock_font, bottom))
        x = (self.matrix.width - (self.rings.width + GAP + text_width)) // 2

        canvas = screen.back_buffer(self.matrix)
        canvas.Clear()
        canvas.SetImage(self.rings, x, (self.matrix.height - self.rings.height) // 2)
        x += self.rings.width + GAP

        top_x = x + (text_width - self._text_width(self.days_font, top)) // 2
        bottom_x = x + (text_width - self._text_width(self.clock_font, bottom)) // 2
        graphics.DrawText(canvas, self.days_font, top_x, DAYS_BASELINE, DAYS_COLOR, top)
        graphics.DrawText(canvas, self.clock_font, bottom_x, CLOCK_BASELINE, CLOCK_COLOR, bottom)
        screen.show(self.matrix)

    def run(self, duration=None):
        """Gold rings beside a live countdown to the wedding.

        Runs forever if duration is None, otherwise stops once duration
        seconds have elapsed.
        """
        deadline = time.monotonic() + duration if duration is not None else None
        while deadline is None or time.monotonic() < deadline:
            self.draw(datetime.now())
            time.sleep(REFRESH)
