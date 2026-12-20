# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Blender side of render_cover.py (run by it: blender -b --factory-startup -P cover_blender.py -- ...).

figure: Workbench, the car coloured by the mapped Cp (exact colour-map colours, Standard view
        transform), the flow lines as tubes coloured by speed, dark background. No retouching.
art:    Cycles layers sharing one camera per frame: beauty (paint, carbon, rubber, transparent
        background with a shadow catcher), pressure (Cp colours as emission), flow (emission
        tubes, the car as a holdout so lines behind it are hidden). Merging happens afterwards
        in render_cover.py.
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
MODE, OUT, SCALE = argv[0], Path(argv[1]), float(argv[2])
VIEWS_ONLY = None
if "--views" in argv:
    VIEWS_ONLY = argv[argv.index("--views") + 1].split(",")

# Frames: (camera location, look-at point, focal length mm, shift_y) per view and shape.
# Portrait keeps its top third clear: the car sits in the lower two thirds (shift_y > 0).
FRAMES = {
    "threequarter_portrait": dict(res=(4000, 6000), loc=(-5.6, -6.3, 2.7), look=(1.6, 0.0, 0.35), lens=40, shift=(0.0, 0.16)),
    "threequarter_landscape": dict(res=(6000, 3375), loc=(-6.0, -6.7, 2.8), look=(1.8, 0.0, 0.30), lens=40, shift=(0.0, 0.0)),
    "side_portrait": dict(res=(4000, 6000), loc=(2.0, -13.0, 0.60), look=(2.0, 0.0, 0.60), lens=45, shift=(0.0, 0.16)),
    "side_landscape": dict(res=(6000, 3375), loc=(2.6, -12.5, 0.50), look=(2.6, 0.0, 0.45), lens=40, shift=(0.0, 0.0)),
}
BG = (0.012, 0.013, 0.015)          # linear; very dark grey, close to the far ground
# Workbench shades the ground plane down to about sRGB (5, 6, 8); the figure's world uses that
# value so the horizon does not show as a grey band (measured on the first draft, 2026-12-06).
FIG_BG = (0.0015, 0.0018, 0.0024)
TUBE_R = {"figure": 0.006, "art": 0.007}
X_CLIP = (-2.6, 10.5)


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def make_mesh(name, v, f, rgb=None, smooth_angle=None):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", np.ascontiguousarray(v, np.float32).ravel())
    me.loops.add(f.size)
    me.loops.foreach_set("vertex_index", np.ascontiguousarray(f, np.int32).ravel())
    me.polygons.add(len(f))
    me.polygons.foreach_set("loop_start", np.arange(0, f.size, 3, dtype=np.int32))
    me.update(calc_edges=True)
    if rgb is not None:
        a = me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
        rgba = np.concatenate([rgb, np.ones((len(rgb), 1), np.float32)], 1)
        a.data.foreach_set("color", rgba.ravel())
        me.color_attributes.active_color = a
        me.color_attributes.render_color_index = 0
    if smooth_angle is not None:
        # display normals only: smooth across faces meeting at under smooth_angle, sharp above
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(smooth_angle))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def tubes(points, offsets, rgb, r, sides=6):
    """Polylines to one tube mesh with per-vertex colours (no resampling, no smoothing)."""
    V, F, C = [], [], []
    base = 0
    ang = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    for a, b in zip(offsets[:-1], offsets[1:]):
        P, col = points[a:b].astype(np.float64), rgb[a:b]
        keep = (P[:, 0] > X_CLIP[0]) & (P[:, 0] < X_CLIP[1])
        P, col = P[keep], col[keep]
        if len(P) < 3:
            continue
        T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
        up = np.where(np.abs(T[:, 2:3]) > 0.9, [[1.0, 0, 0]], [[0, 0, 1.0]])
        N = np.cross(T, up)
        N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
        B = np.cross(T, N)
        ring = P[:, None, :] + r * (np.cos(ang)[None, :, None] * N[:, None, :] + np.sin(ang)[None, :, None] * B[:, None, :])
        n = len(P)
        V.append(ring.reshape(-1, 3))
        C.append(np.repeat(col, sides, axis=0))
        i = np.arange(n - 1)[:, None] * sides
        j = np.arange(sides)[None, :]
        q0, q1 = base + i + j, base + i + (j + 1) % sides
        q2, q3 = q1 + sides, q0 + sides
        F.append(np.stack([q0, q1, q2], -1).reshape(-1, 3))
        F.append(np.stack([q0, q2, q3], -1).reshape(-1, 3))
        base += n * sides
    return np.vstack(V), np.vstack(F), np.vstack(C)


def look_at(cam, target):
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def set_camera(name):
    fr = FRAMES[name]
    sc = bpy.context.scene
    cam = bpy.data.objects.get("cam") or bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    cam.location = fr["loc"]
    look_at(cam, fr["look"])
    cam.data.lens = fr["lens"]
    cam.data.sensor_width = 36.0
    cam.data.sensor_fit = "AUTO"            # the longer side of the frame spans the 36 mm sensor
    cam.data.shift_x, cam.data.shift_y = fr["shift"]
    cam.data.clip_start, cam.data.clip_end = 0.1, 1000.0
    sc.camera = cam
    sc.render.resolution_x = int(round(fr["res"][0] * SCALE))
    sc.render.resolution_y = int(round(fr["res"][1] * SCALE))
    sc.render.resolution_percentage = 100
    return {"location": list(fr["loc"]), "look_at": list(fr["look"]), "lens_mm": fr["lens"], "sensor_mm": 36.0,
            "sensor_fit": cam.data.sensor_fit, "shift": list(fr["shift"]), "resolution": [sc.render.resolution_x, sc.render.resolution_y]}


def view_transform(name):
    vs = bpy.context.scene.view_settings
    for cand in (name, name.title()):
        try:
            vs.view_transform = cand
            return
        except TypeError:
            pass


def load():
    car = np.load(OUT / "car.npz")
    objs = {}
    for k in ("body", "wheel_front", "wheel_rear"):
        objs[k] = make_mesh(k, car[f"{k}_v"], car[f"{k}_f"], car[f"{k}_rgb"], smooth_angle=35.0)
        objs[k]["cp"] = 1
    lines = None
    if (OUT / "lines.npz").exists():
        L = np.load(OUT / "lines.npz")
        v, f, c = tubes(L["points"], L["offsets"], L["rgb"], TUBE_R[MODE])
        lines = make_mesh("flow_lines", v, f, c)
    return objs, lines


def ground(rgb=(0.006, 0.007, 0.009)):
    R = 400.0
    g = make_mesh("ground", np.array([[-R, -R, 0], [R, -R, 0], [R, R, 0], [-R, R, 0]], np.float32),
                  np.array([[0, 1, 2], [0, 2, 3]]), np.array([rgb] * 4, np.float32))
    return g


# --------------------------------------------------------------------------- figure ---
def figure():
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light = "STUDIO"
    sh.color_type = "VERTEX"
    sh.show_shadows = True
    sh.shadow_intensity = 0.35
    sh.show_cavity = False
    sh.show_specular_highlight = False
    sc.display.render_aa = "16"
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
    sc.world.color = FIG_BG
    view_transform("Standard")
    objs, lines = load()
    ground()
    cams = {}
    for name in FRAMES:
        if VIEWS_ONLY and name not in VIEWS_ONLY:
            continue
        cams[name] = set_camera(name)
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_mode = "RGB"
        sc.render.filepath = str(OUT / f"figure_{name}.png")
        bpy.ops.render.render(write_still=True)
    (OUT / "cameras_figure.json").write_text(json.dumps(cams, indent=1))


# ------------------------------------------------------------------------------ art ---
def principled(name, base, metallic=0.0, rough=0.4, coat=0.0, coat_rough=0.03):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1.0)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    for key in ("Coat Weight", "Clearcoat"):
        if key in b.inputs:
            b.inputs[key].default_value = coat
    for key in ("Coat Roughness", "Clearcoat Roughness"):
        if key in b.inputs:
            b.inputs[key].default_value = coat_rough
    return m


def carbon():
    """A procedural twill-like weave: dark, glossy, with a fine checker in the roughness."""
    m = principled("carbon", (0.012, 0.012, 0.014), metallic=0.2, rough=0.28, coat=1.0, coat_rough=0.05)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexChecker")
    tex.inputs["Scale"].default_value = 900.0
    tex.inputs["Color1"].default_value = (0.010, 0.010, 0.012, 1)
    tex.inputs["Color2"].default_value = (0.030, 0.030, 0.034, 1)
    nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    return m


def emission_from_attribute(name, attr="col", strength=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = attr
    em.inputs["Strength"].default_value = strength
    nt.links.new(at.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def assign_parts(ob, mats):
    """Material index per face from position (cosmetic only): carbon for floor, wings,
    diffuser, suspension and halo; paint for the bodywork."""
    me = ob.data
    for m in mats:
        me.materials.append(m)
    n = len(me.polygons)
    c = np.zeros(n * 3, np.float32)
    me.polygons.foreach_get("center", c)
    c = c.reshape(n, 3)
    x, y, z = c.T
    carbon_ = (z < 0.10) | (x < -0.45) | ((x > 3.85) & (z > 0.25)) | (np.abs(y) > 0.80)
    idx = np.where(carbon_, 1, 0).astype(np.int32)
    me.polygons.foreach_set("material_index", idx)


def art():
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        sc.cycles.device = "GPU"
    except Exception as e:  # CPU fallback
        print("GPU not used:", e)
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    view_transform("AgX")
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    bgn = sc.world.node_tree.nodes["Background"]
    bgn.inputs["Color"].default_value = (*BG, 1)
    bgn.inputs["Strength"].default_value = 1.0
    objs, lines = load()
    g = ground()
    g.is_shadow_catcher = True
    paint = principled("paint", (0.020, 0.060, 0.180), metallic=0.6, rough=0.32, coat=1.0)
    paint2 = carbon()
    rubber = principled("rubber", (0.015, 0.015, 0.015), rough=0.85)
    assign_parts(objs["body"], [paint, paint2])
    for k in ("wheel_front", "wheel_rear"):
        objs[k].data.materials.append(rubber)
    # lights: a large soft key overhead, a rim from behind, a low fill
    def area(name, loc, size, energy, color=(1, 1, 1)):
        L = bpy.data.lights.new(name, "AREA")
        L.size, L.energy, L.color = size, energy, color
        o = bpy.data.objects.new(name, L)
        sc.collection.objects.link(o)
        o.location = loc
        look_at(o, (1.5, 0, 0.3))
        return o
    # first draft used 9000/5000/1500 W: the clearcoat mirrored the key and AgX washed the dark
    # paint and the tyres out to pale grey, so the energies are cut about 5x
    area("key", (1.5, -2.0, 7.0), 6.0, 1800)
    area("rim", (8.0, 4.0, 3.0), 3.0, 1200, (0.8, 0.9, 1.0))
    area("fill", (-6.0, -5.0, 1.2), 4.0, 300, (1.0, 0.95, 0.9))
    pressure_mat = emission_from_attribute("pressure_emission")
    flow_mat = emission_from_attribute("flow_emission", strength=2.0)
    if lines is not None:
        lines.data.materials.append(flow_mat)
    car = [objs["body"], objs["wheel_front"], objs["wheel_rear"]]
    cams = {}
    for name in FRAMES:
        if VIEWS_ONLY and name not in VIEWS_ONLY:
            continue
        cams[name] = set_camera(name)
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_mode = "RGBA"
        sc.render.image_settings.color_depth = "8"
        # 1. beauty: car with materials, shadow catcher, no lines
        for o in car:
            o.hide_render = False
            o.is_holdout = False
        g.hide_render = False
        if lines is not None:
            lines.hide_render = True
        saved = [list(o.data.materials) for o in car]
        sc.cycles.samples = 96
        sc.render.filepath = str(OUT / f"art_{name}_1_beauty.png")
        bpy.ops.render.render(write_still=True)
        # 2. pressure: the same car, Cp colours as emission, no ground
        g.hide_render = True
        for o in car:
            o.data.materials.clear()
            o.data.materials.append(pressure_mat)
        sc.cycles.samples = 16
        sc.render.filepath = str(OUT / f"art_{name}_2_pressure.png")
        bpy.ops.render.render(write_still=True)
        for o, ms in zip(car, saved):
            o.data.materials.clear()
            for m in ms:
                o.data.materials.append(m)
        if objs["body"].data.materials:
            assign_parts(objs["body"], [])  # keep the index layout (materials already re-added)
        # 3. flow lines alone; the car hides lines behind it
        if lines is not None:
            lines.hide_render = False
            for o in car:
                o.is_holdout = True
            sc.cycles.samples = 16
            sc.render.filepath = str(OUT / f"art_{name}_3_flow.png")
            bpy.ops.render.render(write_still=True)
            lines.hide_render = True
            for o in car:
                o.is_holdout = False
    (OUT / "cameras_art.json").write_text(json.dumps(cams, indent=1))


clear()
{"figure": figure, "art": art}[MODE]()
