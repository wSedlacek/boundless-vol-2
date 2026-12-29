"""Extruded HOME Menu emblems, all surfaces sharing one texture and draw call."""
import math

# Original sheet dimensions and ball centre/radius before texture packing.
EMBLEMS = {
    "boundless": (928, 444, 119, 54, 43),
    "black2": (948, 355, 116, 55, 43),
    "white2": (948, 363, 133, 55, 43),
}

# Clockwise outer silhouettes in atlas pixels.
BASE = {
    "boundless": [(4,32),(13,18),(21,19),(23,8),(31,3),(39,5),(45,13),(44,21),
                  (226,31),(228,48),(234,51),(241,59),(252,59),(235,82),
                  (249,82),(243,90),(246,94),(238,106),(191,104),(178,118),(85,124),(78,116),(77,103),(6,111),
                  (13,66),(4,59)],
    "black2": [(4,41),(13,23),(20,25),(23,11),(31,4),(39,9),(43,25),(85,28),
               (87,56),(96,56),(113,29),(131,29),(137,43),(149,31),(207,33),
               (210,29),(230,24),(239,37),(254,37),(235,69),(248,67),(239,82),
               (245,91),(235,103),(192,107),(185,94),(173,114),(78,123),(67,114),
               (66,99),(10,104),(4,94)],
    "white2": [(4,36),(14,22),(24,24),(26,11),(34,4),(42,8),(48,25),(94,27),
               (96,39),(100,28),(206,31),(210,27),(229,23),(239,36),(254,36),
               (235,68),(248,65),(238,81),(244,90),(234,101),(191,106),(186,93),
               (174,114),(79,124),(68,114),(65,100),(17,104),(11,91)],
}

def unwritten():
    # Bow the lettering toward the viewer. The enamel signature sits above the wordmark.
    positions, normals, uv, indices = [], [], [], []
    for row, v in enumerate((0, .32, .56, .66, .82, 1)):
        for col in range(13):
            u = col / 12
            x = 2*u - 1
            z = .65*(1-x*x) + .42*max(0, 1-abs(v-.82)/.26)
            positions.extend((7.7*x, (.5-v)*6.75 + .6, z))
            normals.extend((.17*x, 0, 1))
            uv.extend((u,v))
            if row and col:
                i = row*13+col
                indices.extend((i-1,i,i-13,i-1,i-13,i-14))
    return positions, normals, uv, indices


def geometry(emblem):
    if emblem == "unwritten":
        return unwritten()
    width, height, cx, cy, radius = EMBLEMS[emblem]
    scale = 14.4 / width
    positions, normals, uv, indices = [], [], [], []

    # Keep the original continuous textured face. Concentrate the grid at
    # the dome and raise the centre of the painted wordmark above its rim.
    def knots(center, limit):
        return [0] + [center + radius*i/3 for i in range(-3, 4)] + [limit]

    xs = sorted(knots(cx, width) + [width*.55, width*.88])
    ys = sorted(knots(cy, height) + [height*.55, height*.76])
    for row, y in enumerate(ys):
        for col, x in enumerate(xs):
            u, v = x/width, y/height
            dome = math.sqrt(max(0, radius**2 - (x-cx)**2 - (y-cy)**2))
            rise = .34 * min(1, 6*u, 7*(1-u), 3*v, 4*(1-v))
            if dome:
                rise = .34 * min(1, 6*cx/width, 3*cy/height)
            positions.extend(((u-.5)*14.4, (.5-v)*height*scale, rise+dome*scale))
            normals.extend((0, 0, 1))
            uv.extend((u, v))
            if row and col:
                br = row*len(xs) + col
                tr = br-len(xs)
                indices.extend((br-1, br, tr, br-1, tr, tr-1))

    # Two vertices per contour point. Continue the rim into the relief,
    # sharing each edge between neighbouring side faces.
    outline = BASE[emblem]
    start = len(positions)//3
    for i, (x, y) in enumerate(outline):
        prev, nxt = outline[i-1], outline[(i+1) % len(outline)]
        def direction(a, b):
            dx = (b[0]-a[0])*width/256
            dy = (b[1]-a[1])*height/128
            length = math.hypot(dx, dy)
            return dx/length, dy/length

        dx, dy = (a+b for a,b in zip(direction(prev, (x,y)), direction((x,y), nxt)))
        length = math.hypot(dx, dy)
        shade = 12.5 + 4*dx/length
        for z in (.34 * min(1, 6*x/256, 7*(1-x/256), 3*y/128, 4*(1-y/128)), -1.05):
            positions.extend(((x/256-.5)*14.4, (.5-y/128)*height*scale, z))
            normals.extend((dy/length, dx/length, 0))
            uv.extend((shade/256, 50.5/128))
        a = start + 2*i
        b = start + 2*((i+1) % len(outline))
        indices.extend((a,b,b+1,a,b+1,a+1))
    return positions, normals, uv, indices
