"""Build, save, reopen and render a tiny original science-fiction outpost."""
import argparse
import json
from pathlib import Path
import struct
import sys
import time

import bpy
from mathutils import Vector

# Blender executes this file as a script, so resolve the repository explicitly.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from movie_studio.world_manifest import building_layout, read_world, world_digest


def material(name, color, metallic=0.0, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = 0.45
    shader.inputs["Emission Color"].default_value = (*color, 1)
    shader.inputs["Emission Strength"].default_value = emission
    return mat


def block(name, location, scales, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scales
    obj.data.materials.append(mat)
    return obj


def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


def build(spec):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = spec["world_id"]
    scene["world_schema_version"] = spec["schema_version"]
    scene["world_manifest_sha256"] = world_digest(spec)
    scene["world_manifest_json"] = json.dumps(spec, sort_keys=True)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False
    scene.cycles.samples = 8
    scene.cycles.seed = spec["seed"] % (2**31)
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    scene.render.resolution_x = 320
    scene.render.resolution_y = 180
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.world = bpy.data.worlds.new("Outpost atmosphere")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.18, 0.23, 0.34, 1)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.45

    ground = material("Basalt", (0.12, 0.15, 0.2))
    road = material("Landing apron", (0.055, 0.08, 0.11), 0.3)
    wall = material("Habitat alloy", (0.27, 0.36, 0.48), 0.45)
    cap = material("Roof panels", (0.065, 0.11, 0.18), 0.35)
    window = material("Amber windows", (1.0, 0.46, 0.13), emission=2.0)
    beacon = material("Cyan beacons", (0.05, 0.68, 0.9), emission=2.0)
    extent = max(spec["rows"], spec["columns"]) * spec["spacing"]
    block("ground", (0, 0, -0.3), (extent + 5, extent + 5, 0.6), ground)
    block("landing-apron", (0, 0, 0.025), (extent, extent, 0.05), road)

    layout = building_layout(spec)
    for entry in layout:
        name, x, y, h = entry["id"], entry["x"], entry["y"], entry["height"]
        block(name, (x, y, h/2 + 0.05), (2.1, 2.0, h), wall)
        block(name + "-roof", (x, y, h + 0.15), (2.25, 2.15, 0.2), cap)
        block(name + "-window", (x, y-1.025, h*0.68), (1.55, 0.045, 0.24), window)
        block(name + "-beacon", (x, y, h + 0.33), (0.25, 0.25, 0.18), beacon)
    for side in (-1, 1):
        for index in range(5):
            x = (index-2) * extent/5
            block(f"apron-marker-{side}-{index}", (x, side * (extent/2 - 0.2), 0.085),
                  (0.8, 0.12, 0.07), beacon)

    bpy.ops.object.camera_add(location=(extent*1.25, -extent*1.55, extent*1.15))
    scene.camera = bpy.context.object
    scene.camera.name = "Establishing camera"
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = extent * 1.8
    aim(scene.camera, (0, 0, 1.0))
    bpy.ops.object.light_add(type="AREA", location=(extent/3, -extent/2, extent))
    light = bpy.context.object
    light.name = "Key light"
    light.data.energy = 1800 * (extent / 10)**2
    light.data.size = extent
    aim(light, (0, 0, 0))
    bpy.ops.object.light_add(type="SUN", rotation=(0.45, -0.55, -0.4))
    bpy.context.object.name = "Rim sunlight"
    bpy.context.object.data.energy = 1.8
    return scene


def execute(spec, out):
    # Output is an entirely new directory. No media or project files are overwritten.
    out.mkdir(parents=True, exist_ok=False)
    project = out / "world.blend"
    preview = out / "preview.png"
    scene = build(spec)
    scene.render.filepath = "//preview.png"
    bpy.ops.wm.save_as_mainfile(filepath=str(project))
    bpy.ops.wm.open_mainfile(filepath=str(project))
    scene = bpy.context.scene
    if scene.get("world_manifest_sha256") != world_digest(spec):
        raise RuntimeError("Manifest identity lost during save/reopen")
    layout = building_layout(spec)
    for entry in layout:
        obj = scene.objects.get(entry["id"])
        if obj is None or any(abs(actual - expected) > 1e-4 for actual, expected in
                              zip(obj.location, (entry["x"], entry["y"], entry["height"]/2 + 0.05))):
            raise RuntimeError("Persisted building layout mismatch")
        if any(abs(actual - expected) > 1e-4 for actual, expected in
               zip(obj.scale, (2.1, 2.0, entry["height"]))):
            raise RuntimeError("Persisted building size mismatch")
    if scene.cycles.device != "CPU" or scene.cycles.use_denoising or scene.render.threads != 2:
        raise RuntimeError("Unexpected persisted render settings")
    start = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    elapsed = time.perf_counter() - start
    with preview.open("rb") as png:
        header = png.read(24)
    if (len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR"
            or struct.unpack(">II", header[16:24]) != (320, 180)):
        raise RuntimeError("Invalid preview PNG")
    image = bpy.data.images.load(str(preview), check_existing=False)
    pixels = list(image.pixels)
    if not pixels or max(pixels[::4]) - min(pixels[::4]) < 0.01:
        raise RuntimeError("Preview has no meaningful variation")
    report = {
        "milestone": "3D-02", "status": "passed", "world_id": spec["world_id"],
        "world_manifest_sha256": world_digest(spec), "blender": bpy.app.version_string,
        "device": scene.cycles.device, "buildings": len(layout), "objects": len(scene.objects),
        "width": 320, "height": 180, "render_seconds": round(elapsed, 3),
        "blend_bytes": project.stat().st_size, "png_bytes": preview.stat().st_size,
    }
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    execute(read_world(args.manifest), args.output_dir.resolve())
