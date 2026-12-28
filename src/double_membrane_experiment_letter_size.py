# -*- coding: utf-8 -*-
"""
Created on Mon Dec 28 00:25:41 2026

@author: balazs
"""

# -*- coding: utf-8 -*-
"""
Created on Sat Dec 26 14:52:19 2026

@author: balazs
"""

import sketcher as s
from double_membrane_experiment import full_group as sensor

s.initiate_canvas(dpi=300)

full_group = s.Group()


#%% plexi plates

points = [(-36, -10),
          (36, -10),
          (36, 0),
          (-36, 0)]

plate_bottom_base = s.PathShape(points=points, closed=True)
plate_bottom_base.line_width = 0.1
plate_bottom_base.fill_color = s.Color.blue_light

screw_hole_left = s.HoleSection(position=(-31, 0),
                                height=10,
                                diameter=3,
                                block=False)
screw_hole_left.fill_color = s.Color.blue_light

screw_hole_right = screw_hole_left.copy().translate(62, 0)

screw_hole_mid_left = screw_hole_left.copy().translate(31, 0).translate(-18, 0)
screw_hole_mid_right = screw_hole_mid_left.copy().translate(36, 0)

plate_bottom = s.Group(plate_bottom_base, screw_hole_left, screw_hole_right,
                    screw_hole_mid_left, screw_hole_mid_right)

plate_top = plate_bottom.copy().translate(0, 10+50)

full_group.add(plate_top, plate_bottom)

#%% spacer colums

points = [(-34, 0),
          (-28, 0),
          (-28, 50),
          (-34, 50)]

col_base = s.Cylinder(position=(-31, 50),
                      length=50,
                      diameter=6)
col_base.line_width = 0.1
col_base.fill_color = s.Color.brass

thread_bottom = s.ThreadedRod(position=(-31, 0),
                           length=15,
                           diameter=3)
thread_bottom.line_width = 0.1
thread_bottom.fill_color = s.Color.brass

thread_top = thread_bottom.copy().rotate(180, (-31, 0)).translate(0, 50)

col_left = s.Group(col_base, thread_top, thread_bottom)
col_right = col_left.copy().translate(62, 0)

full_group.add(col_left, col_right)


#%% sensors
sensor_bottom = sensor.copy()

# shorter screws than in reality (40 mm), because the figure has to be compact
sensor_bottom.shapes = [part for part in sensor_bottom.shapes
                        if not isinstance(part, s.CheeseHeadScrew)]
for x in (-18, 18):
    sensor_bottom.add(s.CheeseHeadScrew(position=(x, 6.5), length=21,
                                        fill_color=s.Color.brass))


def thin_outlines(group, width):
    """The inset magnifies outlines, so they have to be very thin in the sensor."""
    for part in group.shapes:
        if type(part) is s.Group:
            thin_outlines(part, width)
        elif type(part) is s.PathShape and part.line_width > 0:
            part.line_width = width


thin_outlines(sensor_bottom, 0.007)

sensor_top = sensor_bottom.copy().translate(0, 50).rotate(180, (0, 50))

full_group.add(sensor_bottom, sensor_top)

#%% nuts

nut1 = s.HexNut(position=(-31, -10),
                height=2)
nut1.line_width = 0.1 
nut1.fill_color = s.Color.brass

nut2 = nut1.copy().translate(31, 0).translate(-18, 0)
nut3 = nut2.copy().translate(36, 0)
nut4 = nut1.copy().translate(62, 0)

nuts_bottom = s.Group(nut1, nut2, nut3, nut4)
nuts_top = nuts_bottom.copy().translate(0, 70+2)

full_group.add(nuts_bottom, nuts_top)

#%% drawing

# Everything below is in mm on the printed page: include the PDF without scaling
TEXT = -2      # 8 pt
scale = 0.75
full_group.scale(scale).draw()

#%% inset with the layers at the right edge of the bottom sensor

ZOOM_CENTER = (12.1, 5.25)     # in mm of the real part
ZOOM_RADIUS = 2.0              # in mm of the real part
ZOOM_POSITION = (82, 19)       # on the page
INSET_RADIUS = 27              # on the page
ZOOM = INSET_RADIUS/(ZOOM_RADIUS*scale)

s.zoom_inset((ZOOM_CENTER[0]*scale, ZOOM_CENTER[1]*scale), ZOOM_RADIUS*scale,
             ZOOM_POSITION, ZOOM, line_width=0.15)


def in_zoom(x, y):
    """Position of a point of the real part inside the inset."""
    return (ZOOM_POSITION[0] + (x - ZOOM_CENTER[0])*scale*ZOOM,
            ZOOM_POSITION[1] + (y - ZOOM_CENTER[1])*scale*ZOOM)


#%% annotations

def callout(string, label_pos, target, side="left"):
    halign = s.text.halign.left if side == "right" else s.text.halign.right
    gap = -0.7 if side == "right" else 0.7
    s.Label(label_pos, string, size=TEXT, halign=halign).draw()
    s.Arrow((label_pos[0] + gap, label_pos[1]), target, line_width=0.15, head_size=1.3).draw()


# thin layers, from top to bottom
stack = [("Cu", (10.75, 5.45)),
         ("Au", (10.6, 5.383)),
         ("Nuclepore", (10.45, 5.32)),
         ("Kapton", (10.65, 5.212)),
         ("Al", (10.4, 5.133)),
         ("Mylar", (10.45, 5.065))]
for i, (string, target) in enumerate(stack):
    callout(string, (52, ZOOM_POSITION[1] + 9 - 3.8*i), in_zoom(*target))
callout("Ag glue", (111, ZOOM_POSITION[1] - 6), in_zoom(13.75, 5.25), side="right")

# thick parts have room for their name
s.Label(in_zoom(12.4, 6.0), "Cuprextit", size=TEXT).draw()
s.Label(in_zoom(12.4, 4.5), "insulator", size=TEXT).draw()
s.Label(in_zoom(11.6, 3.68), "brass", size=TEXT).draw()

# dimensions
s.DoubleArrowWithLabel((0, 5*scale), (0, 45*scale), r"40\,mm", size=TEXT,
                       line_width=0.15, offset=1).draw()
s.DoubleArrowWithLabel((-10.5*scale, -2*scale), (10.5*scale, -2*scale), r"21\,mm", size=TEXT,
                       side="right", line_width=0.15, offset=0.7).draw()
for x in (-10.5*scale, 10.5*scale):
    s.PathShape([(x, -2.8*scale), (x, 5*scale)], dashed=True, line_width=0.12).draw()

# for x, letter in [(-28, "(a)"), (54, "(b)"), (116, "(c)")]:
#     s.Label((x, 49.5), letter, size=-1).draw()

#%% circuit

gold = in_zoom(11.5, 5.45)
aluminum = in_zoom(13.6, 5.45)
brass = in_zoom(12.5, 3.68)
node_x = 126

s.Circuit(rf"""
  \coordinate (gold)     at {gold};
  \coordinate (aluminum) at {aluminum};
  \coordinate (brass)    at {brass};

  \draw[goldwire, wire]  (gold)     to[short, *-] (gold |- 0,41) -- ({node_x},41) coordinate (G);
  \draw[alwire, wire]    (aluminum) to[short, *-] ({node_x},0 |- aluminum) coordinate (A);
  \draw[brasswire, wire] (brass)    to[short, *-] ({node_x},0 |- brass) coordinate (B);

  \draw (G) to[C, l=$C_\mathrm{{SS}}$] (A) to[C, l=$C_\mathrm{{FS}}$] (B);
  \draw (G) to[short, *-o] ++(7,0) node[right] {{SS membrane}};
  \draw (A) to[short, *-o] ++(7,0) node[right] {{FS membrane}};
  \draw (B) to[short, *-o] ++(7,0) node[right] {{brass backplate}};
""", size=TEXT, preamble=r"""
  \ctikzset{bipoles/length=9mm, nodes width=0.03}
  \definecolor{goldwire}{rgb}{0.85,0.60,0.05}
  \definecolor{alwire}{rgb}{0.42,0.46,0.50}
  \definecolor{brasswire}{rgb}{0.45,0.30,0.05}
  \tikzset{wire/.style={line width=0.8pt, preaction={draw, white, line width=2pt}}}
""").draw()

s.close('all')
s.show()
s.write_pdf('double_membrane_letter')