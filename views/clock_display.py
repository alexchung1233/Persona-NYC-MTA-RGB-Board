from rgbmatrix import graphics
from PIL import Image, ImageSequence

import time
from datetime import datetime

import weather_api_lib as weather_api
from .weather_display import temp_color

# Seasonal looks for the clock. Switch THEME to change the logo, font and colors.
THEMES = {
    "knicks": {
        "logo": "assets/knicks-logo.png",
        "font": "fonts/nba-knicks-16.bdf",
        "hour": (245, 132, 38),
        "colon": (245, 132, 38),
        "minute": (245, 132, 38),
        "am_pm": (245, 132, 38),
    },
    "christmas": {
        "logo": "assets/santa.gif",
        "logo_scale": 0.1,  # santa.gif is pixel art drawn on a 10x10 grid
        "font": "fonts/emilys-candy-18.bdf",
        "hour": (220, 20, 30),     # Santa red
        "colon": (255, 255, 255),  # snow white
        "minute": (20, 170, 60),   # tree green
        "am_pm": (255, 190, 40),   # star gold
    },
}
THEME = THEMES["christmas"]

LOGO_GAP = 4  # pixels between the logo and the time
REFRESH = 1  # seconds between redraws when the logo isn't animated
DEFAULT_FRAME_DURATION = 0.1  # seconds; fallback for gif frames with no/zero duration

TEMP_FONT_PATH = "fonts/tom-thumb.bdf"  # tiny 4x6 font for the corner temp
TEMP_MARGIN = 1  # pixels from the bottom-right corner

# The colon is hand-drawn as two dots (the Knicks font has no colon glyph).
COLON_DOT_SIZE = 2
COLON_PADDING = 1  # pixels on each side of the dots


def _glyph_ink_rows(bdf_path, chars):
    """Return (top, bottom) of the inked rows of chars, relative to the
    baseline (positive is up). Used to center fonts whose digits aren't all
    the same height, like old-style figures."""
    wanted = {ord(c) for c in chars}
    top, bottom = None, None
    encoding = None
    with open(bdf_path, encoding="latin-1") as f:
        for line in f:
            if line.startswith("ENCODING"):
                encoding = int(line.split()[1])
            elif line.startswith("BBX") and encoding in wanted:
                _, height, _, y_offset = map(int, line.split()[1:5])
                top = max(top, y_offset + height) if top is not None else y_offset + height
                bottom = min(bottom, y_offset) if bottom is not None else y_offset
    return top, bottom


def _load_logo_frames(path, height, scale=None):
    """Load a (possibly animated) logo as a list of (RGB image, seconds).

    Transparency is flattened onto black so it renders cleanly on the panel.
    Frames are cropped to the union of their visible pixels so the logo uses
    the panel's full height. If scale is given, frames are resized by exactly
    that factor (keeps pixel art crisp) instead of being fitted to height.
    """
    image = Image.open(path)
    frames = [frame.convert("RGBA") for frame in ImageSequence.Iterator(image)]
    durations = [frame.info.get("duration", 0) / 1000 for frame in ImageSequence.Iterator(image)]

    boxes = [frame.split()[3].getbbox() for frame in frames]
    boxes = [box for box in boxes if box] or [(0, 0, image.width, image.height)]
    crop = (min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes))

    crop_width, crop_height = crop[2] - crop[0], crop[3] - crop[1]
    if scale is None:
        scale = height / crop_height
    size = (round(crop_width * scale), round(crop_height * scale))
    resample = Image.BOX if scale < 1 else Image.NEAREST

    result = []
    for frame, duration in zip(frames, durations):
        frame = frame.crop(crop).resize(size, resample)
        flat = Image.new("RGB", size, (0, 0, 0))
        flat.paste(frame, mask=frame.split()[3])
        result.append((flat, duration or DEFAULT_FRAME_DURATION))
    return result


class ClockDisplay:
    def __init__(self, matrix, theme=THEME):
        self.matrix = matrix
        self.colors = {key: graphics.Color(*theme[key]) for key in ("hour", "colon", "minute", "am_pm")}

        self.font = graphics.Font()
        self.font.LoadFont(theme["font"])

        self.logo_frames = _load_logo_frames(theme["logo"], matrix.height, theme.get("logo_scale"))
        self.logo_width, self.logo_height = self.logo_frames[0][0].size
        self.logo_y = (matrix.height - self.logo_height) // 2

        # Center the digits' actual ink vertically, and span the colon across it.
        ink_top, ink_bottom = _glyph_ink_rows(theme["font"], "0123456789")
        self.text_y = (matrix.height + ink_top + ink_bottom) // 2
        self.colon_top = self.text_y - ink_top + round((ink_top - ink_bottom) * 0.28)
        self.colon_bottom = self.text_y - ink_top + round((ink_top - ink_bottom) * 0.72) - COLON_DOT_SIZE + 1

        self.temp_font = graphics.Font()
        self.temp_font.LoadFont(TEMP_FONT_PATH)

        # Off-screen buffer for flicker-free redraws. Created once: the library
        # never frees canvases, and the clock runs every few seconds.
        self.canvas = matrix.CreateFrameCanvas()

    def _text_width(self, text, font=None):
        font = font or self.font
        return sum(font.CharacterWidth(ord(char)) for char in text)

    def _draw_temp(self, canvas):
        """Tiny color-coded current temp in the bottom-right corner, if known."""
        weather = weather_api.get_weather()
        if weather is None:
            return

        text = f"{weather['current']}°"
        x = self.matrix.width - TEMP_MARGIN - self._text_width(text, self.temp_font)
        y = self.matrix.height - TEMP_MARGIN - (self.temp_font.height - self.temp_font.baseline)
        graphics.DrawText(canvas, self.temp_font, x, y, temp_color(weather["current"]), text)

    def _draw_colon(self, canvas, x, color):
        for dy in range(COLON_DOT_SIZE):
            for dx in range(COLON_DOT_SIZE):
                canvas.SetPixel(x + COLON_PADDING + dx, self.colon_top + dy, color.red, color.green, color.blue)
                canvas.SetPixel(x + COLON_PADDING + dx, self.colon_bottom + dy, color.red, color.green, color.blue)

        return COLON_PADDING + COLON_DOT_SIZE + COLON_PADDING

    def _draw(self, canvas, logo):
        now = datetime.now()
        hour = now.strftime("%-I")
        minute = now.strftime("%M")
        am_pm = f" {now.strftime('%p')}"

        colon_width = COLON_PADDING + COLON_DOT_SIZE + COLON_PADDING
        time_width = self._text_width(hour) + colon_width + self._text_width(minute) + self._text_width(am_pm)
        x = (self.matrix.width - (self.logo_width + LOGO_GAP + time_width)) // 2

        canvas.Clear()
        canvas.SetImage(logo, x, self.logo_y)
        x += self.logo_width + LOGO_GAP

        x += graphics.DrawText(canvas, self.font, x, self.text_y, self.colors["hour"], hour)
        x += self._draw_colon(canvas, x, self.colors["colon"])
        x += graphics.DrawText(canvas, self.font, x, self.text_y, self.colors["minute"], minute)
        graphics.DrawText(canvas, self.font, x, self.text_y, self.colors["am_pm"], am_pm)
        self._draw_temp(canvas)

    def run(self, duration=None):
        """Show the (animated) logo and current time, centered on the panel.

        Runs forever if duration is None, otherwise stops once duration
        seconds have elapsed.
        """
        deadline = time.monotonic() + duration if duration is not None else None
        animated = len(self.logo_frames) > 1
        frame_index = 0

        while deadline is None or time.monotonic() < deadline:
            logo, frame_duration = self.logo_frames[frame_index]
            self._draw(self.canvas, logo)
            self.canvas = self.matrix.SwapOnVSync(self.canvas)

            frame_index = (frame_index + 1) % len(self.logo_frames)
            time.sleep(frame_duration if animated else REFRESH)
