"""Scene uji Blender: jalan raya siang sederhana gaya proyek Crazy Diamond.
Bidang aspal + trotoar, kotak bangunan/ruko, karakter bean sederhana,
matahari siang. Render 1 frame 540x960 Eevee (fallback Workbench dicoba
dari CLI bila Eevee gagal tanpa GPU).
"""
import bpy
import math
import os
import sys
import time

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test-frame.png")
ENGINE = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "BLENDER_EEVEE_NEXT"
SAMPLES = int(sys.argv[sys.argv.index("--") + 2]) if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 2 else 64

# Bersihkan scene bawaan
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def mat(name, rgb, rough=0.9):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    return m


def box(name, loc, scale, material, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        mod = ob.modifiers.new("bev", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    ob.data.materials.append(material)
    return ob


M_ASPHALT = mat("aspal", (0.16, 0.16, 0.18))
M_SIDEWALK = mat("trotoar", (0.55, 0.53, 0.50))
M_LINE = mat("marka", (0.95, 0.85, 0.30))
M_BUILD = [mat(f"bangunan{i}", c) for i, c in enumerate(
    [(0.85, 0.62, 0.45), (0.62, 0.72, 0.85), (0.88, 0.80, 0.62), (0.70, 0.55, 0.60)])]
M_ROOF = mat("atap", (0.45, 0.25, 0.20))
M_SKIN = mat("kulit", (0.96, 0.80, 0.66), 0.6)
M_SHIRT = mat("baju", (0.20, 0.45, 0.85), 0.7)
M_PANTS = mat("celana", (0.25, 0.25, 0.35), 0.7)
M_BLACK = mat("hitam", (0.05, 0.05, 0.05), 0.5)
M_GLOW = mat("glow", (1.0, 0.55, 0.85), 0.3)
M_GLOW.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1.0, 0.45, 0.80, 1.0)
M_GLOW.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 2.0

# Jalan: aspal + trotoar + marka putus-putus
box("aspal", (0, 0, -0.05), (6, 30, 0.05), M_ASPHALT)
box("trotoar-kiri", (-4.2, 0, 0.06), (1.2, 30, 0.12), M_SIDEWALK)
box("trotoar-kanan", (4.2, 0, 0.06), (1.2, 30, 0.12), M_SIDEWALK)
for i in range(-6, 7):
    box(f"marka{i}", (0, i * 4.0, 0.01), (0.12, 1.0, 0.01), M_LINE)

# Bangunan/ruko dua sisi jalan
for side in (-1, 1):
    for i in range(5):
        h = 3.0 + (i % 3) * 1.6
        y = -14 + i * 7.0
        box(f"ruko{side}_{i}", (side * 8.5, y, h), (3.0, 3.2, h), M_BUILD[i % 4], bevel=0.05)
        box(f"atap{side}_{i}", (side * 8.5, y, h * 2 + 0.25), (3.3, 3.5, 0.25), M_ROOF)

# Tiang lampu sederhana
for i, y in enumerate((-10, 0, 10)):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.07, depth=4.5, location=(-3.4, y, 2.25))
    bpy.context.object.data.materials.append(M_BLACK)
    box(f"lampu{i}", (-2.9, y, 4.5), (0.55, 0.12, 0.08), M_BLACK)

# Karakter bean sederhana di trotoar kanan, menghadap kamera
cx, cy = 3.2, -1.5
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.42, location=(cx, cy, 1.55))
head = bpy.context.object
head.scale = (1.0, 0.92, 1.08)
bpy.ops.object.transform_apply(scale=True)
head.data.materials.append(M_SKIN)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.50, location=(cx, cy, 0.82))
body = bpy.context.object
body.scale = (0.88, 0.78, 1.05)
bpy.ops.object.transform_apply(scale=True)
body.data.materials.append(M_SHIRT)
for s in (-1, 1):  # kaki
    bpy.ops.mesh.primitive_cylinder_add(radius=0.13, depth=0.55, location=(cx + s * 0.20, cy, 0.28))
    bpy.context.object.data.materials.append(M_PANTS)
    # lengan, satu terangkat dengan glow di tangan
    ang = math.radians(50) if s > 0 else math.radians(-15)
    bpy.ops.mesh.primitive_cylinder_add(
        radius=0.11, depth=0.62,
        location=(cx + s * 0.55, cy - 0.10, 1.02 if s > 0 else 0.85),
        rotation=(0, s * ang, 0))
    bpy.context.object.data.materials.append(M_SKIN)
for s in (-1, 1):  # mata
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.055, location=(cx + s * 0.16, cy - 0.38, 1.62))
    bpy.context.object.data.materials.append(M_BLACK)
# Glow kristal pink di tangan terangkat
bpy.ops.mesh.primitive_ico_sphere_add(radius=0.20, location=(cx + 0.85, cy - 0.10, 1.32))
bpy.context.object.data.materials.append(M_GLOW)

# Serpihan batu melayang (setup kekacauan balistik)
for i in range(14):
    x = 1.2 + (i % 5) * 0.55
    y = -3.5 + (i // 5) * 1.4
    z = 0.4 + (i % 4) * 0.45
    bpy.ops.mesh.primitive_ico_sphere_add(radius=0.10 + (i % 3) * 0.05, location=(x, y, z))
    bpy.context.object.data.materials.append(M_SIDEWALK)

# Matahari siang + langit
bpy.ops.object.light_add(type="SUN", location=(8, -6, 14), rotation=(math.radians(48), 0, math.radians(35)))
sun = bpy.context.object
sun.data.energy = 4.5
world = bpy.data.worlds.new("langit")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.78, 0.95, 1.0)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.7

# Kamera vertikal menghadap karakter + jalan
bpy.ops.object.camera_add(location=(3.4, -9.5, 2.6), rotation=(math.radians(84), 0, math.radians(2)))
scene.camera = bpy.context.object
scene.camera.data.lens = 32

scene.render.engine = ENGINE
scene.render.resolution_x = 540
scene.render.resolution_y = 960
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = OUT
scene.render.film_transparent = False
if ENGINE == "BLENDER_EEVEE_NEXT":
    scene.eevee.taa_render_samples = SAMPLES
elif ENGINE == "CYCLES":
    scene.cycles.samples = SAMPLES
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = True

print(f"ENGINE={ENGINE} objects={len(bpy.data.objects)}")
t0 = time.time()
bpy.ops.render.render(write_still=True)
print(f"RENDER_SECONDS={time.time() - t0:.2f}")
print(f"OUT={OUT}")
