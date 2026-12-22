"""Creates textures, the parameter collection and every material. Runs inside the Unreal editor."""
import os

import unreal

ROOT = "/Game/City"
FUNCTIONS = "/Engine/Functions/Engine_MaterialFunctions01/Texturing/"
LIB = unreal.MaterialEditingLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()

# Shared surface shading. Tex is the triplanar detail map, P is world position in metres, Mix is (course height, dust, streaks, joints).
SURFACE_CODE = """
float hashed = frac(sin(floor(P.z / max(Mix.x, 0.01)) * 12.9898 + Rand * 7.13) * 43758.5453);
float3 c = lerp(ColorA, ColorB, saturate(Tex.r * 0.85 + (Rand - 0.5) * 0.7));
c *= 0.84 + 0.32 * Tex.g;
float wall = 1.0 - abs(N.z);
if (Mix.x > 0.0)
{
    float f = frac(P.z / Mix.x) * Mix.x;
    float seam = smoothstep(0.0, 0.035, f) * smoothstep(0.0, 0.02, Mix.x - f);
    c *= lerp(1.0, (0.62 + 0.38 * seam) * (0.90 + 0.20 * hashed), smoothstep(0.35, 0.8, wall));
}
c *= lerp(1.0, 0.72 + 0.42 * Tex.b, Mix.z * wall);
c *= lerp(1.0, 0.70 + 0.30 * Tex.g, Mix.w);
float dust = saturate(N.z * 1.6 - 0.6) * Mix.y * (0.55 + 0.6 * Tex.r);
c = lerp(c, float3(0.56, 0.36, 0.23), saturate(dust));
Rough = saturate(lerp(BaseRough * (0.85 + 0.3 * Tex.g), 0.95, saturate(dust)));
Metal = BaseMetal * (1.0 - saturate(dust * 1.5));
Detail -= 2.0 * min(0.0, dot(N, Detail)) * N;  // the engine's projection assumes faces that look up; mirror it for ceilings
Bump = normalize(lerp(N, Detail, Relief));
return c;
"""

GROUND_CODE = """
float slope = 1.0 - saturate(N.z);
float away = smoothstep(40.0, 260.0, Depth * 0.01);  // detail tiles visibly from the air, so hand over to broad variation
Sand = lerp(Sand, float3(0.5, 0.5, Macro.r), away);
Pave = lerp(Pave, float3(0.5, 0.8, 0.5), away * 0.8);
float rocky = saturate(Mask.g * 1.2 + smoothstep(0.16, 0.34, slope));
float bed = frac(sin(floor(P.z / 5.5 + Sand.b * 0.8) * 91.7) * 4375.85);
float3 sand = lerp(float3(0.60, 0.37, 0.225), float3(0.71, 0.47, 0.30), Sand.b) * (0.90 + 0.14 * Sand.r) * (0.94 + 0.12 * Sand.g) * (0.86 + 0.28 * Macro.g);
float3 rock = lerp(float3(0.30, 0.155, 0.105), float3(0.52, 0.31, 0.21), bed) * (0.7 + 0.5 * Sand.g);
float3 pave = lerp(float3(0.43, 0.30, 0.235), float3(0.60, 0.455, 0.365), Pave.r) * (0.74 + 0.26 * Pave.g);
float drift = smoothstep(0.55, 0.85, Sand.b) * 0.55;
float paved = saturate(Mask.r * 1.4 - drift * 0.8);
Rough = lerp(lerp(0.92, 0.88, rocky), 0.72, paved);
Bump = normalize(lerp(lerp(SandN, PaveN, paved), N, lerp(0.15 + 0.85 * away, 0.55, paved)));
return lerp(lerp(sand, rock, rocky * step(0.05, Mask.g + slope)), pave, paved);
"""

WINDOW_CODE = """
float pick = frac(sin(dot(floor(P / 2.5), float3(12.99, 78.23, 37.72)) + Rand * 9.0) * 43758.55);
Glow = step(0.42, pick) * Night * lerp(float3(1.0, 0.42, 0.13), float3(1.0, 0.62, 0.30), frac(pick * 7.0)) * 14.0;
return float3(0.025, 0.030, 0.035);
"""

FABRIC_CODE = """
float h = frac(Rand * 5.17 + floor(frac(Rand * 13.3) * 3.0) * 0.21);
float3 dyed = h < 0.30 ? float3(0.055, 0.085, 0.26) : h < 0.62 ? float3(0.78, 0.36, 0.055) : h < 0.82 ? float3(0.70, 0.60, 0.46) : float3(0.42, 0.075, 0.085);
float weave = 0.88 + 0.2 * Tex.g;
return dyed * weave * (0.85 + 0.25 * Tex.r);
"""

SKY_CODE = """
float3 v = -View;
float3 q = v * 190.0;
float3 cell = floor(q);
float3 h = frac(sin(float3(dot(cell, float3(127.1, 311.7, 74.7)), dot(cell, float3(269.5, 183.3, 246.1)), dot(cell, float3(113.5, 271.9, 124.6)))) * 43758.5453);
float star = (1.0 - smoothstep(0.0, 0.16, length(frac(q) - 0.25 - h * 0.5))) * step(0.965, frac(h.x * 57.3 + h.y * 13.1));
float across = dot(v, normalize(float3(0.35, 0.62, 0.70))) * 3.2;
float band = exp(-across * across);
float up = saturate(v.z);
float3 night = lerp(float3(0.060, 0.058, 0.085), float3(0.010, 0.016, 0.040), sqrt(up)) + band * float3(0.030, 0.028, 0.040);
night += star * (0.6 + 6.0 * h.z * h.z) * lerp(float3(1.0, 0.82, 0.62), float3(0.72, 0.84, 1.0), h.y) * smoothstep(0.0, 0.18, v.z);
// One invalid pixel here would stall the camera's exposure, so keep every term finite.
return min(max(Air, 0.0), 1e5) + min(max(Disk, 0.0), 1e7) + max(night, 0.0) * Night;
"""

LEAF_CODE = "return lerp(float3(0.085, 0.13, 0.045), float3(0.20, 0.23, 0.085), saturate(Tex.r + (Rand - 0.5) * 0.6)) * (0.8 + 0.4 * Tex.g);"

#            colour A             colour B             rough metal  course dust streak joints detail size, texture, relief
SURFACES = {
    "stone":     ((0.47, 0.285, 0.215), (0.62, 0.415, 0.315), 0.86, 0.0, 1.20, 0.55, 0.65, 0.0, 6.0, "Grain", 0.55),
    "plinth":    ((0.245, 0.165, 0.145), (0.34, 0.235, 0.20), 0.82, 0.0, 0.60, 0.45, 0.50, 0.0, 5.0, "Grain", 0.5),
    "lime":      ((0.73, 0.645, 0.535), (0.83, 0.765, 0.665), 0.78, 0.0, 0.0, 0.40, 0.45, 0.0, 5.0, "Grain", 0.22),
    "verdigris": ((0.115, 0.27, 0.225), (0.27, 0.42, 0.345), 0.52, 0.55, 0.0, 0.25, 0.80, 0.0, 3.0, "Grain", 0.14),
    "wood":      ((0.115, 0.062, 0.038), (0.21, 0.125, 0.078), 0.68, 0.0, 0.0, 0.20, 0.90, 0.0, 2.0, "Grain", 0.25),
    "pave":      ((0.45, 0.32, 0.25), (0.62, 0.475, 0.385), 0.74, 0.0, 0.0, 0.22, 0.0, 1.0, 5.4, "Pave", 0.45),
    "soil":      ((0.115, 0.072, 0.048), (0.19, 0.125, 0.08), 0.95, 0.0, 0.0, 0.15, 0.0, 0.0, 3.0, "Grain", 0.8),
    "rock":      ((0.31, 0.165, 0.115), (0.50, 0.30, 0.205), 0.90, 0.0, 0.0, 0.70, 0.55, 0.0, 9.0, "Grain", 0.9),
    "net":       ((0.60, 0.62, 0.60), (0.72, 0.74, 0.72), 0.38, 0.0, 0.0, 0.0, 0.0, 0.0, 2.0, "Grain", 0.0),
    "shadow":    ((0.012, 0.009, 0.008), (0.02, 0.015, 0.012), 0.95, 0.0, 0.0, 0.0, 0.0, 0.0, 4.0, "Grain", 0.0),
}


def struct(cls, **props):
    """Some engine structs reject constructor arguments from Python, so set their fields afterwards."""
    value = cls()
    value.set_editor_properties(props)
    return value


def fresh(name, folder, cls, factory):
    asset = TOOLS.create_asset(name, f"{ROOT}/{folder}", cls, factory)
    if not asset:
        raise RuntimeError(f"could not create {ROOT}/{folder}/{name}")
    return asset


def import_textures(source):
    out = {}
    for file in sorted(os.listdir(source)):
        name, ext = os.path.splitext(file)
        if ext != ".png":
            continue
        task = unreal.AssetImportTask()
        task.set_editor_properties({"filename": os.path.join(source, file), "destination_path": f"{ROOT}/Textures", "destination_name": name,
                                    "automated": True, "replace_existing": True, "save": False})
        TOOLS.import_asset_tasks([task])
        tex = unreal.load_asset(f"{ROOT}/Textures/{name}")
        if not tex:
            raise RuntimeError(f"texture import failed: {name}")
        is_normal = name.endswith("N")
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP if is_normal
                                else unreal.TextureCompressionSettings.TC_MASKS)
        out[name] = tex
    return out


class Graph:
    """Thin wrapper that raises when a connection fails instead of silently leaving an input empty."""

    def __init__(self, name):
        self.mat = fresh(name, "Materials", unreal.Material, unreal.MaterialFactoryNew())
        self.mat.set_editor_property("used_with_instanced_static_meshes", True)
        self.mat.set_editor_property("used_with_nanite", True)
        self.row = 0

    def node(self, cls, **props):
        self.row += 1
        e = LIB.create_material_expression(self.mat, getattr(unreal, "MaterialExpression" + cls), -300 - 260 * (self.row % 5), 130 * self.row - 900)
        for key, value in props.items():
            e.set_editor_property(key, value)
        return e

    def link(self, src, dst, pin):
        node, out = src if isinstance(src, tuple) else (src, "")
        if not LIB.connect_material_expressions(node, out, dst, pin):
            raise RuntimeError(f"{self.mat.get_name()}: cannot connect {node.get_class().get_name()}[{out}] to {pin}")

    def output(self, src, prop):
        node, out = src if isinstance(src, tuple) else (src, "")
        if not LIB.connect_material_property(node, out, getattr(unreal.MaterialProperty, prop)):
            raise RuntimeError(f"{self.mat.get_name()}: cannot connect output {prop}")

    def scalar(self, name, value):
        return self.node("ScalarParameter", parameter_name=name, default_value=value)

    def vector(self, name, rgb):
        return self.node("VectorParameter", parameter_name=name, default_value=unreal.LinearColor(*rgb, 1.0))

    def world(self):
        """World position in metres, small enough for ordinary float maths."""
        scaled = self.node("Divide", const_b=100.0)
        self.link(self.node("WorldPosition"), scaled, "A")
        short = self.node("TruncateLWC")
        self.link(scaled, short, "")
        return short

    def triplanar(self, texture, size, is_normal=False):
        """World-aligned sample. texture and size are nodes; size is in centimetres."""
        call = self.node("MaterialFunctionCall", material_function=unreal.load_asset(FUNCTIONS + ("WorldAlignedNormal" if is_normal else "WorldAlignedTexture")))
        self.link(texture, call, "TextureObject")
        triple = self.node("AppendVector")
        pair = self.node("AppendVector")
        self.link(size, pair, "A"), self.link(size, pair, "B"), self.link(pair, triple, "A"), self.link(size, triple, "B")
        self.link(triple, call, "TextureSize")
        return call, "XYZ Texture"

    def custom(self, code, inputs, outputs=(), kind="CMOT_FLOAT3"):
        c = self.node("Custom", code=code, output_type=getattr(unreal.CustomMaterialOutputType, kind),
                      inputs=[struct(unreal.CustomInput, input_name=n) for n in inputs],
                      additional_outputs=[struct(unreal.CustomOutput, output_name=n, output_type=getattr(unreal.CustomMaterialOutputType, t)) for n, t in outputs])
        for name, src in inputs.items():
            self.link(src, c, name)
        return c

    def finish(self):
        LIB.layout_material_expressions(self.mat)
        LIB.recompile_material(self.mat)
        return self.mat


def city_parameters():
    mpc = fresh("MPC_City", "Materials", unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    mpc.set_editor_property("scalar_parameters", [struct(unreal.CollectionScalarParameter, parameter_name="Night", default_value=0.0)])
    return mpc


def surface_master(tex):
    g = Graph("M_Surface")
    size = g.scalar("DetailSize", 600.0)
    sample = g.triplanar(g.node("TextureObjectParameter", parameter_name="Detail", texture=tex["T_Grain"],
                                sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS), size)
    bump = g.triplanar(g.node("TextureObjectParameter", parameter_name="DetailNormal", texture=tex["T_GrainN"],
                              sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL), size, True)
    mix = g.node("VectorParameter", parameter_name="Mix", default_value=unreal.LinearColor(0, 0, 0, 0))
    body = g.custom(SURFACE_CODE, {
        "Tex": sample, "P": g.world(), "N": g.node("VertexNormalWS"), "Rand": g.node("PerInstanceRandom"), "ColorA": g.vector("ColorA", (0.5, 0.4, 0.3)),
        "ColorB": g.vector("ColorB", (0.6, 0.5, 0.4)), "Detail": bump, "Relief": g.scalar("Relief", 0.5),
        "Mix": (mix, "RGBA"), "BaseRough": g.scalar("Roughness", 0.8), "BaseMetal": g.scalar("Metallic", 0.0),
    }, [("Rough", "CMOT_FLOAT1"), ("Metal", "CMOT_FLOAT1"), ("Bump", "CMOT_FLOAT3")])
    g.mat.set_editor_property("tangent_space_normal", False)
    g.output((body, "return"), "MP_BASE_COLOR"), g.output((body, "Rough"), "MP_ROUGHNESS"), g.output((body, "Metal"), "MP_METALLIC")
    g.output((body, "Bump"), "MP_NORMAL")
    return g.finish()


def surface_instance(master, name, spec, tex):
    a, b, rough, metal, course, dust, streak, joints, metres, detail, relief = spec
    mi = fresh("MI_" + name.capitalize(), "Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    LIB.set_material_instance_parent(mi, master)
    LIB.set_material_instance_vector_parameter_value(mi, "ColorA", unreal.LinearColor(*a, 1))
    LIB.set_material_instance_vector_parameter_value(mi, "ColorB", unreal.LinearColor(*b, 1))
    LIB.set_material_instance_vector_parameter_value(mi, "Mix", unreal.LinearColor(course, dust, streak, joints))
    LIB.set_material_instance_scalar_parameter_value(mi, "Roughness", rough)
    LIB.set_material_instance_scalar_parameter_value(mi, "Metallic", metal)
    LIB.set_material_instance_scalar_parameter_value(mi, "DetailSize", metres * 100.0)
    LIB.set_material_instance_scalar_parameter_value(mi, "Relief", relief)
    LIB.set_material_instance_texture_parameter_value(mi, "Detail", tex[f"T_{detail}"])
    LIB.set_material_instance_texture_parameter_value(mi, "DetailNormal", tex[f"T_{detail}N"])
    LIB.update_material_instance(mi)
    return mi


def ground_material(tex):
    g = Graph("M_Ground")

    def sample(name, metres, is_normal=False):
        kind = unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL if is_normal else unreal.MaterialSamplerType.SAMPLERTYPE_MASKS
        return g.triplanar(g.node("TextureObject", texture=tex[name], sampler_type=kind), g.node("Constant", r=metres * 100.0), is_normal)

    body = g.custom(GROUND_CODE, {
        "Sand": sample("T_Sand", 9.0), "Pave": sample("T_Pave", 5.4), "SandN": sample("T_SandN", 9.0, True), "PaveN": sample("T_PaveN", 5.4, True),
        "P": g.world(), "N": g.node("VertexNormalWS"), "Mask": g.node("VertexColor"),
        "Macro": sample("T_Grain", 310.0), "Depth": g.node("PixelDepth"),
    }, [("Rough", "CMOT_FLOAT1"), ("Bump", "CMOT_FLOAT3")])
    g.mat.set_editor_property("tangent_space_normal", False)
    g.output((body, "return"), "MP_BASE_COLOR"), g.output((body, "Rough"), "MP_ROUGHNESS"), g.output((body, "Bump"), "MP_NORMAL")
    return g.finish()


def night_node(g, mpc):
    return g.node("CollectionParameter", collection=mpc, parameter_name="Night")


def window_material(mpc):
    g = Graph("M_Window")
    body = g.custom(WINDOW_CODE, {"P": g.world(), "Rand": g.node("PerInstanceRandom"), "Night": night_node(g, mpc)}, [("Glow", "CMOT_FLOAT3")])
    g.output((body, "return"), "MP_BASE_COLOR"), g.output((body, "Glow"), "MP_EMISSIVE_COLOR"), g.output(g.node("Constant", r=0.12), "MP_ROUGHNESS")
    return g.finish()


def lamp_material(mpc):
    g = Graph("M_Lamp")
    glow = g.custom("return lerp(0.35, 60.0, Night) * float3(1.0, 0.56, 0.22);", {"Night": night_node(g, mpc)})
    g.output(g.node("Constant3Vector", constant=unreal.LinearColor(0.85, 0.72, 0.52, 1)), "MP_BASE_COLOR"), g.output(glow, "MP_EMISSIVE_COLOR")
    g.output(g.node("Constant", r=0.35), "MP_ROUGHNESS")
    return g.finish()


def water_material(tex):
    g = Graph("M_Water")
    ripple = g.custom("""
float t = T * 0.35;
float2 q = P.xy;
float a = sin(q.x * 3.1 + t * 2.0 + sin(q.y * 1.7 + t)) + sin(q.y * 4.3 - t * 1.6 + sin(q.x * 2.3 - t));
float b = cos(q.y * 3.7 + t * 1.4 + sin(q.x * 1.9 + t)) + cos(q.x * 5.1 - t * 1.9);
return normalize(float3(a * 0.012, b * 0.012, 1.0));""", {"P": g.world(), "T": g.node("Time")})
    g.mat.set_editor_property("tangent_space_normal", False)
    g.output(ripple, "MP_NORMAL"), g.output(g.node("Constant3Vector", constant=unreal.LinearColor(0.005, 0.024, 0.026, 1)), "MP_BASE_COLOR")
    g.output(g.node("Constant", r=0.04), "MP_ROUGHNESS"), g.output(g.node("Constant", r=0.6), "MP_SPECULAR")
    return g.finish()


def sky_material(mpc):
    """Real atmosphere by day; stars and a faint band of haze after dusk."""
    g = Graph("M_Sky")
    g.mat.set_editor_properties({"shading_model": unreal.MaterialShadingModel.MSM_UNLIT, "is_sky": True, "two_sided": True})
    body = g.custom(SKY_CODE, {"View": g.node("CameraVectorWS"), "Night": night_node(g, mpc), "Air": g.node("SkyAtmosphereViewLuminance"),
                               "Disk": g.node("SkyAtmosphereLightDiskLuminance")})
    g.output(body, "MP_EMISSIVE_COLOR")
    return g.finish()


def sheet_material(name, code, transmit, tex):
    """Thin cloth and leaves: light passes through from behind."""
    g = Graph(name)
    sample = g.triplanar(g.node("TextureObject", texture=tex["T_Grain"], sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS), g.node("Constant", r=150.0))
    body = g.custom(code, {"Tex": sample, "Rand": g.node("PerInstanceRandom")})
    g.mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    through = g.node("Multiply", const_b=transmit)
    g.link(body, through, "A")
    g.output(body, "MP_BASE_COLOR"), g.output(through, "MP_SUBSURFACE_COLOR"), g.output(g.node("Constant", r=0.85), "MP_ROUGHNESS")
    return g.finish()


def build(source_art):
    """Returns ({kit material name: asset}, parameter collection)."""
    tex, mpc = import_textures(source_art), city_parameters()
    master = surface_master(tex)
    out = {name: surface_instance(master, name, spec, tex) for name, spec in SURFACES.items()}
    out.update(ground=ground_material(tex), window=window_material(mpc), lamp=lamp_material(mpc), sky=sky_material(mpc), water=water_material(tex),
               cloth=sheet_material("M_Cloth", FABRIC_CODE, 0.75, tex), leaf=sheet_material("M_Leaf", LEAF_CODE, 0.6, tex))
    return out, mpc
