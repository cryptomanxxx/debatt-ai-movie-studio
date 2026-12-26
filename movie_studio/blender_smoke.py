"""3D-01: render one tiny original procedural scene using Blender's CPU."""
import argparse
import json
from pathlib import Path
import struct
import sys
import time

import bpy
from mathutils import Vector


def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


def render(output):
    if output.suffix.lower() != ".png" or output.exists():
        raise ValueError("Output must be a new PNG file")
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    # Ubuntu's Blender build may omit OpenImageDenoise; no denoiser is needed for this test.
    scene.cycles.use_denoising = False
    scene.cycles.seed = 42
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    scene.render.resolution_x = 160
    scene.render.resolution_y = 90
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.filepath = str(output)
    scene.world = bpy.data.worlds.new("Smoke test world")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.18, 0.18, 0.18, 1)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.3

    bpy.ops.mesh.primitive_cube_add(size=2, rotation=(0, 0, 0.35))
    cube = bpy.context.object
    material = bpy.data.materials.new("Original blue test material")
    material.use_nodes = True
    material.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.05, 0.3, 0.7, 1)
    cube.data.materials.append(material)

    bpy.ops.object.camera_add(location=(4, -6, 3.2))
    scene.camera = bpy.context.object
    aim(scene.camera, (0, 0, 0))
    bpy.ops.object.light_add(type="AREA", location=(3, -4, 5))
    light = bpy.context.object
    light.data.energy = 600
    light.data.shape = "DISK"
    light.data.size = 4
    aim(light, (0, 0, 0))

    start = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    elapsed = time.perf_counter() - start
    with output.open("rb") as png:
        header = png.read(24)
    if len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise RuntimeError("Renderer did not produce a PNG")
    if struct.unpack(">II", header[16:24]) != (160, 90):
        raise RuntimeError("Unexpected output dimensions")
    image = bpy.data.images.load(str(output), check_existing=False)
    pixels = list(image.pixels)
    rgb = [pixels[i] for i in range(0, len(pixels), 4)]
    if not rgb or max(rgb) - min(rgb) < 0.01:
        raise RuntimeError("Rendered image has no meaningful red-channel variation")
    print(json.dumps({
        "milestone": "3D-01",
        "blender": bpy.app.version_string,
        "engine": scene.render.engine,
        "device": scene.cycles.device,
        "threads": scene.render.threads,
        "samples": scene.cycles.samples,
        "denoising": scene.cycles.use_denoising,
        "width": 160,
        "height": 90,
        "render_seconds": round(elapsed, 3),
        "png_bytes": output.stat().st_size,
        "status": "passed",
    }, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    render(args.output.resolve())
