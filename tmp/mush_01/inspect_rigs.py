from pathlib import Path

import bpy


ROOT = Path(__file__).resolve().parent
EXTRACTED = ROOT / "extracted"

COLORED_MODEL = (
    EXTRACTED
    / "magic_mush_idle"
    / "Meshy_AI_T_Pose_of_a_magic_mus_biped"
    / "Meshy_AI_T_Pose_of_a_magic_mus_biped_Character_output.fbx"
)

ANIMATION_PACKAGES = {
    "idle": "magic_mush_idle",
    "walk": "magic_mush_walking",
    "run": "magic_mush_running",
    "jump": "magic_mush_jump",
    "punch": "magic_mush_punch",
}


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()


def animation_fbx(package):
    package_dir = EXTRACTED / package
    candidates = sorted(package_dir.rglob("*Animation*withSkin.fbx"))
    if not candidates:
        raise FileNotFoundError(f"No animation FBX found under {package_dir}")
    return candidates[0]


def import_armature(fbx_path):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.fbx(filepath=str(fbx_path), use_image_search=True)
    imported = [obj for obj in bpy.context.scene.objects if obj not in before]
    armatures = [obj for obj in imported if obj.type == "ARMATURE"]
    if not armatures:
        raise RuntimeError(f"No armature imported from {fbx_path}")
    return armatures[0]


def bone_names(armature):
    return [bone.name for bone in armature.data.bones]


def action_summary(armature):
    action = armature.animation_data.action if armature.animation_data else None
    if action is None:
        return "no action"
    frame_range = tuple(round(value, 2) for value in action.frame_range)
    fcurve_count = len(getattr(action, "fcurves", []) or [])
    return f"{action.name} frames={frame_range} fcurves={fcurve_count}"


def main():
    clear_scene()
    colored = import_armature(COLORED_MODEL)
    colored_bones = bone_names(colored)
    print(f"colored_armature={colored.name}")
    print(f"colored_bone_count={len(colored_bones)}")
    print(f"colored_action={action_summary(colored)}")

    for clip, package in ANIMATION_PACKAGES.items():
        clear_scene()
        colored = import_armature(COLORED_MODEL)
        animated = import_armature(animation_fbx(package))
        source_bones = set(bone_names(animated))
        target_bones = set(bone_names(colored))
        missing_on_target = sorted(source_bones - target_bones)
        missing_on_source = sorted(target_bones - source_bones)
        print(f"\nclip={clip}")
        print(f"source_armature={animated.name}")
        print(f"source_bone_count={len(source_bones)}")
        print(f"source_action={action_summary(animated)}")
        print(f"target_bone_count={len(target_bones)}")
        print(f"missing_on_target={len(missing_on_target)}")
        if missing_on_target:
            print("  " + ", ".join(missing_on_target[:20]))
        print(f"missing_on_source={len(missing_on_source)}")
        if missing_on_source:
            print("  " + ", ".join(missing_on_source[:20]))


if __name__ == "__main__":
    main()
