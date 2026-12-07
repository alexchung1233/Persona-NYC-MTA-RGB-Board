from matrix_factory import create_matrix
from views.gif_anim_display import SnowmanAnimDisplay

matrix = create_matrix()
display = SnowmanAnimDisplay(matrix)

try:
    display.run()
except KeyboardInterrupt:
    matrix.Clear()
