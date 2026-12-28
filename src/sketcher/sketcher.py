import os
import math
import tempfile
from copy import copy, deepcopy
import matplotlib.pyplot as plt
from PIL import Image

from pyx import canvas, path, style, text, unit, color, trafo

try:
    from .latex_setup import require_latex, install_latex
except ImportError:  # sketcher.py is run directly, not as part of the package
    from latex_setup import require_latex, install_latex

# ------------------------------------------------------------
# Size Mapping for PyX Text Sizes (-4 to 5)
# ------------------------------------------------------------

SIZE_MAP = {
    -4: text.size.tiny,
    -3: text.size.scriptsize,
    -2: text.size.footnotesize,
    -1: text.size.small,
     0: text.size.normalsize,
     1: text.size.large,
     2: text.size.Large,
     3: text.size.LARGE,
     4: text.size.huge,
     5: text.size.Huge,
}

# ------------------------------------------------------------
# Point Transformations & Geometry Utilities
# ------------------------------------------------------------

def transform_point(pt, shift=(0, 0), scale=(1, 1), angle=0, pivot=(0, 0)):
    """Transforms a point by scaling, rotating, and translating."""
    x, y = pt
    sx, sy = (scale, scale) if isinstance(scale, (int, float)) else scale
    px, py = pivot

    x = px + (x - px) * sx
    y = py + (y - py) * sy

    if angle != 0:
        rad = math.radians(angle)
        cos_a, sin_a = math.cos(rad), math.sin(rad)
        dx, dy = x - px, y - py
        x = px + dx * cos_a - dy * sin_a
        y = py + dx * sin_a + dy * cos_a

    return (x + shift[0], y + shift[1])


def reflect_point(pt, line_p1, line_p2):
    """Reflects a point across a 2D line defined by two points line_p1 and line_p2."""
    x, y = pt
    x1, y1 = line_p1
    x2, y2 = line_p2

    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy

    if l2 < 1e-12:
        return (x, y)

    t = ((x - x1) * dx + (y - y1) * dy) / l2
    proj_x = x1 + t * dx
    proj_y = y1 + t * dy

    return (2.0 * proj_x - x, 2.0 * proj_y - y)


def reflect_points(points, line_p1, line_p2, reverse=True):
    """Reflects a list of points across a line.

    If reverse=True, returns points in reverse order for continuous path building.
    """
    reflected = [reflect_point(p, line_p1, line_p2) for p in points]
    return reflected[::-1] if reverse else reflected


def make_symmetric_points(points, line_p1, line_p2, close=False, tol=1e-4):
    """Combines points with their reflection across line_p1 -> line_p2.

    Strips duplicate connection points on the axis automatically.
    """
    if not points:
        return []

    reflected = reflect_points(points, line_p1, line_p2, reverse=True)
    res = list(points)

    # Check for duplicate point at the junction
    if res and reflected:
        end_pt = res[-1]
        start_ref = reflected[0]
        if math.hypot(end_pt[0] - start_ref[0], end_pt[1] - start_ref[1]) < tol:
            res.extend(reflected[1:])
        else:
            res.extend(reflected)

    # Check for duplicate point when closing shape
    if close and len(res) > 2:
        start_pt = res[0]
        last_pt = res[-1]
        if math.hypot(start_pt[0] - last_pt[0], start_pt[1] - last_pt[1]) < tol:
            res.pop()

    return res


# ------------------------------------------------------------
# Canvas & Management
# ------------------------------------------------------------

_GLOBAL_CANVAS = None
_CANVAS_DPI = 150
_REGISTERED_SHAPES = []


def initiate_canvas(packages=None, preamble=None, dpi=150):
    """Initializes global PyX canvas with LaTeX support.

    dpi: resolution (dots per inch) used by show(). PDF output is vector
    graphics, so it is not affected.
    """
    global _GLOBAL_CANVAS, _CANVAS_DPI, _REGISTERED_SHAPES
    if dpi <= 0:
        raise ValueError("dpi must be positive")
    install_latex()
    _CANVAS_DPI = dpi
    _GLOBAL_CANVAS = canvas.canvas()
    unit.set(uscale=1.0, defaultunit="mm")

    text.set(engine=text.LatexEngine)

    preamble_lines = []
    default_packages = ["amsmath"]

    if packages is not None:
        for pkg in packages:
            if pkg not in default_packages:
                default_packages.append(pkg)

    for pkg in default_packages:
        preamble_lines.append(rf"\usepackage{{{pkg}}}")

    if preamble:
        preamble_lines.append(preamble)

    if preamble_lines:
        text.preamble("\n".join(preamble_lines))

    _REGISTERED_SHAPES = []
    return _GLOBAL_CANVAS


def get_canvas():
    global _GLOBAL_CANVAS
    if _GLOBAL_CANVAS is None:
        initiate_canvas()
    return _GLOBAL_CANVAS


def write_pdf(filename="output"):
    c = get_canvas()
    c.writePDFfile(filename)


def show(filename=None, c=None, dpi=None):
    """Renders a PDF file to a Matplotlib window for inline inspection.

    dpi: overrides the resolution set in initiate_canvas() for this call.
    """
    if dpi is None:
        dpi = _CANVAS_DPI
    target_canvas = c if c is not None else get_canvas()

    is_temp = False
    if filename is not None:
        pdf_path = filename if filename.lower().endswith(".pdf") else f"{filename}.pdf"
    else:
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp_file:
            pdf_path = tmp_file.name
        target_canvas.writePDFfile(pdf_path)
        is_temp = True

    img = None

    try:
        try:
            import pymupdf
            doc = pymupdf.open(pdf_path)
        except ImportError:
            import fitz
            doc = fitz.open(pdf_path)

        pix = doc[0].get_pixmap(dpi=dpi)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        doc.close()
    except Exception:
        pass

    if img is None:
        try:
            from pdf2image import convert_from_path
            imgs = convert_from_path(pdf_path, dpi=dpi)
            if imgs:
                img = imgs[0]
        except Exception:
            pass

    if img is None:
        try:
            import pypdfium2
            pdf = pypdfium2.PdfDocument(pdf_path)
            rendered = pdf.render(pypdfium2.PdfBitmap.to_pil, page_indices=[0], scale=dpi / 72)
            img = list(rendered)[0]
            pdf.close()
        except Exception:
            pass

    if is_temp and os.path.exists(pdf_path):
        try:
            os.remove(pdf_path)
        except OSError:
            pass

    if img is not None:
        # Size the figure so each image pixel maps to one figure pixel;
        # a fixed figure size would downsample high-dpi renders.
        fig = plt.figure(figsize=(img.width / dpi, img.height / dpi), dpi=dpi)
        ax = fig.add_axes([0, 0, 1, 1])
        ax.imshow(img)
        ax.axis("off")
        # plt.show()
    else:
        print("Install `pymupdf` (`pip install pymupdf`) for inline rendering.")

def close(*args, **kwargs):
    plt.close(*args, **kwargs)


def zoom_inset(center, radius, position, zoom, line_width=0.35, line_color=color.rgb.black):
    """Magnifies the circle at `center` and shows it at `position`.

    Call it last: it shows what has been drawn so far. Lines and text inside the
    circle are magnified too. Each call stores the picture again, so the PDF grows.
    """
    c = get_canvas()
    picture = canvas.canvas()
    picture.items = list(c.items)  # everything drawn up to now

    (x0, y0), (x1, y1) = center, position
    big = radius * zoom
    ink = [style.linewidth(line_width), line_color]

    # Mark the source and connect it to the inset with two tangent lines
    c.stroke(path.circle(x0, y0, radius), ink)
    distance = math.hypot(x1 - x0, y1 - y0)
    if distance > abs(big - radius):
        direction = math.atan2(y1 - y0, x1 - x0)
        spread = math.acos((radius - big) / distance)
        for a in (direction + spread, direction - spread):
            ux, uy = math.cos(a), math.sin(a)
            c.stroke(path.line(x0 + radius * ux, y0 + radius * uy,
                               x1 + big * ux, y1 + big * uy), ink)

    # Draw the picture again, enlarged and clipped to a circle
    lens = path.circle(x1, y1, big)
    inset = canvas.canvas([canvas.clip(lens)])
    inset.fill(lens, [color.rgb.white])
    inset.insert(picture, [trafo.translate(-x0, -y0).scaled(zoom).translated(x1, y1)])
    c.insert(inset)
    c.stroke(lens, ink)


# ------------------------------------------------------------
# Gradients
# ------------------------------------------------------------

def _rgb(c):
    """Returns any PyX color as an (r, g, b) tuple."""
    c = c.rgb()
    return (c.r, c.g, c.b)


def mix_colors(c0, c1, f):
    """Blends two PyX colors: f = 0 gives c0, f = 1 gives c1."""
    return color.rgb(*(a + f * (b - a) for a, b in zip(_rgb(c0), _rgb(c1))))


class Gradient:
    """Linear gradient, usable as the fill_color of PathShape and EllipticArc.

    stops: colors spaced evenly, or (position, color) pairs with positions from 0 to 1.
    angle: direction of the color change in degrees (0 = left to right, 90 = bottom to top).
    steps: number of flat strips used to draw the gradient.

    The gradient spans the shape it fills, and follows it when it is transformed.
    """

    def __init__(self, stops, angle=0.0, steps=128):
        stops = list(stops)
        if len(stops) < 2:
            raise ValueError("a gradient needs at least two stops")
        if not isinstance(stops[0], (tuple, list)):
            stops = [(i / (len(stops) - 1), c) for i, c in enumerate(stops)]
        self.stops = sorted(stops, key=lambda stop: stop[0])
        self.angle = float(angle)
        self.steps = max(2, int(steps))

    @classmethod
    def cylinder(cls, base_color, angle=0.0, highlight=0.42, shine=0.75, steps=128):
        """Shades a flat shape like a polished cylinder.

        highlight: position of the bright band, strictly between 0 and 1.
        shine: brightness of the band (0 = matte, 1 = white).
        """
        if not 0 < highlight < 1:
            raise ValueError("highlight must be between 0 and 1")
        black, white = color.rgb.black, color.rgb.white
        left, right = highlight, 1.0 - highlight
        return cls(
            [
                (0.0, mix_colors(base_color, black, 0.58)),
                (highlight - 0.29 * left, base_color),
                (highlight, mix_colors(base_color, white, shine)),
                (highlight + 0.28 * right, base_color),
                (highlight + 0.86 * right, mix_colors(base_color, black, 0.62)),
                (1.0, mix_colors(base_color, black, 0.45)),
            ],
            angle=angle,
            steps=steps,
        )

    def color_at(self, t):
        if t <= self.stops[0][0]:
            return self.stops[0][1]
        for (t0, c0), (t1, c1) in zip(self.stops, self.stops[1:]):
            if t <= t1:
                return mix_colors(c0, c1, (t - t0) / (t1 - t0))
        return self.stops[-1][1]

    def frame_for(self, points):
        """Returns (start, end, side): the gradient runs from start to end,
        and its color is constant along the direction start -> side."""
        a = math.radians(self.angle)
        ux, uy = math.cos(a), math.sin(a)
        along = [x * ux + y * uy for x, y in points]
        across = [y * ux - x * uy for x, y in points]
        s0, s1, v = min(along), max(along), min(across)
        start = (s0 * ux - v * uy, s0 * uy + v * ux)
        end = (s1 * ux - v * uy, s1 * uy + v * ux)
        return (start, end, (start[0] - uy, start[1] + ux))

    def fill(self, c, p, points, frame):
        """Fills the PyX path p (with outline points `points`) on canvas c."""
        (x0, y0), (x1, y1), (x2, y2) = frame
        ax, ay, bx, by = x1 - x0, y1 - y0, x2 - x0, y2 - y0
        det = ax * by - ay * bx
        if abs(det) < 1e-12:
            c.fill(p, [self.color_at(0.5)])
            return

        # Extent of the shape across the gradient, with a small margin
        across = [(ax * (y - y0) - ay * (x - x0)) / det for x, y in points]
        margin = 0.01 * (max(across) - min(across)) + 1e-6
        v0, v1 = min(across) - margin, max(across) + margin

        def corner(t, v):
            return (x0 + t * ax + v * bx, y0 + t * ay + v * by)

        clipped = canvas.canvas([canvas.clip(p)])
        for i in range(self.steps):
            # Every strip reaches the far end and is painted over by the next
            # one, so no hairline gaps show between them.
            t = i / self.steps if i > 0 else -0.01
            strip = path.path(
                path.moveto(*corner(t, v0)),
                path.lineto(*corner(1.01, v0)),
                path.lineto(*corner(1.01, v1)),
                path.lineto(*corner(t, v1)),
                path.closepath(),
            )
            clipped.fill(strip, [self.color_at((i + 0.5) / self.steps)])
        c.insert(clipped)


# ------------------------------------------------------------
# Base Shapes & Path Operations
# ------------------------------------------------------------

class BaseShape:
    def __init__(self, points=None, line_width=0.35, line_color=color.rgb.black, fill_color=None):
        self.points = list(points) if points is not None else []
        self.line_width = line_width
        self.line_color = line_color
        self.fill_color = fill_color

    @property
    def fill_color(self):
        """A PyX color, a Gradient, or None."""
        return self._fill_color

    @fill_color.setter
    def fill_color(self, value):
        self._fill_color = value
        self._gradient_frame = None  # set once the shape is transformed

    def _get_gradient_frame(self):
        if self._gradient_frame is None and isinstance(self._fill_color, Gradient) and self.points:
            return self._fill_color.frame_for(self.points)
        return self._gradient_frame

    def _fill_path(self, c, p):
        if isinstance(self.fill_color, Gradient):
            self.fill_color.fill(c, p, self.points, self._get_gradient_frame())
        elif self.fill_color is not None:
            c.fill(p, [self.fill_color])

    def draw(self, c=None):
        target_canvas = c if c is not None else get_canvas()
        if c is None and self not in _REGISTERED_SHAPES:
            _REGISTERED_SHAPES.append(self)
        self._render(target_canvas)

    def _render(self, c):
        raise NotImplementedError

    def _transform(self, shift=(0, 0), scale=(1, 1), angle=0, pivot=(0, 0)):
        frame = self._get_gradient_frame()
        if frame is not None:
            self._gradient_frame = tuple(
                transform_point(pt, shift=shift, scale=scale, angle=angle, pivot=pivot)
                for pt in frame
            )
        self.points = [
            transform_point(pt, shift=shift, scale=scale, angle=angle, pivot=pivot)
            for pt in self.points
        ]
        return self

    def translate(self, dx, dy):
        return self._transform(shift=(dx, dy))

    def rotate(self, angle, pivot=(0, 0)):
        return self._transform(angle=angle, pivot=pivot)

    def scale(self, scale_factor, pivot=(0, 0)):
        return self._transform(scale=scale_factor, pivot=pivot)

    def reflect(self, line_p1, line_p2):
        frame = self._get_gradient_frame()
        if frame is not None:
            self._gradient_frame = tuple(reflect_point(pt, line_p1, line_p2) for pt in frame)
        self.points = [reflect_point(pt, line_p1, line_p2) for pt in self.points]
        return self

    def get_bounding_box(self):
        if not self.points:
            return None
        xs = [p[0] for p in self.points]
        ys = [p[1] for p in self.points]
        return (min(xs), min(ys), max(xs), max(ys))
    
    def copy(self):
        return deepcopy(self)


class PathShape(BaseShape):
    def __init__(self, points, closed=False, dashed=False, **kwargs):
        super().__init__(points=points, **kwargs)
        self.closed = closed
        self.dashed = dashed

    def _build_pyx_path(self):
        if len(self.points) < 2:
            return None
        cmds = [path.moveto(*self.points[0])]
        for pt in self.points[1:]:
            cmds.append(path.lineto(*pt))
        if self.closed:
            cmds.append(path.closepath())
        return path.path(*cmds)

    def _render(self, c):
        p = self._build_pyx_path()
        if p is None:
            return

        self._fill_path(c, p)

        if self.line_color is not None and self.line_width > 0:
            stroke_attrs = [style.linewidth(self.line_width), self.line_color, style.linecap.round]
            if self.dashed:
                stroke_attrs.append(style.linestyle.dashed)
            c.stroke(p, stroke_attrs)


class EllipticArc(BaseShape):
    """Draws full ellipses or parametric elliptic arcs with optional rotation and closure."""

    def __init__(
        self,
        center,
        rx,
        ry,
        start_angle=0.0,
        end_angle=360.0,
        tilt_angle=0.0,
        closed=False,
        dashed=False,
        num_samples=100,
        **kwargs
    ):
        super().__init__(points=[center], **kwargs)
        self.center = center
        self.rx = float(rx)
        self.ry = float(ry)
        self.start_angle = float(start_angle)
        self.end_angle = float(end_angle)
        self.tilt_angle = float(tilt_angle)
        self.closed = closed
        self.dashed = dashed
        self.num_samples = max(8, int(num_samples))

        self.curve_points = self._generate_arc_points()
        self.points.extend(self.curve_points)

    def _generate_arc_points(self):
        cx, cy = self.center
        pts = []

        # Ensure sweep direction is preserved
        sweep = self.end_angle - self.start_angle
        if abs(sweep) >= 360.0:
            sweep = 360.0 if sweep > 0 else -360.0

        rad_tilt = math.radians(self.tilt_angle)
        cos_t, sin_t = math.cos(rad_tilt), math.sin(rad_tilt)

        for i in range(self.num_samples + 1):
            t = math.radians(self.start_angle + (i / self.num_samples) * sweep)
            x_local = self.rx * math.cos(t)
            y_local = self.ry * math.sin(t)

            x_rot = x_local * cos_t - y_local * sin_t
            y_rot = x_local * sin_t + y_local * cos_t

            pts.append((cx + x_rot, cy + y_rot))

        return pts

    def _transform(self, shift=(0, 0), scale=(1, 1), angle=0, pivot=(0, 0)):
        super()._transform(shift=shift, scale=scale, angle=angle, pivot=pivot)
        self.center = transform_point(self.center, shift=shift, scale=scale, angle=angle, pivot=pivot)

        sx, sy = (scale, scale) if isinstance(scale, (int, float)) else scale
        self.rx *= sx
        self.ry *= sy
        self.tilt_angle += angle

        self.curve_points = self._generate_arc_points()
        return self

    def _render(self, c):
        if len(self.curve_points) < 2:
            return

        cmds = [path.moveto(*self.curve_points[0])]
        for pt in self.curve_points[1:]:
            cmds.append(path.lineto(*pt))

        if self.closed:
            cmds.append(path.closepath())

        p = path.path(*cmds)

        self._fill_path(c, p)

        if self.line_color is not None and self.line_width > 0:
            stroke_attrs = [style.linewidth(self.line_width), self.line_color, style.linecap.round]
            if self.dashed:
                stroke_attrs.append(style.linestyle.dashed)
            c.stroke(p, stroke_attrs)


# ------------------------------------------------------------
# Eraser / Masking Tools
# ------------------------------------------------------------

class EraserLine(BaseShape):
    """Erases/masks underlying drawings along a line path."""

    def __init__(self, p0, p1, width=3.0, erase_color=color.rgb.white, **kwargs):
        super().__init__(points=[p0, p1], line_width=width, line_color=erase_color, **kwargs)

    def _render(self, c):
        p0, p1 = self.points[0], self.points[1]
        stroke_attrs = [style.linewidth(self.line_width), self.line_color, style.linecap.round]
        c.stroke(path.line(p0[0], p0[1], p1[0], p1[1]), stroke_attrs)


class EraserRect(BaseShape):
    """Erases/masks a rectangular region around a center point."""

    def __init__(self, center, width, height, angle=0.0, erase_color=color.rgb.white, **kwargs):
        hw, hh = width / 2.0, height / 2.0
        corners = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
        pts = [transform_point(pt, shift=center, angle=angle) for pt in corners]
        super().__init__(points=pts, fill_color=erase_color, line_color=erase_color, **kwargs)

    def _render(self, c):
        cmds = [path.moveto(*self.points[0])]
        for pt in self.points[1:]:
            cmds.append(path.lineto(*pt))
        cmds.append(path.closepath())
        p = path.path(*cmds)

        c.fill(p, [self.fill_color])
        # Fine border stroke prevents subpixel anti-aliasing seams
        c.stroke(p, [style.linewidth(0.15), self.line_color])


class EraserPolygon(PathShape):
    """Erases/masks an arbitrary polygonal region."""

    def __init__(self, points, erase_color=color.rgb.white, **kwargs):
        super().__init__(
            points=points,
            closed=True,
            fill_color=erase_color,
            line_color=erase_color,
            line_width=0.15,
            **kwargs,
        )


# ------------------------------------------------------------
# Labels & Groups
# ------------------------------------------------------------

class Label(BaseShape):
    def __init__(
        self,
        position,
        string,
        size=0,
        box=None,
        angle=0.0,
        text_color=color.rgb.black,
        halign=text.halign.center,
        valign=text.valign.middle,
        **kwargs
    ):
        super().__init__(points=[position], line_color=text_color, **kwargs)
        self.string = string
        self.size = max(-4, min(5, int(size)))
        self.angle = float(angle)
        self.scale_factor = 1.0
        self.text_color = text_color
        self.halign = halign
        self.valign = valign

        if isinstance(box, (int, float)):
            self.box_width = float(box)
        elif isinstance(box, (tuple, list)) and len(box) >= 1:
            self.box_width = float(box[0]) if box[0] is not None else None
        else:
            self.box_width = None

    def size_attr(self):
        return SIZE_MAP.get(self.size, text.size.normalsize)

    def _get_tex_item(self, x=None, y=None):
        px, py = (x, y) if x is not None and y is not None else self.points[0]
        attrs = [self.size_attr(), self.halign, self.valign, self.text_color]

        if self.box_width is not None and self.box_width > 0:
            attrs.append(text.parbox(self.box_width * self.scale_factor))
        if self.angle != 0:
            attrs.append(trafo.rotate(self.angle))
        if self.scale_factor != 1.0:
            attrs.append(trafo.scale(self.scale_factor))

        temp_canvas = canvas.canvas()
        return temp_canvas.text(px, py, self.string, attrs)

    def _render(self, c):
        c.insert(self._get_tex_item())

    def get_untransformed_dimensions(self):
        attrs = [self.size_attr(), text.halign.center, text.valign.middle]
        if self.box_width is not None and self.box_width > 0:
            attrs.append(text.parbox(self.box_width))

        temp_canvas = canvas.canvas()
        item = temp_canvas.text(0, 0, self.string, attrs)
        bbox = item.bbox()

        pt_per_unit = unit.topt(1)
        w = (bbox.urx_pt - bbox.llx_pt) / pt_per_unit
        h = (bbox.ury_pt - bbox.lly_pt) / pt_per_unit
        return float(w), float(h)


class Group(BaseShape):
    def __init__(self, *shapes, **kwargs):
        # super().__init__(points=[], **kwargs)
        self.shapes = list(shapes)

    def add(self, *shapes):
        self.shapes.extend(shapes)
        return self

    def _render(self, c):
        for shape in self.shapes:
            shape.draw(c)

    def _transform(self, shift=(0, 0), scale=(1, 1), angle=0, pivot=(0, 0)):
        for shape in self.shapes:
            shape._transform(shift=shift, scale=scale, angle=angle, pivot=pivot)
        return self

    def reflect(self, line_p1, line_p2):
        for shape in self.shapes:
            shape.reflect(line_p1, line_p2)
        return self

    def get_bounding_box(self):
        boxes = [box for box in (shape.get_bounding_box() for shape in self.shapes) if box]
        if not boxes:
            return None
        x0, y0, x1, y1 = zip(*boxes)
        return (min(x0), min(y0), max(x1), max(y1))
    
    @property
    def line_color(self):
        return [shape.line_color for shape in self.shapes]
    @line_color.setter 
    def line_color(self, color):
        for shape in self.shapes:
            shape.line_color = color
    
    @property
    def fill_color(self):
        return [shape.fill_color for shape in self.shapes]
    @fill_color.setter 
    def fill_color(self, color):
        for shape in self.shapes:
            shape.fill_color = color
    
    @property
    def line_width(self):
        return [shape.line_width for shape in self.shapes]
    @line_width.setter 
    def line_width(self, width):
        for shape in self.shapes:
            shape.line_width = width


# ------------------------------------------------------------
# Arrows & Double Arrow With Configurable Label
# ------------------------------------------------------------

class Arrow(BaseShape):
    def __init__(self, p0, p1, head_size=None, head_width=None, dashed=False, **kwargs):
        super().__init__(points=[p0, p1], **kwargs)
        self.head_size = head_size
        self.head_width = head_width
        self.dashed = dashed

    def _get_head_dimensions(self):
        size = self.head_size if self.head_size is not None else self.line_width * 7.0
        width = self.head_width if self.head_width is not None else size * 0.4
        return size, width

    def _draw_head(self, c, tip, angle, head_size, head_width):
        a = math.radians(angle)
        ux, uy = math.cos(a), math.sin(a)
        vx, vy = -uy, ux

        x, y = tip
        bx, by = x - head_size * ux, y - head_size * uy
        p1_corner = (bx + head_width * vx, by + head_width * vy)
        p2_corner = (bx - head_width * vx, by - head_width * vy)

        c.fill(
            path.path(
                path.moveto(x, y),
                path.lineto(*p1_corner),
                path.lineto(*p2_corner),
                path.closepath(),
            ),
            [self.line_color],
        )

    def _render(self, c):
        p0, p1 = self.points[0], self.points[1]
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        length = math.hypot(dx, dy)
        if length < 1e-6:
            return

        ux, uy = dx / length, dy / length
        angle = math.degrees(math.atan2(dy, dx))
        head_size, head_width = self._get_head_dimensions()

        offset = max(0.0, head_size * 0.85)
        p1_shaft = (p1[0] - ux * offset, p1[1] - uy * offset) if length > offset else p0

        line_style = [style.linewidth(self.line_width), self.line_color, style.linecap.round]
        if self.dashed:
            line_style.append(style.linestyle.dashed)

        c.stroke(path.line(p0[0], p0[1], p1_shaft[0], p1_shaft[1]), line_style)
        self._draw_head(c, p1, angle, head_size, head_width)


class DoubleArrow(Arrow):
    def _render(self, c):
        p0, p1 = self.points[0], self.points[1]
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        length = math.hypot(dx, dy)
        if length < 1e-6:
            return

        ux, uy = dx / length, dy / length
        angle = math.degrees(math.atan2(dy, dx))
        head_size, head_width = self._get_head_dimensions()

        offset = max(0.0, head_size * 0.85)
        p0_shaft = (p0[0] + ux * offset, p0[1] + uy * offset) if length > 2 * offset else p0
        p1_shaft = (p1[0] - ux * offset, p1[1] - uy * offset) if length > 2 * offset else p1

        line_style = [style.linewidth(self.line_width), self.line_color, style.linecap.round]
        if self.dashed:
            line_style.append(style.linestyle.dashed)

        c.stroke(path.line(p0_shaft[0], p0_shaft[1], p1_shaft[0], p1_shaft[1]), line_style)
        self._draw_head(c, p1, angle, head_size, head_width)
        self._draw_head(c, p0, angle + 180.0, head_size, head_width)

class ArrowWithLabel(Group):
    def __init__(self, label_pos, string, head_pos, size=0, padding=1.0, text_color=color.rgb.black, **kwargs):
        super().__init__(**kwargs)

        self.label = Label(
            position=label_pos,
            string=string,
            size=size,
            angle=0.0,
            text_color=text_color,
            halign=text.halign.center,
            valign=text.valign.middle,
        )

        w, h = self.label.get_untransformed_dimensions()
        half_w, half_h = (w / 2.0) + padding, (h / 2.0) + padding

        dx = head_pos[0] - label_pos[0]
        dy = head_pos[1] - label_pos[1]

        tx = (half_w / abs(dx)) if abs(dx) > 1e-6 else float("inf")
        ty = (half_h / abs(dy)) if abs(dy) > 1e-6 else float("inf")
        t = min(tx, ty)

        p0_start = (label_pos[0] + t * dx, label_pos[1] + t * dy)
        self.arrow = Arrow(p0_start, head_pos, line_color=text_color, **kwargs)
        self.add(self.label, self.arrow)

class DoubleArrowWithLabel(Group):
    def __init__(
        self,
        p0,
        p1,
        string,
        size=0,
        side="left",
        orientation="parallel",
        offset=1.5,
        auto_flip=True,
        text_color=color.rgb.black,
        **kwargs
    ):
        super().__init__(**kwargs)
        self.p0, self.p1 = p0, p1

        mid = ((p0[0] + p1[0]) / 2.0, (p0[1] + p1[1]) / 2.0)
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        length = math.hypot(dx, dy)
        if length < 1e-6:
            return

        ux, uy = dx / length, dy / length
        arrow_angle = math.degrees(math.atan2(dy, dx))

        left_normal = (-uy, ux)
        s_sign = 1.0 if side.lower() in ("left", "top", "above") else -1.0
        side_normal = (s_sign * left_normal[0], s_sign * left_normal[1])

        text_angle = arrow_angle + 90.0 if orientation.lower() == "perpendicular" else arrow_angle

        if auto_flip:
            while text_angle > 90.0:
                text_angle -= 180.0
            while text_angle <= -90.0:
                text_angle += 180.0

        temp_label = Label(
            position=(0, 0),
            string=string,
            size=size,
            angle=text_angle,
            text_color=text_color,
            halign=text.halign.center,
            valign=text.valign.middle,
        )

        w, h = temp_label.get_untransformed_dimensions()

        label_len_along_arrow = w if orientation.lower() == "parallel" else h
        max_allowed = length * 0.85
        scale_factor = 1.0
        if label_len_along_arrow > max_allowed and label_len_along_arrow > 0:
            scale_factor = max_allowed / label_len_along_arrow
            w *= scale_factor
            h *= scale_factor

        half_perp_extent = (h / 2.0) if orientation.lower() == "parallel" else (w / 2.0)
        shift_dist = half_perp_extent + offset

        label_pos = (
            mid[0] + shift_dist * side_normal[0],
            mid[1] + shift_dist * side_normal[1],
        )

        self.label = Label(
            position=label_pos,
            string=string,
            size=size,
            angle=text_angle,
            text_color=text_color,
            halign=text.halign.center,
            valign=text.valign.middle,
        )
        if scale_factor != 1.0:
            self.label.scale(scale_factor)

        self.arrow = DoubleArrow(p0, p1, line_color=text_color, **kwargs)
        self.add(self.arrow, self.label)


class Color:
    """Pre-defined, human-readable PyX color.rgb instances.
    
    All colors are normalized (0.0 to 1.0) and can be passed 
    directly into line_color or fill_color arguments.
    """
    # Grayscale
    white = color.rgb(1.0, 1.0, 1.0)
    gray_light = color.rgb(0.85, 0.85, 0.88)
    gray = color.rgb(0.5, 0.5, 0.5)
    gray_dark = color.rgb(0.2, 0.2, 0.2)
    black = color.rgb(0.0, 0.0, 0.0)

    # Red
    red_light = color.rgb(0.98, 0.65, 0.65)
    red = color.rgb(0.92, 0.25, 0.25)
    red_dark = color.rgb(0.65, 0.1, 0.1)

    # Green
    green_light = color.rgb(0.65, 0.92, 0.72)
    green = color.rgb(0.18, 0.72, 0.35)
    green_dark = color.rgb(0.08, 0.45, 0.2)

    # Blue
    blue_light = color.rgb(0.75, 0.88, 0.98)
    blue = color.rgb(0.2, 0.5, 0.9)
    blue_dark = color.rgb(0.1, 0.25, 0.6)

    # Yellow / Gold
    yellow_light = color.rgb(0.99, 0.94, 0.65)
    yellow = color.rgb(0.95, 0.8, 0.1)
    yellow_dark = color.rgb(0.7, 0.55, 0.0)

    # Purple
    purple_light = color.rgb(0.85, 0.72, 0.95)
    purple = color.rgb(0.6, 0.3, 0.8)
    purple_dark = color.rgb(0.38, 0.12, 0.55)

    # Orange
    orange_light = color.rgb(0.99, 0.8, 0.55)
    orange = color.rgb(0.95, 0.5, 0.1)
    orange_dark = color.rgb(0.75, 0.3, 0.0)

    # Additional Accents
    cyan = color.rgb(0.1, 0.75, 0.85)
    teal = color.rgb(0.1, 0.6, 0.55)
    pink = color.rgb(0.92, 0.4, 0.65)
    coral = color.rgb(0.95, 0.4, 0.35)

    # Metals (use with Gradient.cylinder)
    steel = color.rgb(0.70, 0.72, 0.76)
    brass = color.rgb(0.80, 0.62, 0.25)
    copper = color.rgb(0.80, 0.47, 0.32)
    bronze = color.rgb(0.62, 0.42, 0.20)
    gold = color.rgb(0.98, 0.76, 0.18)
    silver = color.rgb(0.91, 0.90, 0.87)
    aluminum = color.rgb(0.79, 0.82, 0.85)
    titanium = color.rgb(0.56, 0.54, 0.52)

# ------------------------------------------------------------
# Visual Demo 1: Symmetry & Eraser
# ------------------------------------------------------------

if __name__ == "__main__":
    initiate_canvas(packages=["amsmath", "amssymb"])

    # Axis of symmetry: diagonal line from (50, 10) to (50, 90)
    axis_p1 = (50, 10)
    axis_p2 = (50, 90)

    # 1. Define only HALF of a symmetric heart/shield path
    half_shape_points = [(50, 80), (35, 88), (20, 70), (28, 45), (50, 20)]

    # Generate full symmetric path with make_symmetric_points
    full_symmetric_points = make_symmetric_points(half_shape_points, axis_p1, axis_p2, close=True)

    # Draw the symmetric filled shape
    symmetric_shape = PathShape(
        points=full_symmetric_points,
        closed=True,
        line_width=0.6,
        line_color=Color.blue_dark,
        fill_color=Color.blue_light,
    )
    symmetric_shape.draw()

    # Draw axis of symmetry as a dashed line
    axis_line = PathShape([axis_p1, axis_p2], line_width=0.3, line_color=color.rgb(0.6, 0.6, 0.6), dashed=True)
    axis_line.draw()

    # 2. Draw a background grid of intersecting lines to demonstrate the Eraser tool
    for y in range(30, 75, 8):
        PathShape([(10, y), (90, y)], line_width=0.3, line_color=color.rgb(0.8, 0.2, 0.2)).draw()

    # 3. Apply Eraser Tools
    # A. Rectangular Eraser in center (rotatable)
    EraserRect(center=(50, 50), width=28, height=14, angle=0).draw()

    # B. Line Eraser passing through lower grid
    EraserLine(p0=(20, 32), p1=(80, 32), width=4.0).draw()

    # C. Label inside the erased center rect
    Label((50, 50), r"\textbf{Erased Area}", size=1, text_color=color.rgb(0.2, 0.2, 0.2)).draw()

    # 4. Double Arrow with Label on top
    a = DoubleArrowWithLabel(
        p0=(20, 15),
        p1=(80, 15),
        string=r"Width = $60\text{ mm}$",
        side="left",
        orientation="parallel",
        size=0,
        text_color=color.rgb(0.1, 0.5, 0.2),
    )
    a.draw()

    # Write PDF & show preview
    write_pdf("symmetry_and_eraser_demo")
    show("symmetry_and_eraser_demo")

# ------------------------------------------------------------
# Visual Demo 2: Damped Oscillator Diagram
# ------------------------------------------------------------

if __name__ == "__main__":
    # Pass LaTeX packages dynamically
    initiate_canvas(packages=["amsmath", "amssymb"])

    # 1. Background Grid & Coordinate Axes
    origin_x, origin_y = 10.0, 30.0

    Label((origin_x + 95, origin_y - 4), r"$t\text{ [ms]}$", size=-1).draw()
    Label((origin_x - 6, origin_y + 42), r"$y(t)$", size=-1).draw()

    # 2. Damped Oscillation Curve with Filled Area
    # y(t) = A * exp(-gamma * t) * sin(omega * t)
    num_pts = 200
    t_max = 6*3.141592654*4
    pts = []
    envelope_top = []

    for i in range(num_pts + 1):
        t = (i / num_pts) * t_max
        amp = 35.0 * math.exp(-0.035 * t)
        y = amp * math.sin(0.25 * t)
        pts.append((origin_x + t, origin_y + y))
        envelope_top.append((origin_x + t, origin_y + amp))

    # Soft shaded area under positive/negative lobes
    light_blue = color.rgb(0.85, 0.92, 1.0)
    curve_fill = PathShape(
        points=pts,
        fill_color=light_blue,
        line_color=color.rgb(0.1, 0.3, 0.8),
        line_width=0.5,
    )
    curve_fill.draw()

    # Damped envelope curve (dashed)
    env_shape = PathShape(
        points=envelope_top,
        closed=False,
        dashed=True,
        line_color=color.rgb(0.7, 0.2, 0.2),
        line_width=0.25,
    )
    env_shape.draw()

    # 3. Double Arrow with Label for Period measurement T
    # T = 2 * pi / 0.25 ~ 25.13 mm
    t_peak1 = 1.57 / 0.25  # ~ 6.28 ms
    t_peak2 = t_peak1 + (2 * math.pi / 0.25)  # ~ 31.41 ms
    y_meas = origin_y + 38.0

    peak1_x = origin_x + t_peak1
    peak2_x = origin_x + t_peak2

    period_arrow = DoubleArrowWithLabel(
        p0=(peak1_x, y_meas),
        p1=(peak2_x, y_meas),
        string=r"$T = \frac{2\pi}{\omega_d}$",
        size=-1,
        text_color=color.rgb(0.2, 0.2, 0.2),
    )
    period_arrow.draw()

    # Dashed vertical alignment lines for period measurement
    PathShape([(peak1_x, origin_y + 28), (peak1_x, y_meas + 3)], dashed=True, line_width=0.2, line_color=color.rgb(0.5, 0.5, 0.5)).draw()
    PathShape([(peak2_x, origin_y + 12), (peak2_x, y_meas + 3)], dashed=True, line_width=0.2, line_color=color.rgb(0.5, 0.5, 0.5)).draw()

    # 4. Arrow pointing to Peak 1
    peak1_y = origin_y + (35.0 * math.exp(-0.035 * t_peak1))
    peak_label = ArrowWithLabel(
        label_pos=(peak1_x + 15, peak1_y + 12),
        string=r"$A_1 e^{-\gamma t_1}$",
        head_pos=(peak1_x, peak1_y),
        size=0,
        text_color=color.rgb(0.6, 0.0, 0.0),
    )
    peak_label.draw()
    
    axis_x = Arrow((origin_x - 5, origin_y), (origin_x + 95, origin_y), line_width=0.4)
    axis_y = Arrow((origin_x, origin_y - 15), (origin_x, origin_y + 45), line_width=0.4)
    axis_x.draw()
    axis_y.draw()

    # 5. Save PDF and open interactive Matplotlib preview
    write_pdf("damped_oscillator_demo")
    show("damped_oscillator_demo", dpi=400)


# ------------------------------------------------------------
# Visual Demo 3: 3D Cylinder & Elliptic Arc Construction
# ------------------------------------------------------------

if __name__ == "__main__":
    initiate_canvas(packages=["amsmath"])

    cx, cy = 50.0, 30.0
    rx, ry = 25.0, 8.0
    height = 40.0

    cylinder_blue = color.rgb(0.9, 0.94, 0.98)
    edge_blue = color.rgb(0.1, 0.3, 0.7)

    # 1. Shaded Cylinder Body (Connect bottom front arc to top rim)
    bot_front_pts = EllipticArc((cx, cy), rx, ry, start_angle=180, end_angle=360).curve_points
    top_rim_pts = EllipticArc((cx, cy + height), rx, ry, start_angle=0, end_angle=180).curve_points
    
    # Body shape: top full rim -> right edge -> bottom front arc -> left edge
    body_polygon = top_rim_pts + bot_front_pts
    PathShape(body_polygon, closed=True, fill_color=cylinder_blue, line_width=0.0).draw()

    # 2. Cylinder Side Edges
    PathShape([(cx - rx, cy), (cx - rx, cy + height)], line_width=0.5, line_color=edge_blue).draw()
    PathShape([(cx + rx, cy), (cx + rx, cy + height)], line_width=0.5, line_color=edge_blue).draw()

    # 3. Base Curves (Dashed Back Arc for 3D Occlusion + Solid Front Arc)
    EllipticArc((cx, cy), rx, ry, start_angle=0, end_angle=180, dashed=True, line_width=0.35, line_color=color.rgb(0.5, 0.5, 0.5)).draw()
    EllipticArc((cx, cy), rx, ry, start_angle=180, end_angle=360, line_width=0.5, line_color=edge_blue).draw()

    # 4. Top Base Cap (Full Visible Rim)
    EllipticArc((cx, cy + height), rx, ry, start_angle=0, end_angle=360, fill_color=color.rgb(0.95, 0.97, 1.0), line_width=0.5, line_color=edge_blue).draw()

    # 5. Dimensions & Labels
    DoubleArrowWithLabel(
        p0=(cx - rx, cy + height),
        p1=(cx + rx, cy + height),
        string=r"$2R = 50\text{ mm}$",
        side="top",
        size=-1,
        text_color=color.rgb(0.2, 0.2, 0.2)
    ).draw()

    DoubleArrowWithLabel(
        p0=(cx + rx + 6, cy),
        p1=(cx + rx + 6, cy + height),
        string=r"$h = 40\text{ mm}$",
        side="right",
        size=-1,
        text_color=color.rgb(0.2, 0.2, 0.2)
    ).draw()

    # Center axis indicator
    PathShape([(cx, cy - 4), (cx, cy + height + 10)], line_width=0.25, line_color=color.rgb(0.6, 0.6, 0.6), dashed=True).draw()

    write_pdf("3d_cylinder_demo")
    show("3d_cylinder_demo", dpi=300)