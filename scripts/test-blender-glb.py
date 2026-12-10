"""Validate the generated binary glTF before accepting it into the web branch."""
import json
import struct
import sys
from pathlib import Path

path = Path(sys.argv[1] if len(sys.argv) > 1 else "wishtree_ultra.glb")
raw = path.read_bytes()
magic, version, total = struct.unpack_from("<4sII", raw)
assert (magic, version, total) == (b"glTF", 2, len(raw))
assert 100_000 < len(raw) <= 40 * 1024 * 1024, "GLB exceeds web size budget"
n, typ = struct.unpack_from("<I4s", raw, 12)
assert typ == b"JSON"
doc = json.loads(raw[20:20+n])
nodes = doc["nodes"]
by_name = {v.get("name"): i for i, v in enumerate(nodes)}
def descendants(index):
    result = {index}
    for child in nodes[index].get("children", []):
        result.update(descendants(child))
    return result
tree = descendants(by_name["TreeRotatingRoot"])
village = descendants(by_name["Group_Environment"])
assert not tree.intersection(village)
assert by_name["Train_Pivot"] not in tree
names = [nodes[i].get("name", "") for i in tree]
assert sum(n.startswith("WishAnchor_") for n in names) == 36
assert sum(n.startswith("LightAnchor_") for n in names) == 104
assert any(n.startswith("Tree_Foliage") for n in names)
assert any(n.startswith("TreeStar") for n in names)
assert any(nodes[i].get("name", "").startswith("House_") for i in village)
assert any(c["target"].get("node") == by_name["Train_Pivot"]
           for a in doc.get("animations", []) for c in a["channels"]), "Train animation missing"
assert all(not b.get("uri") for b in doc.get("buffers", [])), "External buffer"
assert all(not i.get("uri") for i in doc.get("images", [])), "External image"
print(f"PASS: {len(raw)/1048576:.2f} MiB, {len(nodes)} nodes, {len(doc.get('animations', []))} clips")
