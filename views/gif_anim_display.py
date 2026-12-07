from PIL import Image, ImageSequence

import time

SOCCER_GIF = "assets/soccer_nerd_dribble.gif"
SNOWMAN_GIF = "assets/snowman.gif"
DEFAULT_FRAME_DURATION = 0.1  # seconds; fallback for frames with no/zero duration


class GifAnimDisplay:
    def __init__(self, matrix, gif_path):
        self.matrix = matrix
        self.frames = self._load_frames(gif_path, matrix.width, matrix.height)
        # Seconds for one full pass through the animation.
        self.loop_seconds = sum(frame_duration for _, frame_duration in self.frames)
        # Created once: the library never frees canvases.
        self.canvas = matrix.CreateFrameCanvas()

    @staticmethod
    def _load_frames(gif_path, panel_width, panel_height):
        gif = Image.open(gif_path)

        scale = panel_height / gif.height
        frame_width = round(gif.width * scale)
        frame_height = round(gif.height * scale)
        x = (panel_width - frame_width) // 2
        y = (panel_height - frame_height) // 2

        frames = []
        for frame in ImageSequence.Iterator(gif):
            rgba = frame.convert("RGBA").resize((frame_width, frame_height), Image.LANCZOS)

            # Flatten onto black in case any frames do have transparency.
            canvas_frame = Image.new("RGB", (panel_width, panel_height), (0, 0, 0))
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
