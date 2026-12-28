# -*- coding: utf-8 -*-
"""
Created on Mon Aug 17 22:46:44 2026

@author: balazs
"""

# try:
#     %matplotlib tk
#     pass
# except:
#     pass

import sketcher as s

s.initiate_canvas()

# points = [(0, 0),
#           (20, 0),
#           (20, 5),
#           (15, 5),
#           (15, 65),
#           (20, 65),
#           (20, 70),
#           (0, 70),
#           (0, 65),
#           (5, 65),
#           (5, 5),
#           (0, 5),
#           (0, 0)]

points = [(5, 5),
          (0, 5),
          (0, 0)]

points += s.reflect_points(points, (10, 0), (10, 70))
points += s.reflect_points(points, (0, 35), (20, 35))

path = s.PathShape(points=points, closed=True)
path.draw()

path2 = path.reflect((25, 0), (25, 70))
path2 = path2.translate(*[-p for p in path2.get_bounding_box()[:2]])
path2.fill_color = s.Color.red
path2.line_color = s.Color.orange_dark
path2.rotate(30, [10, 35])
path2.draw()

s.show()