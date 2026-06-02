import math
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parent
EXTRACTED = ROOT / "extracted"
OUTPUT = ROOT / "sample_render" / "angle_comparison"

COLORED_MODEL = (
    EXTRACTED
    / "magic_mush_idle"
    / "Meshy_AI_T_Pose_of_a_magic_mus_biped"
    / "Meshy_AI_T_Pose_of_a_magic_mus_biped_Character_output.fbx"
)

CLIPS = {
    "idle": ("magic_mush_idle", 1),
    "run": ("magic_mush_running", 10),
    "jump": ("magic_mush_jump", 29),
}

ANGLES = {
    "strict_side": (-1.0, 0.0),
    "mild_threeq": (-0.95, -0.30),
    "strong_threeq": (-0.88, -0.48),
}


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()


def animation_fbx(package):
    candidates = sorted((EXTRACTED / package).rglob("*Animation*withSkin.fbx"))
    if not candidates:
        raise FileNotFoundError(f"No animation FBX found for {package}")
    return candidates[0]


def import_fbx(path):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.fbx(filepath=str(path), use_image_search=True)
    return [obj for obj in bpy.context.scene.objects if obj not in before]


def first_armature(objects):
    for obj in objects:
        if obj.type == "ARMATURE":
            return obj
    raise RuntimeError("No armature found")


def transfer_action(source_armature, target_armature):
    source_action = source_armature.animation_data.action if source_armature.animation_data else None
    if source_action is None:
        raise RuntimeError(f"No source action on {source_armature.name}")
    target_armature.animation_data_create()
    target_armature.animation_data.action = source_action.copy()


def hide_objects(objects):
    for obj in objects:
        obj.hide_render = True
        obj.hide_viewport = True


def bounds_for(objects):
    min_corner = Vector((math.inf, math.inf, math.inf))
    max_corner = Vector((-math.inf, -math.inf, -math.inf))
    for obj in objects:
        if obj.type != "MESH":
            continue
        for corner in obj.bound_box:
            world = obj.matrix_world @ Vector(corner)
            min_corner.x = min(min_corner.x, world.x)
            min_corner.y = min(min_corner.y, world.y)
            min_corner.z = min(min_corner.z, world.z)
            max_corner.x = max(max_corner.x, world.x)
            max_corner.y = max(max_corner.y, world.y)
            max_corner.z = max(max_corner.z, world.z)
    return min_corner, max_corner


def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def configure_scene(colored_objects):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.fps = 30
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "Medium High Contrast"

    min_corner, max_corner = bounds_for(colored_objects)
    center = (min_corner + max_corner) / 2
    size = max((max_corner - min_corner).x, (max_corner - min_corner).y, (max_corner - min_corner).z)

    bpy.ops.object.light_add(type="AREA", location=(center.x - 3.0, center.y - 4.5, center.z + 6.0))
    key = bpy.context.object
    key.data.energy = 520
    key.data.size = 4.5

    bpy.ops.object.light_add(type="POINT", location=(center.x + 3.0, center.y + 3.0, center.z + 3.0))
    fill = bpy.context.object
    fill.data.energy = 90

    bpy.ops.object.camera_add()
    camera = bpy.context.object
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = max(2.2, size * 1.18)
    scene.camera = camera
    return center, size, camera


def render_clip_angle(clip, package, frame, angle_name, direction):
    clear_scene()
    colored_objects = import_fbx(COLORED_MODEL)
    colored_armature = first_armature(colored_objects)
    animated_objects = import_fbx(animation_fbx(package))
    animated_armature = first_armature(animated_objects)
    transfer_action(animated_armature, colored_armature)
    hide_objects(animated_objects)
    center, size, camera = configure_scene(colored_objects)

    dx, dy = direction
    vector = Vector((dx, dy, 0.0)).normalized()
    distance = max(6.0, size * 4.0)
    camera.location = Vector((center.x + vector.x * distance, center.y + vector.y * distance, center.z + size * 0.15))
    look_at(camera, center)

    clip_output = OUTPUT / angle_name
    clip_output.mkdir(parents=True, exist_ok=True)
    bpy.context.scene.frame_set(frame)
    bpy.context.scene.render.filepath = str(clip_output / f"{clip}.png")
    bpy.ops.render.render(write_still=True)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for angle_name, direction in ANGLES.items():
        for clip, (package, frame) in CLIPS.items():
            print(f"render {angle_name} {clip} frame={frame}")
            render_clip_angle(clip, package, frame, angle_name, direction)
    print(f"Angle comparison written to {OUTPUT}")


if __name__ == "__main__":
    main()
