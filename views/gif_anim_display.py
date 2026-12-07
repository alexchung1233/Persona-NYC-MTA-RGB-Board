from PIL import Image, ImageSequence

import time

SOCCER_GIF = "assets/soccer_nerd_dribble.gif"
SNOWMAN_GIF = "assets/snowman.gif"
SNOWMAN2_GIF = "assets/snowman-2.webp"
DEFAULT_FRAME_DURATION = 0.1  # seconds; fallback for frames with no/zero duration


class GifAnimDisplay:
    def __init__(self, matrix, gif_path, fill_sides=False):
        """fill_sides: instead of black bars beside a narrow animation, extend
        its background (sky at the top, ground at the bottom) to the panel edges."""
        self.matrix = matrix
        self.frames = self._load_frames(gif_path, matrix.width, matrix.height, fill_sides)
        # Seconds for one full pass through the animation.
        self.loop_seconds = sum(frame_duration for _, frame_duration in self.frames)
        # Created once: the library never frees canvases.
        self.canvas = matrix.CreateFrameCanvas()

    @staticmethod
    def _side_colors(frame):
        """Per-row (left, right) background colors for extending a scene.

        Each edge pixel is used if it matches the sky (top-left) or ground
        (bottom-left) color; anything else touching the edge, like a snowman's
        arm, falls back to the sky so it isn't smeared across the panel.
        """
        width, height = frame.size
        sky, ground = frame.getpixel((0, 0)), frame.getpixel((0, height - 1))

        def background(color):
            for candidate in (ground, sky):
                if sum(abs(a - b) for a, b in zip(color, candidate)) < 60:
                    return candidate
            return sky

        return [(background(frame.getpixel((0, y))), background(frame.getpixel((width - 1, y))))
                for y in range(height)]

    @classmethod
    def _load_frames(cls, gif_path, panel_width, panel_height, fill_sides=False):
        gif = Image.open(gif_path)

        scale = panel_height / gif.height
        frame_width = round(gif.width * scale)
        frame_height = round(gif.height * scale)
        x = (panel_width - frame_width) // 2
        y = (panel_height - frame_height) // 2

        frames = []
        background = None
        for frame in ImageSequence.Iterator(gif):
            rgba = frame.convert("RGBA").resize((frame_width, frame_height), Image.LANCZOS)

            # Flatten onto black in case any frames do have transparency.
            canvas_frame = Image.new("RGB", (panel_width, panel_height), (0, 0, 0))

            if fill_sides:
                # Built from the first frame only, so the sides stay still.
                if background is None:
                    flat = Image.new("RGB", rgba.size, (0, 0, 0))
                    flat.paste(rgba, mask=rgba.split()[3])
                    background = Image.new("RGB", (panel_width, panel_height), (0, 0, 0))
                    for row, (left, right) in enumerate(cls._side_colors(flat)):
                        background.paste(left, (0, y + row, x, y + row + 1))
                        background.paste(right, (x + frame_width, y + row, panel_width, y + row + 1))
                canvas_frame.paste(background)

            canvas_frame.paste(rgba, (x, y), mask=rgba.split()[3])

            duration = frame.info.get("duration", 0) / 1000
            frames.append((canvas_frame, duration or DEFAULT_FRAME_DURATION))

        return frames

    def run(self, duration=None):
        """Loop the animation, centered on the panel.

        Runs forever if duration is None, otherwise stops once duration
        seconds have elapsed (mid-loop if need be).
        """
        deadline = time.monotonic() + duration if duration is not None else None

        while deadline is None or time.monotonic() < deadline:
            for frame, frame_duration in self.frames:
                if deadline is not None and time.monotonic() >= deadline:
                    return

                self.canvas.SetImage(frame, 0, 0)
                self.canvas = self.matrix.SwapOnVSync(self.canvas)
                time.sleep(frame_duration)


def SoccerAnimDisplay(matrix):
    return GifAnimDisplay(matrix, SOCCER_GIF)


def SnowmanAnimDisplay(matrix):
    return GifAnimDisplay(matrix, SNOWMAN_GIF)


def SnowmanTwoAnimDisplay(matrix):
    return GifAnimDisplay(matrix, SNOWMAN2_GIF, fill_sides=True)
