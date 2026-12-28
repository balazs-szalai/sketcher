# -*- coding: utf-8 -*-
"""
Created on Wed Dec 23 21:23:02 2026

@author: balazs
"""

import sketcher as s

s.initiate_canvas(dpi=150)

COMMON_LINE_WIDTH = 0.08

METAL = 0.035   # drawn thickness of the metal films
POLYMER = 0.09  # drawn thickness of the plastic membranes

KAPTON = 0.125  # drawn thickness of the Kapton ring

# Kapton ring: from the edge of the opening to just outside the SS membrane (mm)
KAPTON_INNER = 10.5
KAPTON_OUTER = 13.5

PLATE_COLOR = s.Color.yellow_light  # Cuprextit and insulating plate
GLUE_COLOR = s.color.rgb(0.70, 0.70, 0.68)
MEMBRANE_COLOR = s.Color.blue_light
KAPTON_COLOR = s.color.rgb(0.90, 0.52, 0.08)

full_group = s.Group()


#%% brass backplate

points = [(-22, 0),
          (22, 0),
          (22, 4),
          (10.5, 4),
          (10.5, 5),
          (-10.5, 5),
          (-10.5, 4),
          (-22, 4)]


brass_electrode = s.PathShape(points=points, closed=True)
brass_electrode.line_width = COMMON_LINE_WIDTH
brass_electrode.fill_color = s.Color.brass

screw_hole_left = s.HoleSection(position=(-18, 4),
                                diameter=3,
                                pitch=0.5,
                                height=4,
                                width=6,
                                block=False)
screw_hole_left.fill_color = s.Color.brass
screw_hole_right = screw_hole_left.copy().translate(36, 0)

full_group.add(brass_electrode, screw_hole_left, screw_hole_right)

#%% isolation plate bottom

points = [(-25, 4),
          (-10.5, 4),
          (-10.5, 5),
          (-25, 5)]

plate_left = s.PathShape(points = points, closed = True)
plate_left.line_width = COMMON_LINE_WIDTH
plate_left.fill_color = PLATE_COLOR

plate_right = plate_left.copy().reflect((0, 0), (0, 10))

hole_left = s.HoleSection(position=(-18, 5),
                          height=1,
                          hatch_spacing=None,
                          block = False)
hole_left.fill_color = PLATE_COLOR

hole_right = hole_left.copy().translate(36, 0)

bare_plate = s.Group(plate_left, plate_right, hole_left, hole_right)

full_group.add(bare_plate)

#%% cuprextit plate

plate_base = bare_plate.copy().translate(0, 1.5)

layer_width = 0.1
layer_y_pos = 5.5

points = [(-25, layer_y_pos),
          (-25, layer_y_pos-layer_width),
          (-20, layer_y_pos-layer_width),
          (-20, layer_y_pos)]

cu_left_most = s.PathShape(points=points, closed=True)

points = [(-16, layer_y_pos),
          (-16, layer_y_pos-layer_width),
          (-13.5, layer_y_pos-layer_width),
          (-13.5, layer_y_pos)]

cu_left_mid = s.PathShape(points=points, closed=True)

points = [(-12, layer_y_pos),
          (-12, layer_y_pos-layer_width),
          (-10.5, layer_y_pos-layer_width),
          (-10.5, layer_y_pos)]

cu_mid = s.PathShape(points=points, closed=True)

copper_layer = s.Group(cu_left_most, cu_left_mid, cu_mid)
copper_layer.add(copper_layer.copy().reflect((0, 0), (0, 10)))
copper_layer.fill_color = s.Color.copper
copper_layer.line_width = 0

cuprextit_plate = s.Group(copper_layer, plate_base)

full_group.add(cuprextit_plate)

#%% SS membrane

layer_width = METAL
layer_y_pos = 5.4

points = [(-12, layer_y_pos),
          (-12, layer_y_pos-layer_width),
          (12, layer_y_pos-layer_width),
          (12, layer_y_pos)]

gold_layer = s.PathShape(points=points, closed=True)
gold_layer.fill_color = s.Color.gold

points = [(-12, layer_y_pos-METAL),
          (-12, layer_y_pos-METAL-POLYMER),
          (12, layer_y_pos-METAL-POLYMER),
          (12, layer_y_pos-METAL)]

membrane = s.PathShape(points=points, closed=True)
membrane.fill_color = MEMBRANE_COLOR

SS_membrane = s.Group(membrane, gold_layer)
SS_membrane.line_width = 0

full_group.add(SS_membrane)

#%% FS membrane

layer_width = METAL
layer_y_pos = 5.15

points = [(-16, layer_y_pos),
          (-16, layer_y_pos-layer_width),
          (16, layer_y_pos-layer_width),
          (16, layer_y_pos)]

al_mid = s.PathShape(points=points, closed=True)

points = [(-22, layer_y_pos),
          (-22, layer_y_pos-layer_width),
          (-20, layer_y_pos-layer_width),
          (-20, layer_y_pos)]

al_left = s.PathShape(points=points, closed=True)
al_right = al_left.copy().reflect((0,0), (0,10))

al_layer = s.Group(al_left, al_mid, al_right)
al_layer.fill_color = s.Color.aluminum

# same outline as the aluminum, stretched to the thickness of the mylar
membrane = al_layer.copy()
membrane.scale((1, POLYMER/METAL), pivot=(0, layer_y_pos)).translate(0, -METAL)
membrane.fill_color = MEMBRANE_COLOR

FS_membrane = s.Group(membrane, al_layer)
FS_membrane.line_width = 0

full_group.add(FS_membrane)

#%% kapton ring

# lies on the FS membrane and keeps the edge of the SS membrane away from it
layer_y_pos = 5.15 + KAPTON

points = [(-KAPTON_OUTER, layer_y_pos),
          (-KAPTON_OUTER, layer_y_pos-KAPTON),
          (-KAPTON_INNER, layer_y_pos-KAPTON),
          (-KAPTON_INNER, layer_y_pos)]

kapton_left = s.PathShape(points=points, closed=True)
kapton_right = kapton_left.copy().reflect((0, 0), (0, 10))

kapton_ring = s.Group(kapton_left, kapton_right)
kapton_ring.fill_color = KAPTON_COLOR
kapton_ring.line_width = 0

full_group.add(kapton_ring)

#%% silver glue

layer_width = 0.25
layer_y_pos = 5.4

points = [(-22, layer_y_pos),
          (-22, layer_y_pos-layer_width),
          (-20, layer_y_pos-layer_width),
          (-20, layer_y_pos)]

ag_left_most = s.PathShape(points=points, closed=True)

points = [(-16, layer_y_pos),
          (-16, layer_y_pos-layer_width),
          (-13.5, layer_y_pos-layer_width),
          (-13.5, layer_y_pos)]

ag_left_mid = s.PathShape(points=points, closed=True)

ag_layer = s.Group(ag_left_most, ag_left_mid)
ag_layer.add(ag_layer.copy().reflect((0, 0), (0, 10)))
ag_layer.fill_color = GLUE_COLOR
ag_layer.line_width = 0

full_group.add(ag_layer)

#%% screws

screw_left = s.CheeseHeadScrew(position=(-18, 6.5),
                               length=30,
                               diameter=3,
                               pitch=0.5,
                               head_diameter=5.5,
                               head_height=2.0)
screw_left.fill_color = s.Color.brass

screw_right = screw_left.copy().translate(36, 0)

full_group.add(screw_left, screw_right)

scale = 5

if __name__ == '__main__':
    full_group.scale(scale).draw()

    #%% one inset that shows the whole stack
    
    ZOOM = 4.5
    ZOOM_CENTER = (-12.1, 5.25)    # in mm of the real part
    ZOOM_POSITION = (-30, 98)      # on the page
    
    s.zoom_inset((ZOOM_CENTER[0]*scale, ZOOM_CENTER[1]*scale), 2.5*scale,
                 ZOOM_POSITION, ZOOM)
    
    
    def in_zoom(x, y):
        """Position of a point of the real part inside the inset."""
        return (ZOOM_POSITION[0] + (x - ZOOM_CENTER[0])*scale*ZOOM,
                ZOOM_POSITION[1] + (y - ZOOM_CENTER[1])*scale*ZOOM)
    
    
    #%% annotations
    
    def callout(string, label_pos, target, side="right"):
        """Label beside the drawing with a thin arrow to the target."""
        halign = s.text.halign.left if side == "right" else s.text.halign.right
        gap = -1.5 if side == "right" else 1.5
        s.Label(label_pos, string, size=2, halign=halign).draw()
        s.Arrow((label_pos[0] + gap, label_pos[1]), target, line_width=0.25, head_size=2.2).draw()
    
    
    # right side, in the same order as the layers
    stack = [("Cuprextit plate, copper side down", (-11.0, 6.0)),
             ("etched copper: contact to the gold", (-10.9, 5.45)),
             ("gold film", (-10.7, 5.383)),
             ("Nuclepore membrane", (-10.5, 5.32)),
             ("Kapton ring (insulation)", (-10.7, 5.212)),
             ("aluminum film", (-10.4, 5.133)),
             ("Mylar membrane", (-10.45, 5.065)),
             ("brass electrode", (-10.36, 4.65)),
             ("insulating plate", (-11.3, 4.3))]
    rows = [37, 28, 17, 9, 0, -9, -17, -28, -37]
    for (string, target), row in zip(stack, rows):
        callout(string, (27, ZOOM_POSITION[1] + row), in_zoom(*target))
    
    # group the films into the two membranes
    for name, top, bottom in [("SS membrane", 20, 6), ("FS membrane", -6, -20)]:
        x, y = 84, ZOOM_POSITION[1]
        s.PathShape([(x, y+top), (x+2, y+top), (x+2, y+bottom), (x, y+bottom)]).draw()
        s.Label((x+4, y+(top+bottom)/2), rf"\textbf{{{name}}}", size=2,
                halign=s.text.halign.left).draw()
    
    callout("etched copper: contact to the aluminum", (-84, ZOOM_POSITION[1] + 14),
            in_zoom(-13.7, 5.45), side="left")
    callout("conductive silver glue", (-84, ZOOM_POSITION[1] - 8),
            in_zoom(-13.7, 5.27), side="left")
    
    # main drawing
    s.Label((0, 2.5*scale), "brass electrode", size=2).draw()
    callout("M3 screw", (112, 52), (20.2*scale, 7.8*scale))
    s.DoubleArrowWithLabel((-10.5*scale, -5), (10.5*scale, -5), r"$21\,\mathrm{mm}$",
                           size=2, side="right").draw()
    s.PathShape(points=[(-10.5*scale, -5),
                        (-10.5*scale, 25)],
                dashed=True).draw()
    s.PathShape(points=[(10.5*scale, -5),
                        (10.5*scale, 25)],
                dashed=True).draw()
    s.Label((0, -20), "Cross-section. Film and membrane thicknesses are not to scale.",
            size=1).draw()
    
    s.close('all')
    s.show()
    # s.write_pdf('double_membrane_sensor')