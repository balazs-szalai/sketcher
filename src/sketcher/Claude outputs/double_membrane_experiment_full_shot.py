# -*- coding: utf-8 -*-
"""
Created on Sat Dec 26 14:52:19 2026

@author: balazs
"""

import sketcher as s
from double_membrane_experiment import full_group as sensor

s.initiate_canvas(dpi=150)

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
sensor_top = sensor.copy().translate(0, 50).rotate(180, (0, 50))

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

scale = 5
full_group.scale(scale).draw()

#%% inset with the whole stack, taken from the right edge of the bottom sensor

ZOOM = 4.5
ZOOM_CENTER = (12.1, 5.25)     # in mm of the real part
ZOOM_RADIUS = 2.5              # in mm of the real part
ZOOM_POSITION = (150, 118)      # on the page

s.zoom_inset((ZOOM_CENTER[0]*scale, ZOOM_CENTER[1]*scale), ZOOM_RADIUS*scale,
             ZOOM_POSITION, ZOOM)


def in_zoom(x, y):
    """Position of a point of the real part inside the inset."""
    return (ZOOM_POSITION[0] + (x - ZOOM_CENTER[0])*scale*ZOOM,
            ZOOM_POSITION[1] + (y - ZOOM_CENTER[1])*scale*ZOOM)


#%% annotations

def callout(string, label_pos, target, side="right", box=None):
    """Label beside the drawing with a thin arrow to the target."""
    halign = s.text.halign.left if side == "right" else s.text.halign.right
    gap = -1.5 if side == "right" else 1.5
    s.Label(label_pos, string, size=2, halign=halign, box=box).draw()
    s.Arrow((label_pos[0] + gap, label_pos[1]), target, line_width=0.25, head_size=2.2).draw()


# left side, in the same order as the layers
stack = [("Cuprextit plate, copper side down", (11.0, 6.0)),
         ("etched copper: contact to the gold", (10.9, 5.45)),
         ("gold film", (10.7, 5.383)),
         ("Nuclepore membrane", (10.5, 5.32)),
         ("Kapton ring (insulation)", (10.7, 5.212)),
         ("aluminum film", (10.4, 5.133)),
         ("Mylar membrane", (10.45, 5.065)),
         ("brass electrode", (10.36, 4.65)),
         ("insulating plate", (11.3, 4.3))]
rows = [37, 28, 17, 9, 0, -9, -17, -28, -37]
for (string, target), row in zip(stack, rows):
    callout(string, (ZOOM_POSITION[0]-86, ZOOM_POSITION[1] + row), in_zoom(*target), side="left")

# group the films into the two membranes
for name, top, bottom in [("SS membrane", 20, 6), ("FS membrane", -6, -20)]:
    x, y = ZOOM_POSITION[0]-144, ZOOM_POSITION[1]
    s.PathShape([(x, y+top), (x-2, y+top), (x-2, y+bottom), (x, y+bottom)]).draw()
    s.Label((x-4, y+(top+bottom)/2), rf"\textbf{{{name}}}", size=2,
            halign=s.text.halign.right).draw()

# right side
callout("etched copper: contact to the aluminum", (ZOOM_POSITION[0]+67, ZOOM_POSITION[1] + 27),
        in_zoom(13.8, 5.47), box=40)
callout("conductive silver glue", (ZOOM_POSITION[0]+67, ZOOM_POSITION[1] - 14),
        in_zoom(13.9, 5.27), box=40)

# main drawing
s.Label((0, 2.5*scale), "brass electrode", size=2).draw()
callout("M3 screw", (112, 52), (20.2*scale, 7.8*scale))
s.DoubleArrowWithLabel((-10.5*scale, -5), (10.5*scale, -5), r"$21\,\mathrm{mm}$",
                       size=2, side="right").draw()
for x in (-10.5*scale, 10.5*scale):
    s.PathShape([(x, -5), (x, 25)], dashed=True).draw()

# distance of the electrodes
s.DoubleArrowWithLabel((-50, 5*scale), (-50, 45*scale), r"$40\,\mathrm{mm}$",
                       size=2, side="left").draw()

s.Label((0, -20), "Cross-section. Film and membrane thicknesses are not to scale.",
        size=1).draw()

#%% circuit

# where the wires leave the sensor (inside the inset)
gold = in_zoom(11.5, 5.45)
aluminum = in_zoom(14.2, 5.45)
brass = in_zoom(12.8, 3.6)

capacitor_x_pos = 280

s.Circuit(rf"""
  \coordinate (gold)     at {gold};
  \coordinate (aluminum) at {aluminum};
  \coordinate (brass)    at {brass};

  % wires from the three electrodes to the three nodes on the right
  \draw[goldwire, wire] (gold)     to[short, *-] (gold |- 0,192) -- ({capacitor_x_pos},192) coordinate (G);
  \draw[alwire, wire] (aluminum) to[short, *-] ({capacitor_x_pos},0 |- aluminum) coordinate (A);
  \draw[brasswire, wire] (brass)    to[short, *-] ({capacitor_x_pos},0 |- brass) coordinate (B);

  % the sensor as circuit elements
  \draw[line width=0.9pt] (G) to[C, l=$C_\mathrm{{SS}}$] (A) to[C, l=$C_\mathrm{{FS}}$] (B);
  \draw[line width=0.9pt] (G) to[short, *-o] ++(25,0) node[right] {{gold}};
  \draw[line width=0.9pt] (A) to[short, *-o] ++(25,0) node[right] {{aluminum}};
  \draw[line width=0.9pt] (B) to[short, *-o] ++(25,0) node[right] {{brass}};
""", size=2, preamble=r"""
  \definecolor{goldwire}{rgb}{0.85,0.60,0.05}
  \definecolor{alwire}{rgb}{0.42,0.46,0.50}
  \definecolor{brasswire}{rgb}{0.45,0.30,0.05}
  % the white edge keeps the wires visible in front of the column
  \tikzset{wire/.style={line width=1.6pt, preaction={draw, white, line width=5pt}}}
""").draw()

s.close('all')
s.show()
s.write_pdf('double_membrane_exp')

#%%
# full_group.draw()

#%% annotations

# s.DoubleArrowWithLabel((0, 5), (0, 45), "40 mm").draw()

# s.close('all')
# s.show()
# s.write_pdf('double_membrane_exp')

# scale = 5

# if __name__ == '__main__':
#     full_group.scale(scale).draw()

#     #%% one inset that shows the whole stack
    
#     ZOOM = 4.5
#     ZOOM_CENTER = (-12.1, 5.25)    # in mm of the real part
#     ZOOM_POSITION = (-30, 98)      # on the page
    
#     s.zoom_inset((ZOOM_CENTER[0]*scale, ZOOM_CENTER[1]*scale), 2.5*scale,
#                  ZOOM_POSITION, ZOOM)
    
    
#     def in_zoom(x, y):
#         """Position of a point of the real part inside the inset."""
#         return (ZOOM_POSITION[0] + (x - ZOOM_CENTER[0])*scale*ZOOM,
#                 ZOOM_POSITION[1] + (y - ZOOM_CENTER[1])*scale*ZOOM)
    
    
#     #%% annotations
    
#     def callout(string, label_pos, target, side="right"):
#         """Label beside the drawing with a thin arrow to the target."""
#         halign = s.text.halign.left if side == "right" else s.text.halign.right
#         gap = -1.5 if side == "right" else 1.5
#         s.Label(label_pos, string, size=2, halign=halign).draw()
#         s.Arrow((label_pos[0] + gap, label_pos[1]), target, line_width=0.25, head_size=2.2).draw()
    
    
#     # right side, in the same order as the layers
#     stack = [("Cuprextit plate, copper side down", (-11.0, 6.0)),
#              ("etched copper: contact to the gold", (-10.9, 5.45)),
#              ("gold film", (-10.7, 5.383)),
#              ("Nuclepore membrane", (-10.5, 5.32)),
#              ("Kapton ring (insulation)", (-10.7, 5.212)),
#              ("aluminum film", (-10.4, 5.133)),
#              ("Mylar membrane", (-10.45, 5.065)),
#              ("brass electrode", (-10.36, 4.65)),
#              ("insulating plate", (-11.3, 4.3))]
#     rows = [37, 28, 17, 9, 0, -9, -17, -28, -37]
#     for (string, target), row in zip(stack, rows):
#         callout(string, (27, ZOOM_POSITION[1] + row), in_zoom(*target))
    
#     # group the films into the two membranes
#     for name, top, bottom in [("SS membrane", 20, 6), ("FS membrane", -6, -20)]:
#         x, y = 84, ZOOM_POSITION[1]
#         s.PathShape([(x, y+top), (x+2, y+top), (x+2, y+bottom), (x, y+bottom)]).draw()
#         s.Label((x+4, y+(top+bottom)/2), rf"\textbf{{{name}}}", size=2,
#                 halign=s.text.halign.left).draw()
    
#     callout("etched copper: contact to the aluminum", (-84, ZOOM_POSITION[1] + 14),
#             in_zoom(-13.7, 5.45), side="left")
#     callout("conductive silver glue", (-84, ZOOM_POSITION[1] - 8),
#             in_zoom(-13.7, 5.27), side="left")
    
#     # main drawing
#     s.Label((0, 2.5*scale), "brass electrode", size=2).draw()
#     callout("M3 screw", (112, 52), (20.2*scale, 7.8*scale))
#     s.DoubleArrowWithLabel((-10.5*scale, -5), (10.5*scale, -5), r"$21\,\mathrm{mm}$",
#                            size=2, side="right").draw()
#     s.PathShape(points=[(-10.5*scale, -5),
#                         (-10.5*scale, 25)],
#                 dashed=True).draw()
#     s.PathShape(points=[(10.5*scale, -5),
#                         (10.5*scale, 25)],
#                 dashed=True).draw()
#     s.Label((0, -20), "Cross-section. Film and membrane thicknesses are not to scale.",
#             size=1).draw()
    
#     s.DoubleArrowWithLabel((0*scale, 5*scale), 
#                            (0*scale, 45*scale), "40 mm").draw()
    
#     s.close('all')
#     s.show()

