"""Realistic hardware built from the basic sketcher shapes. Dimensions are in mm."""

import math

from pyx import color

from .sketcher import Color, Gradient, Group, PathShape, mix_colors

__all__ = ["CheeseHeadScrew", "Cylinder", "HexNut", "HoleSection", "ThreadedRod"]


# ------------------------------------------------------------
# Helpers
# ------------------------------------------------------------

QUARTER_CIRCLE = [math.radians(10 * i) for i in range(10)]


def _mirror(right_side):
    """Closes a right-hand profile with its mirror image across x = 0."""
    return right_side + [(-x, y) for x, y in reversed(right_side)]


def _helix(point, z, r, first_turn, last_turn, n=24):
    """Side view of a helix. point(z, r) returns the actual (radius, y)."""
    points = []
    for i in range(n + 1):
        turn = first_turn + (last_turn - first_turn) * i / n
        radius, y = point(z, r, turn)
        points.append((radius * math.sin(2 * math.pi * turn), y))
    return points


def _hatch_segments(points, spacing, angle):
    """Returns the parallel line segments that hatch a polygon."""
    a = math.radians(angle)
    ux, uy = math.cos(a), math.sin(a)
    # Coordinates along (s) and across (v) the hatch lines
    pts = [(x * ux + y * uy, y * ux - x * uy) for x, y in points]
    v_max = max(v for _, v in pts)
    segments = []
    v = (math.floor(min(v for _, v in pts) / spacing) + 0.5) * spacing
    while v < v_max:
        hits = sorted(
            s0 + (v - v0) * (s1 - s0) / (v1 - v0)
            for (s0, v0), (s1, v1) in zip(pts, pts[1:] + pts[:1])
            if (v0 <= v) != (v1 <= v)
        )
        for s0, s1 in zip(hits[::2], hits[1::2]):
            if s1 - s0 > 1e-6:
                segments.append([(s * ux - v * uy, s * uy + v * ux) for s in (s0, s1)])
        v += spacing
    return segments


class _MetalPart(Group):
    """Group of shaded shapes that all get their color from one metal.

    fill_color sets the metal and can be changed later. Unlike other shapes, the
    lines get thicker or thinner when the part is scaled.
    """

    def __init__(self, position, fill_color, line_color, line_width):
        super().__init__()
        self._origin = position  # only used while building
        self._base_color = fill_color
        self._ink = line_color
        self._line_width = line_width
        self._shaded = []  # (shape, kind, brightness, shine)
        self._lines = []  # (shape, width relative to line_width)

    def _place(self, points):
        x0, y0 = self._origin
        return [(x0 + x, y0 + y) for x, y in points]

    def _add_fill(self, points, kind, brightness=1.0, shine=0.75, steps=128):
        shape = PathShape(self._place(points), closed=True, line_width=0, line_color=self._ink)
        shape.fill_color = self._shading(kind, brightness, shine, steps)
        self._shaded.append((shape, kind, brightness, shine))
        self.add(shape)

    def _add_line(self, points, closed=True, relative_width=1.0):
        shape = PathShape(
            self._place(points),
            closed=closed,
            line_width=self._line_width * relative_width,
            line_color=self._ink,
        )
        self._lines.append((shape, relative_width))
        self.add(shape)

    def _add_thread(self, length, thread, r_major, r_minor, pitch, end_shape):
        """Adds an external thread and returns its outline, which is not drawn yet.

        The thread starts at the tip, `length` below the origin, and is `thread`
        long. end_shape(z, r) returns the radius left by chamfers and run-outs at
        the height z above the tip, where the full thread would have the radius r.
        """
        # The phase is counted from the origin, so any length fits a HoleSection
        phase = length % pitch

        crest, flank = 0.125 * pitch, 0.35416 * pitch

        def full_radius(z):
            """Radius of the endless thread at the height z within a turn."""
            from_crest = abs((z - crest / 2) % pitch - pitch / 2)  # pitch / 2 at a crest
            f = (from_crest - (pitch / 2 - crest / 2 - flank)) / flank
            return r_minor + (r_major - r_minor) * min(max(f, 0.0), 1.0)

        def surface(z, r, turn):
            offset = phase + pitch * turn
            y = min(max(z + offset, 0.0), thread)
            if y != z + offset:  # cut off by the end of the thread
                r = full_radius(y - offset)
            return end_shape(y, r), y - length

        # Edges within one pitch, and the look of the band above each of them
        profile = [
            (0.0, r_major, 1.12, 0.9),             # crest
            (crest, r_major, 0.92, 0.7),           # flank facing up
            (crest + flank, r_minor, 0.42, 0.35),  # root
            (pitch - flank, r_minor, 0.60, 0.45),  # flank facing the tip
        ]
        edges = [
            (n * pitch + z, r, brightness, shine)
            for n in range(-3, int(thread / pitch) + 3)
            for z, r, brightness, shine in profile
        ]

        # Body behind the bands, to hide seams between them
        side_r = [surface(z, r, 0.25) for z, r, _, _ in edges]
        side_l = [surface(z, r, -0.25) for z, r, _, _ in edges]
        body = side_r + [(-x, y) for x, y in reversed(side_l)]
        self._add_fill(body, "outside", 0.6, 0.45)

        # The visible half of each helical band, one turn at a time
        for (z, r, brightness, shine), (z_next, r_next, _, _) in zip(edges, edges[1:]):
            if z_next + phase + pitch / 4 > 0 and z + phase - pitch / 4 < thread:
                band = _helix(surface, z, r, -0.25, 0.25)
                band += _helix(surface, z_next, r_next, 0.25, -0.25)
                self._add_fill(band, "outside", brightness, shine, steps=96)
        return body

    def _shading(self, kind, brightness, shine, steps):
        black, white = color.rgb.black, color.rgb.white
        if brightness <= 1:
            base = mix_colors(self._base_color, black, 1 - brightness)
        else:
            base = mix_colors(self._base_color, white, brightness - 1)

        if kind == "flat":
            return base
        if kind == "outside":
            return Gradient.cylinder(base, shine=shine, steps=steps)
        # "inside": the hollow far wall of a hole. The light comes from the left,
        # so the left side is in shadow and the soft highlight is on the right.
        return Gradient(
            [
                (0.0, mix_colors(base, black, 0.72)),
                (0.35, mix_colors(base, black, 0.42)),
                (0.70, mix_colors(base, white, shine)),
                (0.88, mix_colors(base, black, 0.22)),
                (1.0, mix_colors(base, black, 0.45)),
            ],
            steps=steps,
        )

    def _transform(self, shift=(0, 0), scale=(1, 1), angle=0, pivot=(0, 0)):
        super()._transform(shift=shift, scale=scale, angle=angle, pivot=pivot)
        sx, sy = (scale, scale) if isinstance(scale, (int, float)) else scale
        self.line_width = self._line_width * math.sqrt(abs(sx * sy))
        return self

    @property
    def fill_color(self):
        return self._base_color

    @fill_color.setter
    def fill_color(self, value):
        self._base_color = value
        for shape, kind, brightness, shine in self._shaded:
            # Replace only the colors, so the shading keeps its orientation
            old = shape._fill_color
            steps = old.steps if isinstance(old, Gradient) else 128
            shape._fill_color = self._shading(kind, brightness, shine, steps)

    @property
    def line_width(self):
        return self._line_width

    @line_width.setter
    def line_width(self, width):
        self._line_width = width
        for shape, relative_width in self._lines:
            shape.line_width = width * relative_width


# ------------------------------------------------------------
# Screw
# ------------------------------------------------------------

class CheeseHeadScrew(_MetalPart):
    """Side view of a slotted cheese head screw (ISO 1207), looking along the slot.

    The default dimensions are M3. The screw points down, and `position` is the
    center of the underside of the head. `length` is measured from there to the
    tip, as in the standard (an M3x10 screw has length=10).
    """

    def __init__(
        self,
        position=(0, 0),
        length=10.0,
        thread_length=None,
        diameter=3.0,
        pitch=0.5,
        head_diameter=5.5,
        head_height=2.0,
        slot_width=0.8,
        slot_depth=0.85,
        fill_color=Color.steel,
        line_color=color.rgb(0.13, 0.13, 0.15),
        line_width=0.04,
    ):
        super().__init__(position, fill_color, line_color, line_width)
        max_thread = length - 1.5 * pitch
        if max_thread <= 0:
            raise ValueError("length is too short for this pitch")
        thread = max_thread if thread_length is None else min(thread_length, max_thread)

        r_major = diameter / 2.0
        r_minor = r_major - 0.61343 * pitch
        r_shank = r_major - 0.32476 * pitch  # pitch radius, as on a rolled thread
        r_tip = 0.92 * r_minor

        # Unthreaded shank, widening into the fillet under the head
        fillet = 0.2 * pitch
        shank = _mirror(
            [(r_shank, thread - length)]
            + [
                (r_shank + fillet * (1 - math.cos(a)), -fillet * (1 - math.sin(a)))
                for a in QUARTER_CIRCLE
            ]
        )
        self._add_fill(shank, "outside", 0.62, 0.45)

        def end_shape(z, r):
            r = r_shank + (r - r_shank) * min(1.0, (thread - z) / pitch)  # run-out
            return min(r, r_tip + z)  # 45 degree chamfer at the tip

        body = self._add_thread(length, thread, r_major, r_minor, pitch, end_shape)

        # Head: open slot in the middle, rounded top edge
        rh, hs = head_diameter / 2.0, slot_width / 2.0
        edge = 0.12 * head_height
        head = _mirror(
            [(rh, 0.0)]
            + [
                (rh - edge * (1 - math.cos(a)), head_height - edge * (1 - math.sin(a)))
                for a in QUARTER_CIRCLE
            ]
            + [(hs, head_height), (hs, head_height - slot_depth)]
        )
        self._add_fill(head, "outside", 1.0, 0.75)

        for outline in (shank, body, head):
            self._add_line(outline)


# ------------------------------------------------------------
# Rods
# ------------------------------------------------------------

class ThreadedRod(_MetalPart):
    """Rod that is threaded over its whole length, seen from the side.

    The default thread is M3. `position` is the center of the top end, and the rod
    extends down from there by `length`. A threaded HoleSection with the same
    position fits it, and so does one that is moved by a multiple of the pitch.

    chamfer=False cuts the ends off flat, to join the rod to other parts.
    """

    def __init__(
        self,
        position=(0, 0),
        length=10.0,
        diameter=3.0,
        pitch=0.5,
        chamfer=True,
        fill_color=Color.steel,
        line_color=color.rgb(0.13, 0.13, 0.15),
        line_width=0.04,
    ):
        super().__init__(position, fill_color, line_color, line_width)
        r_major = diameter / 2.0
        r_minor = r_major - 0.61343 * pitch
        if r_minor <= 0:
            raise ValueError("pitch is too large for this diameter")
        if length < 2 * pitch:
            raise ValueError("length is too short for this pitch")
        r_end = 0.92 * r_minor if chamfer else r_major

        def end_shape(z, r):
            return min(r, r_end + z, r_end + length - z)  # 45 degree chamfers

        self._add_line(self._add_thread(length, length, r_major, r_minor, pitch, end_shape))


class Cylinder(_MetalPart):
    """Plain metal cylinder, seen from the side.

    `position` is the center of the top end, and the cylinder extends down from
    there by `length`. `chamfer` is the size of the 45 degree bevel at both ends.
    """

    def __init__(
        self,
        position=(0, 0),
        length=10.0,
        diameter=3.0,
        chamfer=0.0,
        fill_color=Color.steel,
        line_color=color.rgb(0.13, 0.13, 0.15),
        line_width=0.04,
    ):
        super().__init__(position, fill_color, line_color, line_width)
        radius = diameter / 2.0
        if not 0 <= chamfer < min(radius, length / 2.0):
            raise ValueError("the chamfer does not fit this cylinder")

        side = [(radius, -chamfer), (radius, chamfer - length)]
        outline = _mirror(side)
        if chamfer > 0:
            outline = _mirror(
                [(radius - chamfer, 0.0)] + side + [(radius - chamfer, -length)]
            )
            self._add_fill(outline, "outside", 0.75, 0.5)
        self._add_fill(_mirror(side), "outside")
        if chamfer > 0:
            for _, y in side:
                self._add_line([(-radius, y), (radius, y)], closed=False)
        self._add_line(outline)


# ------------------------------------------------------------
# Nut
# ------------------------------------------------------------

class HexNut(_MetalPart):
    """Hexagonal nut seen from the side, with three of its faces visible.

    The default dimensions are M3 (ISO 4032). `position` is the center of the top
    of the nut, the side that is tightened against a part above it. Draw the nut
    after the screw, so that it covers the thread.
    """

    def __init__(
        self,
        position=(0, 0),
        width_across_flats=5.5,
        height=2.4,
        fill_color=Color.steel,
        line_color=color.rgb(0.13, 0.13, 0.15),
        line_width=0.04,
    ):
        super().__init__(position, fill_color, line_color, line_width)
        apothem = width_across_flats / 2.0
        corner = apothem / math.cos(math.radians(30))  # half the width across corners
        r_flat = 0.95 * apothem  # radius of the flat ring inside the chamfer

        def drop(radius):
            """How far the 30 degree chamfer cuts down at this radius."""
            return max(0.0, radius - r_flat) * math.tan(math.radians(30))

        if height <= 2 * drop(corner):
            raise ValueError("the nut is too flat for its width")

        # Whole outline, shaded as the round chamfer above and below the faces
        side = [
            (r_flat, 0.0),
            (corner, -drop(corner)),
            (corner, drop(corner) - height),
            (r_flat, -height),
        ]
        body = _mirror(side)
        self._add_fill(body, "outside", 1.05, 0.6)

        # Faces: left, front and right. The light comes from the left.
        faces = []
        for normal, brightness in [(-60, 0.80), (0, 1.12), (60, 0.52)]:
            a = math.radians(normal)
            top = []
            for i in range(25):
                t = corner * (i / 24 - 0.5)  # position along the face
                x = apothem * math.sin(a) + t * math.cos(a)
                top.append((x, -drop(math.hypot(apothem, t))))
            face = top + [(x, -height - y) for x, y in reversed(top)]
            self._add_fill(face, "flat", brightness)
            faces.append(face)

        for outline in faces + [body]:
            self._add_line(outline)


# ------------------------------------------------------------
# Hole
# ------------------------------------------------------------

class HoleSection(_MetalPart):
    """A block with a hole for a screw, cut open through the axis of the hole.

    The cut faces are hatched, and the far wall of the hole is visible between them.

    With block=False only the hole itself is drawn. Draw it after another shape to
    put a hole in that shape: HoleSection(block=False, ...).translate(x, y).draw()

    position: center of the surface the screw head rests on. A CheeseHeadScrew
        with the same position sits in the hole.
    width, height: size of the block. The height is measured from `position`
        down; a counterbore adds its depth on top. Without a block, the width is
        not used, and the height only sets the length of a through hole.
    diameter: diameter of the hole, or the nominal thread diameter (3 for M3).
    pitch: thread pitch (0.5 for M3). None makes a plain hole.
    depth: depth of a blind hole, without its conical bottom. None drills through.
    thread_depth: depth of the thread. By default the whole hole is threaded,
        except for the last two turns of a blind hole.
    counterbore_diameter, counterbore_depth: wider recess that takes the head.
    hatch_spacing: distance between hatch lines. None leaves the cut faces plain.
    hatch_angle: use different angles for neighbouring parts, e.g. 45 and -45.
    block: False leaves out the block around the hole.
    """

    def __init__(
        self,
        position=(0, 0),
        width=12.0,
        height=10.0,
        diameter=3.4,
        pitch=None,
        depth=None,
        thread_depth=None,
        counterbore_diameter=6.5,
        counterbore_depth=0.0,
        hatch_spacing=0.7,
        hatch_angle=45.0,
        block=True,
        fill_color=Color.steel,
        line_color=color.rgb(0.13, 0.13, 0.15),
        line_width=0.04,
    ):
        super().__init__(position, fill_color, line_color, line_width)
        radius = diameter / 2.0
        threaded = pitch is not None
        r_drill = radius - 0.54127 * pitch if threaded else radius
        r_bore = counterbore_diameter / 2.0
        half = width / 2.0
        top = counterbore_depth
        through = depth is None
        bottom = -height if through else -depth
        cone = 0.0 if through else r_drill / math.tan(math.radians(59))  # 118 degree drill

        if r_drill <= 0:
            raise ValueError("pitch is too large for this diameter")
        if block and half <= max(radius * 1.05, r_bore if top > 0 else 0):
            raise ValueError("the block is narrower than the hole")
        if top > 0 and r_bore <= radius:
            raise ValueError("the counterbore must be wider than the hole")
        if block and not through and depth + cone >= height:
            raise ValueError("the hole is too deep for this block; use depth=None to drill through")

        # Right and left edge of the hole as (radius, y), from top to bottom
        if threaded:
            if thread_depth is None:
                thread_depth = height if through else max(depth - 2 * pitch, pitch)
            thread_end = -min(thread_depth, -bottom)
            open_end = through and thread_end == bottom

            def surface(z, r, turn):
                y = max(min(z + pitch * turn, 0.0), thread_end)
                r_open = 1.05 * radius  # 45 degree chamfer where the thread starts
                if open_end:
                    return max(r, r_open + y, r_open + bottom - y), y
                r = r_drill + (r - r_drill) * min(1.0, (y - thread_end) / pitch)  # run-out
                return max(r, r_open + y), y

            # Edges within one pitch, and the look of the band above each of them.
            # The grooves are in line with the crests of the screw.
            groove, flank = 0.125 * pitch, 0.3125 * pitch
            profile = [
                (0.0, radius, 0.50, 0.10),                 # bottom of the groove
                (groove, radius, 0.68, 0.15),              # flank facing down
                (groove + flank, r_drill, 1.10, 0.55),     # crest
                (pitch - flank, r_drill, 0.95, 0.40),      # flank facing up
            ]
            edges = [
                (n * pitch + z, r, brightness, shine)
                for n in range(1, int(thread_end / pitch) - 4, -1)
                for z, r, brightness, shine in reversed(profile)
            ]
            # The far wall runs from the right edge (1/4 turn) to the left (3/4)
            side_r = [surface(z, r, 0.25) for z, r, _, _ in edges]
            side_l = [surface(z, r, 0.75) for z, r, _, _ in edges]
        else:
            thread_end, open_end, edges = 0.0, False, []
            side_r = side_l = [(r_drill, 0.0)]

        if not open_end:
            side_r = side_r + [(r_drill, bottom)]
            side_l = side_l + [(r_drill, bottom)]

        # Far wall of the hole, back to front
        if top > 0:
            bore = [(r_bore, 0.0), (r_bore, top), (-r_bore, top), (-r_bore, 0.0)]
            self._add_fill(bore, "inside", 1.0, 0.45)
        wall = side_r + [(-x, y) for x, y in reversed(side_l)]
        self._add_fill(wall, "inside", 0.85, 0.35)
        for (z_next, r_next, _, _), (z, r, brightness, shine) in zip(edges, edges[1:]):
            if z + pitch / 4 < 0 and z_next + 3 * pitch / 4 > thread_end:
                band = _helix(surface, z, r, 0.25, 0.75)
                band += _helix(surface, z_next, r_next, 0.75, 0.25)
                self._add_fill(band, "inside", brightness, shine, steps=96)
        if cone > 0:
            tip = [(r_drill, bottom), (0.0, bottom - cone), (-r_drill, bottom)]
            self._add_fill(tip, "inside", 0.65, 0.25)

        # Edge of the cut: two lines for a through hole, one around a blind hole
        shoulder = [(r_bore, top), (r_bore, 0.0)] if top > 0 else []
        right = shoulder + side_r
        left = [(-x, y) for x, y in shoulder + side_l]
        if through:
            cuts = [right, left]
            corners = [[(half, bottom), (half, top)], [(-half, bottom), (-half, top)]]
        else:
            cuts = [right + [(0.0, bottom - cone)] + left[::-1]]
            corners = [[(-half, top), (-half, -height), (half, -height), (half, top)]]

        # Cut faces of the block
        faces = [cut + corner for cut, corner in zip(cuts, corners)] if block else []
        for face in faces:
            self._add_fill(face, "flat", 1.45)
            if hatch_spacing:
                for segment in _hatch_segments(face, hatch_spacing, hatch_angle):
                    self._add_line(segment, closed=False, relative_width=0.5)

        # Edges of the hole that are visible on the far wall
        if top > 0:
            self._add_line([(-r_bore, top), (r_bore, top)], closed=False)
        for r_l, r_r, y in [
            (side_l[0][0], side_r[0][0], 0.0),
            (side_l[-1][0], side_r[-1][0], bottom),
        ]:
            self._add_line([(-r_l, y), (r_r, y)], closed=False)
        for outline in faces or cuts:
            self._add_line(outline, closed=block)
