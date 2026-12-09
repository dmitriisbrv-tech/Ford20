"""Low-poly vintage Ford #16 race car, generated from photos.

Coordinate system: Y up, car forward = +Z, ~4.2m long. Game-ready scale.
Outputs: car.glb (PBR, textured decals), car.obj + car.mtl, preview.png
"""
import math
import numpy as np
import trimesh
from trimesh.creation import box, cylinder, torus
from trimesh.transformations import rotation_matrix, translation_matrix
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals
from PIL import Image, ImageDraw, ImageFont

WHITE = [242, 240, 234, 255]
DARK = [22, 22, 22, 255]
METAL = [138, 143, 148, 255]
GREEN = [94, 112, 48, 255]
LEATHER = [58, 43, 32, 255]
GLASS = [184, 212, 224, 120]

scene = trimesh.Scene()


def mat(name, color, rough=0.5, metal_f=0.0, alpha=None):
    c = list(color)
    if alpha is not None:
        c[3] = alpha
    return PBRMaterial(
        name=name,
        baseColorFactor=c,
        metallicFactor=metal_f,
        roughnessFactor=rough,
        alphaMode="BLEND" if alpha is not None and alpha < 255 else "OPAQUE",
    )


MATS = {
    "body": mat("body", WHITE, 0.35, 0.05),
    "dark": mat("dark", DARK, 0.6, 0.1),
    "metal": mat("metal", METAL, 0.35, 0.9),
    "green": mat("green", GREEN, 0.5, 0.0),
    "leather": mat("leather", LEATHER, 0.8, 0.0),
    "glass": mat("glass", GLASS, 0.1, 0.0, alpha=120),
}


def add(mesh, mat_name, node):
    mesh.visual = TextureVisuals(material=MATS[mat_name])
    scene.add_geometry(mesh, node_name=node, geom_name=node)


def number_texture():
    img = Image.new("RGBA", (256, 256), (242, 240, 234, 255))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([8, 8, 248, 248], radius=28, outline=(94, 112, 48, 255), width=12)
    try:
        font = ImageFont.load_default(size=150)
    except TypeError:
        font = ImageFont.load_default()
    bb = d.textbbox((0, 0), "16", font=font)
    d.text((128 - (bb[2] - bb[0]) / 2 - bb[0], 128 - (bb[3] - bb[1]) / 2 - bb[1]),
           "16", font=font, fill=(30, 30, 30, 255))
    return img


def loft(rings, cap_start=True, cap_end=True):
    """Rings: list of (z, width, bottom_y, top_y). Rectangular section loft."""
    verts = []
    for z, w, b, t in rings:
        verts += [[-w / 2, b, z], [w / 2, b, z], [w / 2, t, z], [-w / 2, t, z]]
    faces = []
    for i in range(len(rings) - 1):
        a, b2 = i * 4, (i + 1) * 4
        for j in range(4):
            j2 = (j + 1) % 4
            faces.append([a + j, a + j2, b2 + j2])
            faces.append([a + j, b2 + j2, b2 + j])
    if cap_start:
        s = 0
        faces.append([s, s + 1, s + 2])
        faces.append([s, s + 2, s + 3])
    if cap_end:
        s = (len(rings) - 1) * 4
        faces.append([s, s + 2, s + 1])
        faces.append([s, s + 3, s + 2])
    m = trimesh.Trimesh(vertices=verts, faces=faces, process=True)
    trimesh.repair.fix_normals(m)
    return m


def place(mesh, **tf):
    out = mesh.copy()
    if "rot_x" in tf:
        out.apply_transform(rotation_matrix(math.radians(tf["rot_x"]), [1, 0, 0]))
    if "rot_y" in tf:
        out.apply_transform(rotation_matrix(math.radians(tf["rot_y"]), [0, 1, 0]))
    if "rot_z" in tf:
        out.apply_transform(rotation_matrix(math.radians(tf["rot_z"]), [0, 0, 1]))
    out.apply_translation(tf.get("pos", [0, 0, 0]))
    return out


# ---- Body: nose -> hood -> cowl -> cockpit dip -> boat tail ----
body = loft([
    (2.05, 0.62, 0.45, 0.80),
    (1.85, 0.80, 0.45, 0.98),
    (0.62, 1.05, 0.45, 1.06),
    (0.30, 1.05, 0.45, 0.92),
    (-0.28, 1.00, 0.45, 0.92),
    (-0.60, 1.00, 0.45, 0.98),
    (-1.60, 0.72, 0.50, 0.78),
    (-2.00, 0.42, 0.55, 0.64),
])
add(body, "body", "Body")

# ---- Grille, radiator shell, caps ----
add(place(box([0.56, 0.42, 0.03]), pos=[0, 0.62, 2.07]), "dark", "Grille")
add(place(box([0.66, 0.52, 0.06]), pos=[0, 0.62, 2.02]), "metal", "RadiatorShell")
add(place(cylinder(radius=0.045, height=0.12, sections=12), pos=[0, 0.90, 1.98]), "metal", "RadiatorCap")
add(place(cylinder(radius=0.05, height=0.05, sections=12), pos=[0, 0.83, -1.35]), "metal", "FuelCap")

# ---- Hood stripe ----
stripe = box([0.20, 0.02, 1.15])
add(place(stripe, rot_x=-5, pos=[0, 1.015, 1.22]), "dark", "HoodStripe")

# ---- Cockpit interior, seat, dashboard ----
add(place(box([0.86, 0.30, 0.50]), pos=[0, 0.68, 0.0]), "dark", "Cockpit")
add(place(box([0.52, 0.30, 0.14]), pos=[0, 0.92, -0.22]), "leather", "Seat")
add(place(box([0.90, 0.22, 0.06]), pos=[0, 0.98, 0.55]), "dark", "Dash")

# ---- Windshield ----
add(place(box([0.86, 0.34, 0.015]), rot_x=-12, pos=[0, 1.18, 0.66]), "glass", "Windshield")
for i, sx in enumerate([-0.42, 0.42]):
    add(place(cylinder(radius=0.015, height=0.34, sections=8), rot_x=12,
              pos=[sx, 1.05, 0.67]), "metal", f"WindshieldPost{i}")

# ---- Steering wheel ----
add(place(torus(major_radius=0.15, minor_radius=0.018, major_sections=20, minor_sections=8),
          rot_x=60, pos=[0.32, 1.05, 0.42]), "dark", "SteeringWheel")
add(place(cylinder(radius=0.015, height=0.25, sections=8), rot_x=60,
          pos=[0.32, 0.94, 0.46]), "metal", "SteeringColumn")

# ---- Number 16 plates ----
tex = number_texture()
plate_mat = PBRMaterial(name="number", baseColorFactor=[255, 255, 255, 255],
                        metallicFactor=0.0, roughnessFactor=0.5)
plate_mat.baseColorTexture = tex
for sx, side in [(-1, "L"), (1, "R")]:
    p = box([0.02, 0.42, 0.52])
    p.visual = TextureVisuals(image=tex, material=plate_mat)
    scene.add_geometry(place(p, pos=[sx * 0.535, 0.82, 0.02]),
                       node_name=f"Number{side}", geom_name=f"Number{side}")

# ---- Exhaust: side pipes + headers ----
for sx, side in [(-1, "L"), (1, "R")]:
    add(place(cylinder(radius=0.042, height=1.7, sections=10),
              pos=[sx * 0.60, 0.36, -0.35]), "metal", f"Exhaust{side}")
    for k in range(3):
        h = cylinder(radius=0.032, height=0.34, sections=8)
        add(place(h, rot_x=-35, pos=[sx * 0.58, 0.55, 1.10 - k * 0.22]),
            "metal", f"Header{side}{k}")

# ---- Wheels: tire, rim, spokes, hub ----
def wheel_spokes():
    spokes = []
    for k in range(10):
        s = cylinder(radius=0.011, height=0.50, sections=6)
        s.apply_transform(rotation_matrix(math.radians(k * 36), [1, 0, 0]))
        spokes.append(s)
    m = trimesh.util.concatenate(spokes)
    trimesh.repair.fix_normals(m)
    return m

tire = torus(major_radius=0.335, minor_radius=0.088, major_sections=24, minor_sections=10)
tire.apply_transform(rotation_matrix(math.pi / 2, [0, 1, 0]))
rim = cylinder(radius=0.27, height=0.14, sections=20)
rim.apply_transform(rotation_matrix(math.pi / 2, [0, 1, 0]))
hub = cylinder(radius=0.075, height=0.22, sections=10)
hub.apply_transform(rotation_matrix(math.pi / 2, [0, 1, 0]))
spokes = wheel_spokes()
spokes.apply_transform(rotation_matrix(math.pi / 2, [0, 1, 0]))

WHEEL_POS = {
    "FL": [-0.82, 0.42, 1.32], "FR": [0.82, 0.42, 1.32],
    "RL": [-0.82, 0.42, -1.28], "RR": [0.82, 0.42, -1.28],
}
for name, pos in WHEEL_POS.items():
    add(place(tire, pos=pos), "dark", f"Tire{name}")
    add(place(rim, pos=pos), "metal", f"Rim{name}")
    add(place(spokes, pos=pos), "metal", f"Spokes{name}")
    add(place(hub, pos=pos), "metal", f"Hub{name}")

scene.export("/workspace/ford16/car.glb")
scene.export("/workspace/ford16/car.obj")

print("geometries:", len(scene.geometry))
print("triangles:", sum(g.faces.shape[0] for g in scene.geometry.values()))
print("bounds:", np.round(scene.bounds, 2).tolist())
