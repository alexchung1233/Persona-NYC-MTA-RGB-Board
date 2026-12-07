"""One shared double buffer for every display.

Displays draw a full frame into back_buffer(matrix), then call show(matrix)
to swap it onto the panel at the next vsync. Nothing draws on the matrix
directly: the Python bindings' SetImage on an RGBMatrix casts it to a
FrameCanvas (undefined behavior), and mixing direct draws with swapped
canvases left stale frames (like the last snowman frame) on the panel.

There are exactly two buffers, so no two displays can hold the same one.
"""

_back = {}


def back_buffer(matrix):
    """The off-screen canvas to draw the next frame into."""
    key = id(matrix)
    if key not in _back:
        # Created once: the library never frees canvases.
        _back[key] = matrix.CreateFrameCanvas()
    return _back[key]


def show(matrix):
    """Put the back buffer on the panel; the old front becomes the new back."""
    key = id(matrix)
    _back[key] = matrix.SwapOnVSync(back_buffer(matrix))
