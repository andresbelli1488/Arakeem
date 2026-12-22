"""Turns the plan and the kit into Unreal assets and one playable level. Runs inside the Unreal editor."""
import unreal

from . import kit_civic, kit_houses, kit_props, places, plan, terrain
from .materials import struct

ROOT = "/Game/City"
MAP = "/Game/Maps/L_Halqavar"
M = 100.0  # metres to Unreal units
SOFT = ("leaf", "cloth", "net", "water", "lamp")  # walked through rather than collided with
ACTORS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
MESHES = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)


def make_mesh(name, mesh, materials, soft=(), root=ROOT):
    """One Nanite static mesh with a material slot per kit material. Collision uses the exact triangles."""
    dyn = unreal.DynamicMesh()
    unreal.GeometryScript_Materials.enable_material_i_ds(dyn)
    slots = sorted(mesh.parts)
    for slot, mat in enumerate(slots):
        v, n, c, t = mesh.parts[mat]
        buffers = unreal.GeometryScriptSimpleMeshBuffers()
        buffers.set_editor_properties({
            "vertices": [unreal.Vector(x * M, y * M, z * M) for x, y, z in v],
            "normals": [unreal.Vector(*q) for q in n],
            "uv0": [unreal.Vector2D(x + 0.37 * z, y + 0.61 * z) for x, y, z in v],
            "vertex_colors": [unreal.LinearColor(q[0], q[1], q[2], 1.0) for q in c],
            "triangles": [unreal.IntVector(a, d, b) for a, b, d in t],  # Unreal winds front faces the other way round
        })
        unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(dyn, buffers, slot, True)
    if dyn.get_triangle_count() != mesh.triangle_count():
        raise RuntimeError(f"{name}: {dyn.get_triangle_count()} of {mesh.triangle_count()} triangles survived the import")

    path = f"{root}/Meshes/SM_{name}"
    nanite = unreal.MeshNaniteSettings()
    # The fallback mesh is what ray tracing and collision see, so keep all of it.
    nanite.set_editor_properties({"enabled": True, "fallback_target": unreal.NaniteFallbackTarget.PERCENT_TRIANGLES, "fallback_percent_triangles": 1.0,
                                  # Always fully loaded: shadows drawn while a mesh is still streaming are cached with its coarse shape and never redrawn.
                                  "target_minimum_residency_in_kb": 0xFFFFFFFF})
    options = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
    options.set_editor_properties({"enable_recompute_normals": False, "enable_recompute_tangents": True, "enable_nanite": True, "nanite_settings": nanite,
                                   "enable_collision": True, "collision_mode": unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE})
    asset, outcome = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dyn, path, options)
    if outcome != unreal.GeometryScriptOutcomePins.SUCCESS:
        raise RuntimeError(f"{name}: static mesh was not created")
    asset.set_editor_property("static_materials", [struct(unreal.StaticMaterial, material_interface=materials[mat], material_slot_name=mat) for mat in slots])
    for slot, mat in enumerate(slots):
        if mat in soft:
            MESHES.enable_section_collision(asset, False, 0, slot)
    unreal.EditorAssetLibrary.save_loaded_asset(asset)
    return asset


def spawn(cls, label, folder, x=0.0, y=0.0, z=0.0, rotation=None):
    actor = ACTORS.spawn_actor_from_class(cls, unreal.Vector(x * M, y * M, z * M), rotation or unreal.Rotator())
    if not actor:
        raise RuntimeError(f"could not spawn {label}")
    actor.set_actor_label(label)
    actor.set_folder_path(folder)
    return actor


def rotator(pitch=0.0, yaw=0.0):
    return unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw)


def place_kit(assets):
    groups = {}
    for p in plan.build():
        groups.setdefault(p.mesh, []).append(unreal.Transform(
            location=unreal.Vector(p.x * M, p.y * M, p.z * M), rotation=rotator(yaw=p.yaw), scale=unreal.Vector(p.scale, p.scale, p.scale)))
    for name, transforms in sorted(groups.items()):
        comp = spawn(unreal.KitPieces, name, "City").get_editor_property("instances")
        comp.set_static_mesh(assets[name])
        comp.add_instances(transforms, False, True)
        if comp.get_instance_count() != len(transforms):
            raise RuntimeError(f"{name}: {comp.get_instance_count()} of {len(transforms)} instances placed")
    return sum(len(t) for t in groups.values())


def place_ground(assets):
    for name in sorted(assets):
        actor = spawn(unreal.StaticMeshActor, name, "Ground")
        actor.static_mesh_component.set_static_mesh(assets[name])


def place_sky(sky_material):
    sun = spawn(unreal.DirectionalLight, "Sun", "Sky", rotation=rotator(-35, 30))
    sun.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    sun.light_component.set_editor_properties({"intensity": 90000.0, "atmosphere_sun_light": True, "light_source_angle": 0.7, "use_temperature": True,
                                               "temperature": 5400.0, "volumetric_scattering_intensity": 1.0})
    moon = spawn(unreal.DirectionalLight, "Moon", "Sky", rotation=rotator(-48, 215))
    moon.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    moon.light_component.set_editor_properties({"intensity": 0.0, "atmosphere_sun_light": False, "forward_shading_priority": 0,
                                                "light_color": unreal.Color(r=150, g=180, b=255, a=255)})
    atmosphere = spawn(unreal.SkyAtmosphere, "Atmosphere", "Sky")
    # More airborne dust than Earth's default, tinted so it scatters warm.
    atmosphere.get_component_by_class(unreal.SkyAtmosphereComponent).set_editor_properties({
        "mie_scattering_scale": 0.012, "mie_scattering": unreal.LinearColor(1.0, 0.72, 0.50, 1.0), "mie_absorption_scale": 0.0006})
    dome = spawn(unreal.StaticMeshActor, "Sky Dome", "Sky")
    shape = unreal.load_asset("/Engine/EngineSky/SM_SkySphere")
    size = 6000000.0 / shape.get_bounds().box_extent.x  # 60 km, beyond the last ring of desert
    dome.static_mesh_component.set_static_mesh(shape)
    dome.static_mesh_component.set_material(0, sky_material)
    dome.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    dome.static_mesh_component.set_editor_properties({"cast_shadow": False, "visible_in_ray_tracing": False, "affect_distance_field_lighting": False})
    dome.set_actor_scale3d(unreal.Vector(size, size, size))
    sky = spawn(unreal.SkyLight, "SkyLight", "Sky")
    sky.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    sky.light_component.set_editor_properties({"real_time_capture": True, "intensity": 1.0})
    fog = spawn(unreal.ExponentialHeightFog, "Dust Haze", "Sky", z=0.0)
    fog.component.set_editor_properties({"fog_density": 0.003,
                                         # Scatter the sky's light back warm and bright, as airborne dust does; untinted it leaves a dark blue horizon.
                                         "sky_atmosphere_ambient_contribution_color_scale": unreal.LinearColor(4.2, 2.7, 1.5, 1.0),
                                         # Matches the night sky at the horizon. Invisible by day, when the sky is thousands of times brighter.
                                         "fog_inscattering_luminance": unreal.LinearColor(0.060, 0.058, 0.085, 1.0),
                                         "fog_height_falloff": 0.05, "start_distance": 2000.0, "enable_volumetric_fog": True,
                                         "volumetric_fog_scattering_distribution": 0.55, "volumetric_fog_extinction_scale": 1.0,
                                         "volumetric_fog_distance": 40000.0, "volumetric_fog_albedo": unreal.Color(r=245, g=214, b=184, a=255)})
    grade = spawn(unreal.PostProcessVolume, "Grade", "Sky")
    grade.set_editor_property("unbound", True)
    settings = grade.get_editor_property("settings")
    values = {"auto_exposure_method": unreal.AutoExposureMethod.AEM_HISTOGRAM, "auto_exposure_max_brightness": 15.0,
              "auto_exposure_bias": 0.35, "auto_exposure_speed_up": 6.0, "auto_exposure_speed_down": 4.0, "bloom_intensity": 0.45,
              "vignette_intensity": 0.28, "lumen_final_gather_quality": 1.5, "lumen_reflection_quality": 1.5,
              # Shade ray hits with real materials: the cheaper surface cache leaves vaults and arcades black.
              "lumen_ray_lighting_mode": unreal.LumenRayLightingModeOverride.HIT_LIGHTING,
              "local_exposure_highlight_contrast_scale": 0.75, "local_exposure_shadow_contrast_scale": 0.75}
    for key, value in values.items():
        settings.set_editor_property("override_" + key, True)
        settings.set_editor_property(key, value)
    grade.set_editor_property("settings", settings)
    return sun, moon, grade


def place_lamps():
    """A light under each post, and rings of them inside the well."""
    points = [(x + 0.9 * _cos(yaw + 90), y + 0.9 * _sin(yaw + 90), z + 2.6) for x, y, z, yaw in plan.lamp_points()]
    for tier in range(1, plan.WELL_TIERS + 1, 3):
        r = plan.R_WELL - tier * plan.TIER_DEPTH - 1.5
        points += [(r * _cos(22.5 * i + 11.25), r * _sin(22.5 * i + 11.25), -tier * plan.TIER_DROP + 2.4) for i in range(16)]
    points += [(113.0 * _cos(i * 10), 113.0 * _sin(i * 10), 6.0) for i in range(36)]
    points += [(222.0 + 12.0 * i, 0.0, plan.city_height(222.0 + 12.0 * i) + 7.4) for i in range(23)]
    lamps = []
    for i, (x, y, z) in enumerate(points):
        lamp = spawn(unreal.PointLight, f"Lamp_{i:03}", "Lamps", x, y, z)
        lamp.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        lamp.light_component.set_editor_properties({"intensity_units": unreal.LightUnits.CANDELAS, "intensity": 0.0, "attenuation_radius": 1900.0,
                                                    "use_temperature": True, "temperature": 2500.0, "source_radius": 14.0})
        lamps.append(lamp)
    return lamps


def _cos(deg):
    return unreal.MathLibrary.deg_cos(deg)


def _sin(deg):
    return unreal.MathLibrary.deg_sin(deg)


def place_wayfinding():
    listed = places.places()
    for p in listed:
        pitch, yaw = p.angles()
        lift = 0.0 if p.aerial else 1.0
        marker = spawn(unreal.LandmarkMarker, p.title, "Places", p.eye[0], p.eye[1], p.eye[2] + lift, rotator(pitch, yaw))
        marker.set_editor_properties({"title": p.title, "blurb": p.blurb, "focus": unreal.Vector(*(c * M for c in p.focus[:3])),
                                      "radius": p.radius * M, "order": p.order, "aerial": p.aerial})
    start = listed[0]
    spawn(unreal.PlayerStart, "Start", "Places", start.eye[0], start.eye[1], start.eye[2] + 1.0, rotator(yaw=180.0))
    spawn(unreal.RouteMarker, "Gate To Well", "Places").set_editor_property("points", [unreal.Vector(*(c * M for c in q)) for q in places.route()])
    return len(listed)


def clear_generated():
    """Empty the level, then delete generated assets, users before the things they use: a referenced asset cannot be deleted."""
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if unreal.EditorAssetLibrary.does_asset_exist(MAP):
        levels.load_level(MAP)
        # Match the two built-in actors exactly: volumes are brushes too, and a leftover one keeps overriding the new exposure.
        def old():
            return [a for a in ACTORS.get_all_level_actors() if type(a) not in (unreal.WorldSettings, unreal.Brush)]
        ACTORS.destroy_actors(old())
        if old():
            raise RuntimeError(f"could not clear the previous level: {[a.get_actor_label() for a in old()]}")
        levels.save_current_level()
    unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
    unreal.SystemLibrary.collect_garbage()
    lib = unreal.EditorAssetLibrary
    kinds = (unreal.StaticMesh, unreal.MaterialInstanceConstant, unreal.Material, unreal.MaterialParameterCollection, unreal.Texture2D)
    paths = [str(p).split(".")[0] for p in lib.list_assets(ROOT)]
    for kind in kinds:
        for path in paths:
            if lib.does_asset_exist(path) and str(lib.find_asset_data(path).asset_class_path.asset_name) == kind.__name__:
                lib.delete_asset(path)
    left = [p for p in paths if lib.does_asset_exist(p)]
    if left:
        raise RuntimeError(f"could not clear the previous build: {left}")


def build(materials, mpc):
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not (levels.load_level(MAP) if unreal.EditorAssetLibrary.does_asset_exist(MAP) else levels.new_level(MAP)):
        raise RuntimeError("could not open the level")

    kit = {**kit_houses.build(), **kit_civic.build(), **kit_props.build()}
    assets = {name: make_mesh(name, mesh, materials, SOFT) for name, mesh in kit.items()}
    unreal.log(f"HALQAVAR_BUILD kit meshes: {len(assets)}")
    ground = {name: make_mesh(name, mesh, materials) for name, mesh in terrain.build().items()}
    unreal.log(f"HALQAVAR_BUILD ground sectors: {len(ground)}")
    unreal.log(f"HALQAVAR_BUILD placed pieces: {place_kit(assets)}")
    place_ground(ground)
    sun, moon, grade = place_sky(materials["sky"])
    lamps = place_lamps()
    cycle = spawn(unreal.DayCycle, "Day Cycle", "Sky")
    cycle.set_editor_properties({"sun": sun, "moon": moon, "grade": grade, "lamps": lamps, "city_parameters": mpc, "hour": 8.0})
    unreal.log(f"HALQAVAR_BUILD lamps: {len(lamps)}, places: {place_wayfinding()}")
    if not levels.save_current_level():
        raise RuntimeError("could not save the level")
