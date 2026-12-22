"""Adds what the player uses to the built level: Saltwings, enterable rest houses with working doors, clothing and the score.

Runs inside the Unreal editor after level.build(). Safe to repeat: it replaces only what it placed before.
"""
import math
import os

import unreal

from . import kit_breeches, kit_play, level, plan

ROOT = "/Game/Play"
FOLDER = "Play"
LIB = unreal.MaterialEditingLibrary
PROP = unreal.MaterialProperty
SOUNDS = {"S_Day": True, "S_Night": True, "S_Flight": True, "S_Wind": True, "S_Wingbeat": True, "S_Door": False}  # name: loops

#           colour A              colour B              rough metal
CRAFT = {
    "stone": ((0.47, 0.285, 0.215), (0.62, 0.415, 0.315), 0.86, 0.0),
    "plinth": ((0.10, 0.065, 0.05), (0.17, 0.11, 0.085), 0.70, 0.0),
    "lime": ((0.66, 0.57, 0.46), (0.80, 0.72, 0.61), 0.55, 0.0),
    "verdigris": ((0.10, 0.25, 0.21), (0.26, 0.42, 0.345), 0.42, 0.7),
    "wood": ((0.13, 0.065, 0.035), (0.24, 0.13, 0.07), 0.62, 0.0),
    "window": ((0.012, 0.03, 0.035), (0.02, 0.045, 0.05), 0.06, 0.0),
    "cloth": ((0.045, 0.075, 0.24), (0.075, 0.115, 0.32), 0.92, 0.0),
    "shadow": ((0.012, 0.010, 0.010), (0.02, 0.018, 0.016), 0.95, 0.0),
    "pave": ((0.43, 0.30, 0.235), (0.60, 0.455, 0.365), 0.8, 0.0),
    "lamp": ((0.8, 0.5, 0.25), (0.9, 0.6, 0.3), 0.4, 0.0),
    "leaf": ((0.085, 0.13, 0.045), (0.20, 0.23, 0.085), 0.8, 0.0),
    "soil": ((0.20, 0.12, 0.08), (0.28, 0.18, 0.12), 0.95, 0.0),
    "water": ((0.01, 0.05, 0.05), (0.02, 0.08, 0.08), 0.05, 0.0),
    "net": ((0.5, 0.45, 0.38), (0.6, 0.55, 0.47), 0.9, 0.0),
}
WRAP = ((0.33, 0.115, 0.025), (0.50, 0.20, 0.045), 0.95, 0.0)  # saffron-dyed undercloth

REST_HOUSES = [15.0, 105.0, 255.0, 345.0]  # degrees round the civic ring, clear of halls, blades and streets
REST_RADIUS = 174.0


def asset(name, folder, cls, factory):
    path = f"{ROOT}/{folder}/{name}"
    made = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, f"{ROOT}/{folder}", cls, factory)
    if not made:
        raise RuntimeError(f"could not create {path}")
    return made


def craft_master():
    """Grain pinned to each mesh's own coordinates. The city's world-space materials would slide over anything that moves."""
    mat = asset("M_Craft", "Materials", unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("used_with_skeletal_mesh", True)
    mat.set_editor_property("used_with_nanite", True)

    def node(cls, x, y, **props):
        e = LIB.create_material_expression(mat, cls, x, y)
        for key, value in props.items():
            e.set_editor_property(key, value)
        return e

    grain = node(unreal.MaterialExpressionTextureSample, -700, 0, texture=unreal.load_asset("/Game/City/Textures/T_Grain"),
                 sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    a = node(unreal.MaterialExpressionVectorParameter, -700, -400, parameter_name="ColorA")
    b = node(unreal.MaterialExpressionVectorParameter, -700, -200, parameter_name="ColorB")
    mix = node(unreal.MaterialExpressionLinearInterpolate, -300, -200)
    LIB.connect_material_expressions(a, "", mix, "A")
    LIB.connect_material_expressions(b, "", mix, "B")
    LIB.connect_material_expressions(grain, "G", mix, "Alpha")
    LIB.connect_material_property(mix, "", PROP.MP_BASE_COLOR)
    for name, prop, y in (("Rough", PROP.MP_ROUGHNESS, 200), ("Metal", PROP.MP_METALLIC, 300)):
        LIB.connect_material_property(node(unreal.MaterialExpressionScalarParameter, -300, y, parameter_name=name), "", prop)
    LIB.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat)
    return mat


def craft_instance(master, name, spec):
    mi = asset(name, "Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    LIB.set_material_instance_parent(mi, master)
    LIB.set_material_instance_vector_parameter_value(mi, "ColorA", unreal.LinearColor(*spec[0], 1.0))
    LIB.set_material_instance_vector_parameter_value(mi, "ColorB", unreal.LinearColor(*spec[1], 1.0))
    LIB.set_material_instance_scalar_parameter_value(mi, "Rough", spec[2])
    LIB.set_material_instance_scalar_parameter_value(mi, "Metal", spec[3])
    LIB.update_material_instance(mi)
    unreal.EditorAssetLibrary.save_loaded_asset(mi)
    return mi


def import_sounds(folder):
    out = {}
    for name, loops in SOUNDS.items():
        task = unreal.AssetImportTask()
        task.set_editor_properties({"filename": os.path.join(folder, name + ".wav"), "destination_path": f"{ROOT}/Audio", "destination_name": name,
                                    "automated": True, "replace_existing": True, "save": False})
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        wave = unreal.load_asset(f"{ROOT}/Audio/{name}")
        if not wave:
            raise RuntimeError(f"{name}: sound was not imported")
        wave.set_editor_property("looping", loops)
        unreal.EditorAssetLibrary.save_loaded_asset(wave)
        out[name] = wave
    return out


def attenuation():
    """World sounds fade with distance; without this a door would be heard across the city."""
    near = asset("SA_Near", "Audio", unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
    settings = near.get_editor_property("attenuation")
    settings.set_editor_property("falloff_distance", 6000.0)
    near.set_editor_property("attenuation", settings)
    unreal.EditorAssetLibrary.save_loaded_asset(near)
    return near


def rest_house_sites():
    """(x, y, z, yaw): fronts face the well, floors a hand above the paving."""
    out = []
    for a in REST_HOUSES:
        x, y = REST_RADIUS * math.cos(math.radians(a)), REST_RADIUS * math.sin(math.radians(a))
        out.append((x, y, plan.ground(x, y) + 0.12, (a + 180.0) % 360.0))
    return out


def saltwing_sites():
    """(x, y, z, yaw): beside the ring, outside the gate, and on two free pads."""
    pads = plan.pad_centres()
    deck = plan.DESERT + plan.PAD_LIFT
    return [(158.0, 24.0, plan.ground(158.0, 24.0), 90.0), (642.0, 32.0, plan.ground(642.0, 32.0), 180.0),
            (*pads[0], deck, 180.0), (*pads[3], deck, 120.0)]


def cm(p):
    return unreal.Vector(*(c * level.M for c in p))


def clear(levels):
    """Removes what this module made last time, users before the things they use."""
    levels.load_level(level.MAP)
    level.ACTORS.destroy_actors([a for a in level.ACTORS.get_all_level_actors() if str(a.get_folder_path()) == FOLDER])
    levels.save_current_level()
    unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
    unreal.SystemLibrary.collect_garbage()
    lib = unreal.EditorAssetLibrary
    paths = [str(p).split(".")[0] for p in lib.list_assets(ROOT)]
    for kind in (unreal.StaticMesh, unreal.MaterialInstanceConstant, unreal.Material, unreal.SoundWave, unreal.SoundAttenuation):
        for path in paths:
            if lib.does_asset_exist(path) and str(lib.find_asset_data(path).asset_class_path.asset_name) == kind.__name__:
                lib.delete_asset(path)
    left = [p for p in paths if lib.does_asset_exist(p)]
    if left:
        raise RuntimeError(f"could not clear the previous play layer: {left}")


def build(city_materials):
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    clear(levels)
    levels.load_level(level.MAP)

    master = craft_master()
    craft = {name: craft_instance(master, f"MI_Craft_{name.title()}", spec) for name, spec in CRAFT.items()}
    craft_instance(master, "M_TravellerWrap", WRAP)
    sounds = import_sounds(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "SourceArt", "Audio"))
    near = attenuation()
    for name in ("S_Door", "S_Wingbeat"):
        sounds[name].set_editor_property("attenuation_settings", near)
        unreal.EditorAssetLibrary.save_loaded_asset(sounds[name])

    kit = {**kit_play.build(), **kit_breeches.build()}
    assets = {name: level.make_mesh(name, mesh, city_materials if name == "Rest_House" else craft, level.SOFT if name == "Rest_House" else (), ROOT)
              for name, mesh in kit.items()}

    for i, (x, y, z, yaw) in enumerate(rest_house_sites()):
        house = level.spawn(unreal.StaticMeshActor, f"Rest House {i + 1}", FOLDER, x, y, z, level.rotator(yaw=yaw))
        house.static_mesh_component.set_static_mesh(assets["Rest_House"])
        # Hang the leaves in the middle of the half-metre wall.
        back = 0.25
        dx, dy = back * math.cos(math.radians(yaw)), back * math.sin(math.radians(yaw))
        door = level.spawn(unreal.HingedDoor, f"Rest House Door {i + 1}", FOLDER, x - dx, y - dy, z, level.rotator(yaw=yaw))
        door.set_editor_properties({"leaf_mesh": assets["Door_Leaf"], "sound": sounds["S_Door"]})
        cx, cy = x - 6.0 * math.cos(math.radians(yaw)), y - 6.0 * math.sin(math.radians(yaw))
        lamp = level.spawn(unreal.PointLight, f"Rest House Light {i + 1}", FOLDER, cx, cy, z + 3.0)
        lamp.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        lamp.light_component.set_editor_properties({"intensity_units": unreal.LightUnits.CANDELAS, "intensity": 420.0, "attenuation_radius": 1400.0,
                                                    "use_temperature": True, "temperature": 2700.0, "source_radius": 12.0})
        # By day the city's exposure is floored for full sun, which would leave a lamplit room black.
        room = level.spawn(unreal.PostProcessVolume, f"Rest House Exposure {i + 1}", FOLDER, cx, cy, z + 2.4, level.rotator(yaw=yaw))
        room.set_actor_scale3d(unreal.Vector(5.5, 6.5, 2.4))  # the default brush is a two metre cube
        room.set_editor_properties({"unbound": False, "priority": 1.0, "blend_radius": 60.0})
        grade = room.get_editor_property("settings")
        grade.set_editor_properties({"override_auto_exposure_min_brightness": True, "auto_exposure_min_brightness": 4.0})
        room.set_editor_property("settings", grade)
    for i, (x, y, z, yaw) in enumerate(saltwing_sites()):
        # The actor's origin is the middle of its hull box, 1.35 m up; start a little higher and let it settle.
        wing = level.spawn(unreal.Flapwing, f"Saltwing {i + 1}", FOLDER, x, y, z + 1.6, level.rotator(yaw=yaw))
        wing.set_editor_properties({"body_mesh": assets["Flyer_Body"], "left_wing_mesh": assets["Flyer_Wing_L"], "right_wing_mesh": assets["Flyer_Wing_R"],
                                    "tail_mesh": assets["Flyer_Tail"], "wing_sound": sounds["S_Wingbeat"], "wing_root": cm(kit_play.FLYER_WING_ROOT),
                                    "tail_root": cm(kit_play.FLYER_TAIL_ROOT), "seat": cm(kit_play.FLYER_SEAT)})
    if not levels.save_current_level():
        raise RuntimeError("could not save the level")
    unreal.log(f"HALQAVAR_BUILD play: {len(assets)} meshes, {len(sounds)} sounds, {len(REST_HOUSES)} rest houses, {len(saltwing_sites())} Saltwings")


def saved_city_materials():
    """The city's materials as build_city.py saved them, keyed by kit material name."""
    out = {}
    for name in CRAFT:
        for path in (f"/Game/City/Materials/MI_{name.title()}", f"/Game/City/Materials/M_{name.title()}"):
            if unreal.EditorAssetLibrary.does_asset_exist(path):
                out[name] = unreal.load_asset(path)
                break
        else:
            raise RuntimeError(f"no saved city material for {name}; run build_city.py first")
    return out
