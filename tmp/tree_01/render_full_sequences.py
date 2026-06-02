import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parent
EXTRACTED = ROOT / "extracted"
OUTPUT = ROOT.parents[1] / "assets" / "sprites" / "tree_hero_3d_frames"

COLORED_MODEL = (
    EXTRACTED
    / "tree_idle"
    / "Meshy_AI_T_Pose_of_a_mystic_tr_biped"
    / "Meshy_AI_T_Pose_of_a_mystic_tr_biped_Character_output.fbx"
)

CLIPS = {
    "idle": "tree_idle",
    "walk": "tree_walking",
    "run": "tree_running",
    "jump": "tree_jump",
    "cast": "tree_cast_spell",
    "punch": "tree_punch",
}

CAMERA_DIRECTION = Vector((-0.88, -0.48, 0.0)).normalized()
BASELINE_LOCK_CLIPS = {"jump"}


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
    start, end = source_action.frame_range
    bpy.context.scene.frame_start = int(math.floor(start))
    bpy.context.scene.frame_end = int(math.ceil(end))
    return source_action.name, int(math.floor(start)), int(math.ceil(end))


def hide_objects(objects):
    for obj in objects:
        obj.hide_render = True
        obj.hide_viewport = True


def bounds_for(objects):
    min_corner = Vector((math.inf, math.inf, math.inf))
    max_corner = Vector((-math.inf, -math.inf, -math.inf))
    found = False
    for obj in objects:
        if obj.type != "MESH":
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


def evaluated_bounds_for(objects):
    min_corner = Vector((math.inf, math.inf, math.inf))
    max_corner = Vector((-math.inf, -math.inf, -math.inf))
    found = False
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in objects:
        if obj.type != "MESH":
            continue
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            if not mesh.vertices:
                continue
            found = True
            for vertex in mesh.vertices:
                world = evaluated.matrix_world @ vertex.co
                min_corner.x = min(min_corner.x, world.x)
                min_corner.y = min(min_corner.y, world.y)
                min_corner.z = min(min_corner.z, world.z)
                max_corner.x = max(max_corner.x, world.x)
                max_corner.y = max(max_corner.y, world.y)
                max_corner.z = max(max_corner.z, world.z)
        finally:
            evaluated.to_mesh_clear()
    if not found:
        return bounds_for(objects)
    return min_corner, max_corner


def evaluated_camera_bottom_for(objects, camera):
    bottom = math.inf
    found = False
    camera_inverse = camera.matrix_world.inverted()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in objects:
        if obj.type != "MESH":
            continue
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            if not mesh.vertices:
                continue
            found = True
            for vertex in mesh.vertices:
                world = evaluated.matrix_world @ vertex.co
                camera_local = camera_inverse @ world
                bottom = min(bottom, camera_local.y)
        finally:
            evaluated.to_mesh_clear()
    return bottom if found else 0


def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def configure_scene(colored_objects):
    scene = bpy.context.scene
    try:
        scene.render.engine = "BLENDER_EEVEE"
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

    distance = max(6.0, size * 4.0)
    camera_location = Vector(
        (
            center.x + CAMERA_DIRECTION.x * distance,
            center.y + CAMERA_DIRECTION.y * distance,
            center.z + size * 0.15,
        )
    )
    bpy.ops.object.camera_add(location=camera_location)
    camera = bpy.context.object
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = max(2.2, size * 1.18)
    look_at(camera, center)
    scene.camera = camera


def render_clip(clip, package):
    clear_scene()
    colored_objects = import_fbx(COLORED_MODEL)
    colored_armature = first_armature(colored_objects)
    animated_objects = import_fbx(animation_fbx(package))
    animated_armature = first_armature(animated_objects)
    action_name, start, end = transfer_action(animated_armature, colored_armature)
    hide_objects(animated_objects)
    configure_scene(colored_objects)

    clip_output = OUTPUT / clip
    clip_output.mkdir(parents=True, exist_ok=True)
    for old_frame in clip_output.glob("*.png"):
        old_frame.unlink()

    print(f"{clip}: action={action_name} frames={start}-{end}")
    original_locations = {obj.name: obj.location.copy() for obj in colored_objects}
    baseline_bottom = None
    camera_up = bpy.context.scene.camera.matrix_world.to_quaternion() @ Vector((0, 1, 0))
    for index, frame in enumerate(range(start, end + 1)):
        bpy.context.scene.frame_set(frame)
        for obj in colored_objects:
            obj.location = original_locations[obj.name].copy()
        bpy.context.view_layer.update()
        if clip in BASELINE_LOCK_CLIPS:
            bottom = evaluated_camera_bottom_for(colored_objects, bpy.context.scene.camera)
            if baseline_bottom is None:
                baseline_bottom = bottom
            offset = baseline_bottom - bottom
            for obj in colored_objects:
                obj.location = original_locations[obj.name] + camera_up * offset
            bpy.context.view_layer.update()
        bpy.context.scene.render.filepath = str(clip_output / f"{index:04d}.png")
        bpy.ops.render.render(write_still=True)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    selected_clips = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    clip_names = selected_clips or CLIPS.keys()
    for clip in clip_names:
        package = CLIPS[clip]
        render_clip(clip, package)
    print(f"Full sequences written to {OUTPUT}")


if __name__ == "__main__":
    main()
