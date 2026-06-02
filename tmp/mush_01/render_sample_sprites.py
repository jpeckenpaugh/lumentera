import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parent
EXTRACTED = ROOT / "extracted"
OUTPUT = ROOT / "sample_render"

CLIPS = {
    "idle": "magic_mush_idle",
    "walk": "magic_mush_walking",
    "run": "magic_mush_running",
    "jump": "magic_mush_jump",
    "punch": "magic_mush_punch",
}


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()


def animation_fbx_for(package_dir):
    candidates = sorted(package_dir.rglob("*Animation*withSkin.fbx"))
    if not candidates:
        raise FileNotFoundError(f"No animation FBX found under {package_dir}")
    return candidates[0]


def scene_bounds():
    min_corner = Vector((math.inf, math.inf, math.inf))
    max_corner = Vector((-math.inf, -math.inf, -math.inf))
    found = False
    for obj in bpy.context.scene.objects:
        if obj.type not in {"MESH", "ARMATURE"}:
            continue
        found = True
        for corner in obj.bound_box:
            world = obj.matrix_world @ Vector(corner)
            min_corner.x = min(min_corner.x, world.x)
            min_corner.y = min(min_corner.y, world.y)
            min_corner.z = min(min_corner.z, world.z)
            max_corner.x = max(max_corner.x, world.x)
            max_corner.y = max(max_corner.y, world.y)
            max_corner.z = max(max_corner.z, world.z)
    if not found:
        return Vector((-1, -1, -1)), Vector((1, 1, 1))
    return min_corner, max_corner


def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def add_camera_and_lights():
    min_corner, max_corner = scene_bounds()
    center = (min_corner + max_corner) / 2
    size = max((max_corner - min_corner).x, (max_corner - min_corner).y, (max_corner - min_corner).z)

    bpy.ops.object.light_add(type="AREA", location=(center.x - 3.0, center.y - 4.5, center.z + 6.0))
    key = bpy.context.object
    key.name = "sample_key_light"
    key.data.energy = 520
    key.data.size = 4.5

    bpy.ops.object.light_add(type="POINT", location=(center.x + 3.0, center.y + 3.0, center.z + 3.0))
    fill = bpy.context.object
    fill.name = "sample_fill_light"
    fill.data.energy = 90

    camera_distance = max(6.0, size * 4.0)
    camera_location = Vector((center.x + camera_distance * 0.38, center.y - camera_distance, center.z + size * 0.38))
    bpy.ops.object.camera_add(location=camera_location)
    camera = bpy.context.object
    camera.name = "sample_ortho_camera"
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = max(2.2, size * 1.25)
    look_at(camera, center)
    bpy.context.scene.camera = camera


def apply_consistent_material(package_dir):
    texture_path = next(package_dir.rglob("*texture_0.png"), None)
    if texture_path is None:
        return

    material = bpy.data.materials.new("sample_mushroom_material")
    material.use_nodes = True
    nodes = material.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    if bsdf is None:
        return

    image = bpy.data.images.load(str(texture_path), check_existing=True)
    image.colorspace_settings.name = "sRGB"
    texture = nodes.new(type="ShaderNodeTexImage")
    texture.image = image
    uv_map = nodes.new(type="ShaderNodeUVMap")
    uv_map.uv_map = "uv"
    material.node_tree.links.new(uv_map.outputs["UV"], texture.inputs["Vector"])
    material.node_tree.links.new(texture.outputs["Color"], bsdf.inputs["Base Color"])
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = 0.0
    if "Roughness" in bsdf.inputs:
        bsdf.inputs["Roughness"].default_value = 0.82

    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        obj.data.materials.clear()
        obj.data.materials.append(material)


def configure_render():
    scene = bpy.context.scene
    try:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.fps = 30
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1


def frame_samples(scene):
    start = int(scene.frame_start)
    end = int(scene.frame_end)
    if end <= start:
        return [start]
    midpoint = start + (end - start) // 2
    return sorted(set([start, midpoint, end]))


def render_clip(clip_name, package_name):
    clear_scene()
    package_dir = EXTRACTED / package_name
    fbx_path = animation_fbx_for(package_dir)
    print(f"Importing {clip_name}: {fbx_path}")
    bpy.ops.import_scene.fbx(filepath=str(fbx_path), use_image_search=True)
    apply_consistent_material(package_dir)
    configure_render()
    add_camera_and_lights()

    clip_output = OUTPUT / clip_name
    clip_output.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    samples = frame_samples(scene)
    print(f"Rendering {clip_name} frames {samples} from range {scene.frame_start}-{scene.frame_end}")
    for index, frame in enumerate(samples):
        scene.frame_set(frame)
        scene.render.filepath = str(clip_output / f"{clip_name}_{index:02d}_frame_{frame:04d}.png")
        bpy.ops.render.render(write_still=True)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for clip_name, package_name in CLIPS.items():
        render_clip(clip_name, package_name)
    print(f"Sample renders written to {OUTPUT}")


if __name__ == "__main__":
    main()
