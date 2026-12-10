"""Build the uploaded Christmas scene for the web; source stays unchanged."""
from pathlib import Path
import math
import bpy

ROOT = Path(__file__).resolve().parents[1]
source_path = ROOT / "blender" / "cay_thong_uoc_nguyen_blender.py"
source = source_path.read_text(encoding="utf-8")
assert source.rstrip().endswith("main()")
source = source.rstrip()[:-len("main()")]
# The original logs a failed geometry step and continues. A web build must fail instead.
old = "            traceback.print_exc()\n    apply_time_of_day(tod)"
assert source.count(old) == 1
source = source.replace(old, "            raise\n    apply_time_of_day(tod)")
ns = {"__name__": "wishtree_generator", "__file__": str(source_path)}
exec(compile(source, str(source_path), "exec"), ns)
# Train steam uses a shared mesh that must exist before building the train.
original_train = ns["build_train"]
def train_with_smoke(preset):
    ns["build_smoke_template"]()
    original_train(preset)
ns["build_train"] = train_with_smoke
# Keep source geometry but choose the mobile-conscious preview only via web settings.
ns.update(EXPORT_DIR=str(ROOT), EXPORT_LIGHTS=False, USE_DRACO=False)
scene = ns["build_scene"]("ULTRA", "NIGHT")
g = ns["G"]
tree = g["groups"]["tree"]
tree.name = "TreeRotatingRoot"
# Decorations on the branches rotate with the tree; floor decorations stay with the village.
for obj in list(g["cols"]["decor"].objects):
    if obj.name.startswith(("TreeLights_", "TreeStar", "Ornament_", "CandyCane_")):
        obj.parent = tree
    elif obj.name.startswith("WishTag_"):
        # The website populates actual wishes at these anchors, not sample paper tags.
        bpy.data.objects.remove(obj, do_unlink=True)
g["groups"]["anchors"].parent = tree
# Match the procedural string positions with empty nodes for cheap sprite glow.
for si in range(g["P"]["strings"]):
    n = g["P"]["string_pts"]
    turns = 7.5 + si * 1.5
    for i in range(1, n, 3):
        t = i / n
        z = ns["lerp"](ns["TREE_H"] - 1.3, 1.9, t)
        a = turns * 2 * math.pi * t + si * math.pi
        rad = ns["tree_radius_at"](z + .35) * .93 + .05
        o = bpy.data.objects.new(f"LightAnchor_{si:02d}_{i:03d}", None)
        g["cols"]["anchors"].objects.link(o)
        o.parent = tree
        o.location = (rad*math.cos(a), rad*math.sin(a), z-.06)
# Browser retains its live sky and snowfall, avoiding duplicate effects and enormous far geometry.
for obj in list(g["cols"]["env"].objects):
    if obj.name.startswith(("Sky_", "Cloud_")):
        bpy.data.objects.remove(obj, do_unlink=True)
for obj in list(g["cols"]["anim"].objects):
    if obj.name.startswith("Snowfall_"):
        bpy.data.objects.remove(obj, do_unlink=True)
scene.frame_set(1)
output = ROOT / "wishtree_ultra.glb"
if output.exists():
    output.unlink()
ns["export_glb"](scene, "ULTRA")
if not output.is_file() or output.stat().st_size < 100_000:
    raise RuntimeError("GLB export missing or incomplete")
print("WEB_GLB:", output, output.stat().st_size)
