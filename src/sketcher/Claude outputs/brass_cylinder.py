import matplotlib.pyplot as plt
from pyx import color
from sketcher import initiate_canvas, PathShape, show


def brass_shade(t):
    """Brass color at t = 0 (left edge) ... 1 (right edge)."""
    stops = [
        (0.00, (0.36, 0.25, 0.07)),  # dark edge
        (0.30, (0.80, 0.62, 0.25)),  # brass
        (0.42, (1.00, 0.93, 0.68)),  # highlight
        (0.58, (0.80, 0.62, 0.25)),  # brass
        (0.92, (0.32, 0.22, 0.06)),  # shadow
        (1.00, (0.45, 0.32, 0.11)),  # faint reflected light
    ]
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t <= t1:
            f = (t - t0) / (t1 - t0)
            return color.rgb(*(a + f * (b - a) for a, b in zip(c0, c1)))


def brass_rect(x, y, w, h, n=200):
    """Fill a rectangle with n thin vertical strips, then outline it."""
    for i in range(n):
        x0 = x + w * i / n
        # Each strip runs to the right edge, so the next one paints over it
        # and no hairline gaps show between strips.
        PathShape([(x0, y), (x + w, y), (x + w, y + h), (x0, y + h)],
                  closed=True, line_width=0,
                  fill_color=brass_shade((i + 0.5) / n)).draw()
    PathShape([(x, y), (x + w, y), (x + w, y + h), (x, y + h)],
              closed=True, line_width=0.35,
              line_color=color.rgb(0.25, 0.17, 0.04)).draw()


if __name__ == "__main__":
    initiate_canvas(dpi=300)
    brass_rect(0, 0, 40, 70)
    show()
    plt.savefig("brass_cylinder.png")
    plt.show()
