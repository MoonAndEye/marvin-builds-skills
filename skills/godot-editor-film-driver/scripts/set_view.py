#!/usr/bin/python3
"""Set the editor's 3D view for a scene before the editor is started (edits the scene's editstate file).
usage: set_view.py <project dir> <scene res path e.g. tests/test.tscn> x y z x_rot y_rot distance [gizmo_on]
x_rot / y_rot are radians as the editor stores them (x_rot = pitch down, y_rot = yaw)."""
import sys, re, glob, os
proj, scene = sys.argv[1], sys.argv[2]
x, y, z, xr, yr, dist = map(float, sys.argv[3:9])
gizmo = len(sys.argv) > 9 and sys.argv[9] == "gizmo_on"
files = glob.glob(os.path.join(proj, ".godot/editor", os.path.basename(scene) + "-editstate-*.cfg"))
assert len(files) == 1, files
s = open(files[0]).read()
i = s.index('"viewports": [{')
j = s.index('}', i)
blk = s[i:j]
def setv(b, key, val):
    return re.sub(r'"%s": [^\n]*?(,?)\n' % key, lambda m: '"%s": %s%s\n' % (key, val, m.group(1)), b, count=1)
blk = setv(blk, "distance", repr(dist))
blk = setv(blk, "position", "Vector3(%r, %r, %r)" % (x, y, z))
blk = setv(blk, "x_rotation", repr(xr))
blk = setv(blk, "y_rotation", repr(yr))
blk = setv(blk, "transform_gizmo", "true" if gizmo else "false")
open(files[0], "w").write(s[:i] + blk + s[j:])
print("view set:", files[0].split("/")[-1], x, y, z, xr, yr, dist, "gizmo", gizmo)
