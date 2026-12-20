"""Build /Game/Maps/L_ContextShowcase: every StudentKit mesh placed in context.

A small town block. A street runs along X through the middle.
  South side (+Y): bedroom, living room, diner, office (cut-away rooms, open to the street)
  North side (-Y): park, and a warehouse with storage, stairs, an armory and a prison cell
  Behind the rooms (+Y, through the alleys): the material gallery (every material on a
  swatch, world-aligned panels, and material variants on real props)
Each zone goes in its own World Outliner folder, gets a floating label and a camera.
Every mesh (and every gallery material) gets a floating name that turns to face you and
fades in when you are close. The level uses the First Person template's game mode, so
Play drops you on the street: WASD to walk, mouse to look, Space to jump.

Run from the project folder (no -nullrhi: the floating-name material needs a renderer to compile):
  UnrealEditor-Cmd ImportTest.uproject -ExecutePythonScript=<abs path>/Tools/build_context_showcase.py \
      -unattended -nosplash -nosound
Re-running rebuilds the level in place. Delete Content/Showcase/Materials first to rebuild the label materials.
Needs: StudentKit v1.2+ in Content/StudentKit, and the First Person template content in
Content/FirstPerson, Content/Characters and Content/Input.

Pack conventions (StudentKit README): fronts face +Y, cars and blasters point +X,
pivots at the floor centre. Door leaf goes at (-50,0,0) from its frame (hinge),
locker door at (-18.3,22.5,9) from its frame, button cap at Z=7 on its base.
"""
import math
import random
import unreal

LEVEL = "/Game/Maps/L_ContextShowcase"
CUBE = "/Engine/BasicShapes/Cube"
MAT_ROOT = "/Game/StudentKit/Materials"
QUIT_WHEN_DONE = True

random.seed(17)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ar = unreal.AssetRegistryHelpers.get_asset_registry()

# ---------------------------------------------------------------- asset lookup
MESH = {}
for a in ar.get_assets_by_path("/Game/StudentKit/Meshes", recursive=True):
    if str(a.asset_class_path.asset_name) == "StaticMesh":
        MESH[str(a.asset_name)] = str(a.package_name)
MATS = {}
for a in ar.get_assets_by_path(MAT_ROOT, recursive=True):
    MATS[str(a.asset_name)] = str(a.package_name)

_cache = {}


def load(path):
    if path not in _cache:
        obj = unreal.load_asset(path)
        if obj is None:
            raise RuntimeError("missing asset " + path)
        _cache[path] = obj
    return _cache[path]


def mat(name):
    return load(MATS[name])


def mesh_height(name):
    bb = load(MESH[name]).get_bounding_box()
    return bb.max.z - bb.min.z


used = set()


def rot(yaw=0.0, pitch=0.0, roll=0.0):
    return unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)


NAME_QUEUE = []          # (actor, text) for floating names, made once everything is placed
named = set()


def place(name, x, y, z, yaw=0.0, folder="", pitch=0.0, roll=0.0, scale=1.0, mats=None, label=None,
          swap=None, tag=None, name_size=None):
    """Spawn a StudentKit mesh.
    mats: {slot_index: material_name}; swap: {current_material_name: new_material_name}.
    tag: floating name text. Default: the mesh name on its first placement only; False for none."""
    used.add(name)
    act = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, z), rot(yaw, pitch, roll))
    smc = act.static_mesh_component
    smc.set_static_mesh(load(MESH[name]))
    if isinstance(scale, (int, float)):
        scale = (scale, scale, scale)
    act.set_actor_scale3d(unreal.Vector(*scale))
    for slot, m in (mats or {}).items():
        smc.set_material(slot, mat(m))
    if swap:
        for i, sm in enumerate(load(MESH[name]).static_materials):
            cur = sm.material_interface.get_name() if sm.material_interface else None
            if cur in swap:
                smc.set_material(i, mat(swap[cur]))
    act.set_actor_label(label or name)
    act.set_folder_path(folder)
    if tag is None and name not in named:
        tag = name
    if tag:
        named.add(name)
        NAME_QUEUE.append((act, tag, folder, name_size))
    return act


def offset(x, y, yaw, dx, dy):
    """World position of a point (dx, dy) relative to (x, y) rotated by yaw."""
    r = math.radians(yaw)
    return x + dx * math.cos(r) - dy * math.sin(r), y + dx * math.sin(r) + dy * math.cos(r)


def block(x0, x1, y0, y1, z0, z1, material, folder, label="Block"):
    """Axis-aligned box from the engine cube (100 cm, centred pivot)."""
    act = eas.spawn_actor_from_class(
        unreal.StaticMeshActor,
        unreal.Vector((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), rot())
    smc = act.static_mesh_component
    smc.set_static_mesh(load(CUBE))
    act.set_actor_scale3d(unreal.Vector((x1 - x0) / 100, (y1 - y0) / 100, (z1 - z0) / 100))
    smc.set_material(0, mat(material))
    act.set_actor_label(label)
    act.set_folder_path(folder)
    return act


def wall(axis, a0, a1, c, z0, h, material, folder, t=20, gaps=()):
    """Wall running along axis 'x' or 'y' from a0 to a1, centred on c across.
    gaps: (centre, width, height) door openings; a lintel fills above each."""
    cuts = sorted(gaps)
    pos = a0
    pieces = []
    for gc, gw, gh in cuts:
        pieces.append((pos, gc - gw / 2, z0, z0 + h))
        pieces.append((gc - gw / 2, gc + gw / 2, z0 + gh, z0 + h))
        pos = gc + gw / 2
    pieces.append((pos, a1, z0, z0 + h))
    for p0, p1, zz0, zz1 in pieces:
        if p1 - p0 < 1 or zz1 - zz0 < 1:
            continue
        if axis == "x":
            block(p0, p1, c - t / 2, c + t / 2, zz0, zz1, material, folder, "Wall")
        else:
            block(c - t / 2, c + t / 2, p0, p1, zz0, zz1, material, folder, "Wall")


def door(frame, leaf, x, y, yaw, open_deg, folder):
    """Door frame plus its leaf hung on the hinge, opened by open_deg."""
    place(frame, x, y, F, yaw, folder)
    lx, ly = offset(x, y, yaw, -50, 0)
    place(leaf, lx, ly, F, yaw + open_deg, folder)


# ---------------------------------------------------------------- floating-name materials
LABEL_MAT = "/Game/Showcase/Materials/M_ShowcaseLabel"       # billboard + fades with distance
ZONE_MAT = "/Game/Showcase/Materials/MI_ShowcaseLabel_Zone"  # billboard, never fades
NAME_FADE = 1400.0                                           # cm: item names show inside this


def build_label_materials():
    """Copy of the engine text material that turns to face the camera (yaw only, via
    World Position Offset) and fades out past FadeDistance. Text actors stay at yaw 0."""
    mel = unreal.MaterialEditingLibrary
    eal = unreal.EditorAssetLibrary
    if eal.does_asset_exist(LABEL_MAT) and eal.does_asset_exist(ZONE_MAT):
        return   # already built; delete Content/Showcase/Materials to rebuild them
    m = eal.duplicate_asset("/Engine/EngineMaterials/DefaultTextMaterialOpaque", LABEL_MAT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    vc = mel.get_material_property_input_node(m, unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(vc, "RGB", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    def node(cls, x, y, **props):
        n = mel.create_material_expression(m, cls, x, y)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    link = mel.connect_material_expressions
    cam = node(unreal.MaterialExpressionCameraPositionWS, -1200, 600)
    piv = node(unreal.MaterialExpressionActorPositionWS, -1200, 750)
    pos = node(unreal.MaterialExpressionWorldPosition, -1200, 900)
    sub = node(unreal.MaterialExpressionSubtract, -1000, 650)
    link(cam, "", sub, "A")
    link(piv, "", sub, "B")
    mx = node(unreal.MaterialExpressionComponentMask, -850, 600, r=True, g=False, b=False, a=False)
    my = node(unreal.MaterialExpressionComponentMask, -850, 700, r=False, g=True, b=False, a=False)
    link(sub, "", mx, "")
    link(sub, "", my, "")
    at = node(unreal.MaterialExpressionArctangent2, -700, 650)
    link(my, "", at, "Y")
    link(mx, "", at, "X")
    turns = node(unreal.MaterialExpressionDivide, -550, 650, const_b=6.2831853)
    link(at, "", turns, "A")
    axis = node(unreal.MaterialExpressionConstant3Vector, -550, 500, constant=unreal.LinearColor(0, 0, 1, 0))
    rot_ = node(unreal.MaterialExpressionRotateAboutAxis, -350, 650)
    link(axis, "", rot_, "NormalizedRotationAxis")
    link(turns, "", rot_, "RotationAngle")
    link(piv, "", rot_, "PivotPoint")
    link(pos, "", rot_, "Position")
    mel.connect_material_property(rot_, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    # distance fade on the opacity mask
    dist = node(unreal.MaterialExpressionDistance, -1000, 1050)
    link(cam, "", dist, "A")
    link(piv, "", dist, "B")
    fade_d = node(unreal.MaterialExpressionScalarParameter, -1000, 1200, parameter_name="FadeDistance",
                  default_value=NAME_FADE)
    left = node(unreal.MaterialExpressionSubtract, -800, 1100)
    link(fade_d, "", left, "A")
    link(dist, "", left, "B")
    ramp = node(unreal.MaterialExpressionDivide, -650, 1100, const_b=250.0)
    link(left, "", ramp, "A")
    sat = node(unreal.MaterialExpressionSaturate, -500, 1100)
    link(ramp, "", sat, "")
    mask = mel.get_material_property_input_node(m, unreal.MaterialProperty.MP_OPACITY_MASK)
    mul = node(unreal.MaterialExpressionMultiply, -300, 1000)
    link(mask, "", mul, "A")
    link(sat, "", mul, "B")
    mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_OPACITY_MASK)
    mel.recompile_material(m)
    eal.save_asset(LABEL_MAT)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    zi = tools.create_asset(ZONE_MAT.split("/")[-1], "/Game/Showcase/Materials", unreal.MaterialInstanceConstant,
                            unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(zi, m)
    mel.set_material_instance_scalar_parameter_value(zi, "FadeDistance", 1.0e7)
    eal.save_asset(ZONE_MAT)


def text_actor(text, x, y, z, size, material, folder, actor_label, color=(255, 255, 255)):
    act = eas.spawn_actor_from_class(unreal.TextRenderActor, unreal.Vector(x, y, z), rot())
    trc = act.text_render
    trc.set_text(text)
    trc.set_editor_property("horizontal_alignment", unreal.HorizTextAligment.EHTA_CENTER)
    trc.set_editor_property("vertical_alignment", unreal.VerticalTextAligment.EVRTA_TEXT_CENTER)
    trc.set_editor_property("world_size", size)
    trc.set_editor_property("text_render_color", unreal.Color(r=color[0], g=color[1], b=color[2], a=255))
    trc.set_editor_property("cast_shadow", False)
    trc.set_text_material(load(material))
    act.set_actor_label(actor_label)
    act.set_folder_path(folder)
    return act


def label(text, x, y, z, yaw, folder, size=110):
    """Zone title: always visible, turns to face you (yaw is ignored, kept for the call sites)."""
    text_actor(text, x, y, z, size, ZONE_MAT, folder,
               "Label_" + text.replace(" ", "_").replace("&", "and"), (255, 236, 160))


def make_floating_names():
    """One name per queued actor, just above its bounds; nudged up when names would overlap."""
    spots = []
    for act, text, folder, fixed in NAME_QUEUE:
        origin, ext = act.get_actor_bounds(False)
        size = fixed or max(5.0, min(16.0, max(ext.x, ext.y, ext.z) * 0.22))
        z = origin.z + ext.z + size * 0.9 + 4
        for sx, sy, sz, ss in spots:
            if abs(sx - origin.x) < 45 and abs(sy - origin.y) < 45 and abs(sz - z) < (ss + size) * 0.6:
                z = sz + (ss + size) * 0.65
        spots.append((origin.x, origin.y, z, size))
        text_actor(text, origin.x, origin.y, z, size, LABEL_MAT, folder + "/Names", "Name_" + text)


def camera(name, loc, look_at, folder="Cameras"):
    d = unreal.Vector(look_at[0] - loc[0], look_at[1] - loc[1], look_at[2] - loc[2])
    yaw = math.degrees(math.atan2(d.y, d.x))
    pitch = math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
    act = eas.spawn_actor_from_class(unreal.CameraActor, unreal.Vector(*loc), rot(yaw, pitch))
    act.set_actor_label(name)
    act.set_folder_path(folder)
    act.camera_component.set_editor_property("field_of_view", 70.0)
    return act


# ---------------------------------------------------------------- new level
build_label_materials()
if unreal.EditorAssetLibrary.does_asset_exist(LEVEL):
    # rebuild in place: open the existing level and clear it
    if not les.load_level(LEVEL):
        raise RuntimeError("could not open " + LEVEL)
    eas.destroy_actors([a for a in eas.get_all_level_actors()
                        if not isinstance(a, (unreal.WorldSettings, unreal.Brush))])
else:
    try:
        ok = les.new_level(LEVEL, False)
    except TypeError:
        ok = les.new_level(LEVEL)
    if not ok:
        raise RuntimeError("could not create " + LEVEL)

F = 10      # room / warehouse floor top
SW = 15     # sidewalk top
WALL_H = 300

# ---------------------------------------------------------------- lighting
G = "Lighting"
sun = eas.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 3000), rot(yaw=-35, pitch=-50))
sun.set_actor_label("Sun")
sun.set_folder_path(G)
lc = sun.get_component_by_class(unreal.DirectionalLightComponent)
lc.set_editor_property("intensity", 8.0)
try:
    lc.set_editor_property("atmosphere_sun_light", True)
except Exception:
    pass
for cls, lab in [(unreal.SkyAtmosphere, "SkyAtmosphere"), (unreal.ExponentialHeightFog, "HeightFog"),
                 (unreal.VolumetricCloud, "Clouds")]:
    a = eas.spawn_actor_from_class(cls, unreal.Vector(0, 0, 0), rot())
    a.set_actor_label(lab)
    a.set_folder_path(G)
sky = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 600), rot())
sky.set_actor_label("SkyLight")
sky.set_folder_path(G)
skc = sky.get_component_by_class(unreal.SkyLightComponent)
skc.set_editor_property("real_time_capture", True)
skc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
fog = [a for a in eas.get_all_level_actors() if isinstance(a, unreal.ExponentialHeightFog)][0]
fog.get_component_by_class(unreal.ExponentialHeightFogComponent).set_editor_property("fog_density", 0.004)
ps = eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(-3000, 0, 110), rot())
ps.set_folder_path(G)

# ---------------------------------------------------------------- ground and street
G = "Street"
block(-40000, 40000, -40000, 40000, -50, 0, "MI_WA_Grass", "Ground", "Ground_Grass")
block(-3300, 3300, -400, 400, -2, 1, "MI_WA_Asphalt", G, "Road")
block(-3300, 3300, 400, 750, -5, SW, "MI_WA_Concrete", G, "Sidewalk_South")
block(-3300, 3300, -750, -400, -5, SW, "MI_WA_Concrete", G, "Sidewalk_North")
for i in range(11):                                    # dashed centre line
    x = -3000 + i * 600
    block(x, x + 300, -8, 8, 0, 1.6, "MI_Plastic_White", G, "RoadLine")
block(-1450, -950, 750, 1500, -2, 1, "MI_WA_Asphalt", G, "Alley")

place("SM_Car_Sedan", -1900, 230, 1, 0, G)
place("SM_Car_Hatchback", -600, 235, 1, 0, G, mats={0: "MI_Car_Paint_Yellow"} if "MI_Car_Paint_Yellow" in MATS else None)
place("SM_Car_Hatchback", 2300, 235, 1, 0, G, label="SM_Car_Hatchback_Blue")
place("SM_Car_Van", 1000, -225, 1, 180, G)
for x in (-2500, -300, 2000):                          # street lamps, arms over the road
    place("SM_Lamppost_Street", x, -560, SW, 90, G)
for x in (-1300, 900):
    place("SM_Lamppost_Street", x, 560, SW, -90, G)
place("SM_Dumpster", -1200, 1330, 1, 0, G)
place("SM_Bin_Wheelie", -1330, 1000, 1, 180, G)
place("SM_Bin_Wheelie", -1240, 1000, 1, 180, G, mats={0: "MI_Plastic_Grey"})
place("SM_Bin_Wheelie", 2950, 660, SW, 180, G)
for i, (x, y) in enumerate([(640, -330), (640, -120), (1380, -330), (1380, -120), (700, 30), (1000, 40), (1300, 30)]):
    place("SM_Cone_Traffic" if i < 4 else "SM_Cone_Traffic_Small", x, y, 1, random.uniform(0, 90), G)
place("SM_Cone_Traffic", 1450, 60, 1, 0, G, roll=90, pitch=0, label="SM_Cone_Traffic_KnockedOver", tag=False)
place("SM_Bench_Simple", -2050, 620, SW, 0, G)
place("SM_Tumbleweed", 150, 280, 37, 30, G)
for i in range(6):                                     # railing along the warehouse frontage
    place("SM_Fence_Railing_200", 1600 + i * 200, -745, SW, 0, G)

# ---------------------------------------------------------------- south rooms
SY0, SY1 = 750, 1500         # room floor extent in Y (front open to the street)
BACK = SY1 - 20              # inner face of the back wall


def room(x0, x1, floor_mat, wall_mat, folder, left=True, right=True, left_gaps=(), right_gaps=()):
    block(x0, x1, SY0, SY1, -5, F, floor_mat, folder, "Floor")
    wall("x", x0, x1, SY1 - 10, F, WALL_H, wall_mat, folder)
    if left:
        wall("y", SY0, SY1 - 20, x0 + 10, F, WALL_H, wall_mat, folder, gaps=left_gaps)
    if right:
        wall("y", SY0, SY1 - 20, x1 - 10, F, WALL_H, wall_mat, folder, gaps=right_gaps)


ROOM_LABEL_Z = F + WALL_H + 90

# Bedroom ----------------------------------------------------------
G = "Bedroom"
X0, X1 = -3200, -2400
CX = (X0 + X1) / 2
room(X0, X1, "MI_WA_Wood_Floor_Oak", "MI_WA_Plaster_Blue", G, right_gaps=[(1000, 124, 232)])
place("SM_Bed_Double", CX - 200, BACK - 106, F, 180, G)
place("SM_Bed_Single", CX + 230, BACK - 101, F, 180, G)
place("SM_Bookshelf_Low", CX + 25, BACK - 18, F, 180, G)                     # bedside
place("SM_Key_House", CX + 45, BACK - 20, F + 90.5, 30, G)
place("SM_Drink_WaterBottle", CX, BACK - 15, F + 90, 0, G)
place("SM_Bookshelf_Tall", X0 + 38, 1150, F, -90, G)
place("SM_Bookshelf_Empty", X0 + 38, 1055, F, -90, G)
place("SM_Sofa_Armchair", CX - 220, 930, F, 30, G, mats={0: "MI_Fabric_Mustard"})
door("SM_Door_Wood_Frame", "SM_Door_Wood", X1 - 10, 1000, 90, 65, G)
label("BEDROOM", CX, BACK, ROOM_LABEL_Z, -90, G)

# Living room -------------------------------------------------------
G = "LivingRoom"
X0, X1 = -2400, -1450
CX = (X0 + X1) / 2
room(X0, X1, "MI_WA_Carpet_Grey", "MI_WA_Plaster_White", G, left=False)
place("SM_Sofa_3Seat", CX, BACK - 47, F, 180, G)
place("SM_Table_Coffee", CX, BACK - 230, F, 0, G)
place("SM_Drink_CoffeeMug", CX - 35, BACK - 225, F + 45, 20, G)
place("SM_Food_Donut", CX + 25, BACK - 235, F + 45, 0, G)
place("SM_Key_CarFob", CX + 60, BACK - 218, F + 46, -30, G)
place("SM_Sofa_Armchair", X1 - 80, BACK - 230, F, 90, G)
place("SM_Sofa_Armchair", X0 + 80, BACK - 230, F, -90, G, mats={0: "MI_Fabric_Green"}, label="SM_Sofa_Armchair_Green")
place("SM_Bookshelf_Low", X1 - 120, BACK - 18, F, 180, G)
place("SM_Drink_SodaCan", X1 - 140, BACK - 18, F + 90, 0, G)
place("SM_Table_Round", CX + 250, 930, F, 0, G)
place("SM_Chair_Wood", CX + 250, 855, F, 0, G)
place("SM_Food_Apple", CX + 240, 935, F + 75, 0, G)
label("LIVING ROOM", CX, BACK, ROOM_LABEL_Z, -90, G)

# Diner ------------------------------------------------------------
G = "Diner"
X0, X1 = -950, 350
CX = (X0 + X1) / 2
room(X0, X1, "MI_WA_Tiles_White", "MI_WA_Brick_White", G)
TX, TY = CX, BACK - 230
place("SM_Table_Dining", TX, TY, F, 0, G)
for dx in (-40, 40):
    place("SM_Chair_Wood", TX + dx, TY - 62, F, 0, G)
    place("SM_Chair_Wood", TX + dx, TY + 62, F, 180, G)
place("SM_Food_Burger", TX - 40, TY - 22, F + 75, 0, G)
place("SM_Food_PizzaSlice", TX + 40, TY - 20, F + 75, 15, G)
place("SM_Food_Apple", TX + 2, TY + 2, F + 75, 0, G)
place("SM_Food_Apple", TX + 10, TY - 6, F + 75, 70, G)
place("SM_Drink_SodaCan", TX - 25, TY + 20, F + 75, 0, G)
place("SM_Drink_SodaCan", TX + 55, TY + 18, F + 75, 0, G, mats={1: "MI_Drink_Can_Label_Blue"})
place("SM_Drink_WaterBottle", TX - 60, TY + 10, F + 75, 0, G)
for x, y in ((CX + 400, 960), (CX - 400, 960)):
    place("SM_Table_Round", x, y, F, 0, G)
    place("SM_Chair_Wood", x, y - 72, F, 0, G)
    place("SM_Chair_Wood", x, y + 72, F, 180, G)
place("SM_Drink_CoffeeMug", CX + 390, 955, F + 75, -60, G)
place("SM_Food_Donut", CX + 415, 970, F + 75, 0, G)
place("SM_Food_PizzaSlice", CX - 400, 955, F + 75, 100, G)
place("SM_Drink_SodaCan", CX - 380, 975, F + 75, 0, G, mats={1: "MI_Drink_Can_Label_Orange"})
place("SM_Bookshelf_Tall", X1 - 38, 1250, F, 90, G)      # pantry shelf on the right wall
label("DINER", CX, BACK, ROOM_LABEL_Z, -90, G)

# Office -----------------------------------------------------------
G = "Office"
X0, X1 = 900, 2500
CX = (X0 + X1) / 2
room(X0, X1, "MI_WA_Carpet_Grey", "MI_WA_Steel_Painted_Grey", G, right_gaps=[(1000, 124, 232)])
for x, desk in ((CX - 250, "SM_Desk_Steel"), (CX + 200, "SM_Desk_Wood")):
    place(desk, x, BACK - 32, F, 180, G)
    place("SM_Chair_Steel", x, BACK - 105, F, 0, G)
place("SM_Terminal_Desktop", CX - 250, BACK - 30, F + 75, 180, G)
place("SM_Terminal_Desktop", CX + 200, BACK - 30, F + 75, 180, G, label="SM_Terminal_Desktop_2")
place("SM_Drink_CoffeeMug", CX - 185, BACK - 50, F + 75, 200, G)
place("SM_Button_BigRed", CX + 275, BACK - 45, F + 75, 0, G)
place("SM_Health_FirstAidPouch", CX - 340, BACK - 15, F + 75, 180, G)
place("SM_FilingCabinet_4Drawer", X1 - 45, 1400, F, 90, G)
place("SM_FilingCabinet_2Drawer", X1 - 45, 1330, F, 90, G)
place("SM_FilingCabinet_2Drawer", X1 - 45, 1260, F, 90, G, label="SM_FilingCabinet_2Drawer_B")
place("SM_Locker_Bank3", X0 + 46, 1100, F, -90, G)
place("SM_Locker_Single", X0 + 46, 1178, F, -90, G)
LFX, LFY, LYAW = X0 + 44, 1220, -90                    # open locker: frame + hinged door
place("SM_Locker_Frame", LFX, LFY, F, LYAW, G)
dx, dy = offset(LFX, LFY, LYAW, -18.3, 22.5)
place("SM_Locker_Door", dx, dy, F + 9, LYAW + 100, G)
door("SM_Door_Wood_Frame", "SM_Door_Window", X1 - 10, 1000, 90, -60, G)
place("SM_Sign_Exit", X1 - 20, 1000, F + 262, 90, G)
block(X0 + 20, X1 - 20, 1090, 1110, F + 288, F + 300, "MI_Steel_Painted_Dark", G, "CeilingBeam")
place("SM_Sign_Exit_Hanging", CX + 450, 1100, F + 288, 0, G)
place("SM_Table_Round", CX - 50, 950, F, 0, G)
place("SM_Chair_Steel", CX - 130, 950, F, -90, G)
place("SM_Chair_Steel", CX + 30, 950, F, 90, G)
place("SM_Drink_WaterBottle", CX - 60, 940, F + 75, 0, G)
label("OFFICE", CX, BACK, ROOM_LABEL_Z, -90, G)

# ---------------------------------------------------------------- park
G = "Park"
NY0, NY1 = -1850, -750
block(-3200, -300, -1290, -1140, -2, 1, "MI_WA_Concrete", G, "Path")
place("SM_Tree_Oak", -2700, -1560, 0, 20, G)
place("SM_Tree_Pine", -1750, -1580, 0, 0, G)
place("SM_Tree_Birch", -850, -1560, 0, -40, G)
place("SM_Tree_Birch", -1250, -950, 0, 110, G, scale=0.85, label="SM_Tree_Birch_Small")
place("SM_Tree_Oak", -2950, -960, 0, 200, G, scale=0.7, mats={1: "MI_Leaves_Autumn"} if "MI_Leaves_Autumn" in MATS else None,
      label="SM_Tree_Oak_Autumn")
for i in range(14):
    place("SM_Bush_Hedge", -3100 + i * 200, -1810, 0, 0, G)
for x, y, yaw in ((-2200, -1500, 0), (-1300, -1480, 70), (-2100, -930, 140), (-550, -950, 220)):
    place("SM_Bush_Round", x, y, 0, yaw, G)
for x in (-2450, -1500, -550):
    place("SM_Lamppost_Park", x, -1330, 0, 0, G)
for i in range(14):                                    # picket fence on the street side, gate gap in the middle
    x = -3150 + i * 200
    if -1850 <= x <= -1450:
        continue
    place("SM_Fence_Picket_200", x, -790, 0, 0, G)
for i in range(5):                                     # tall panel fence on the west end
    place("SM_Fence_Panel_200", -3190, -1850 + i * 200, 0, 90, G)
place("SM_Bench_Park", -2100, -1060, 0, 0, G)          # you sit facing -Y, toward the path
place("SM_Bench_Park", -1000, -1060, 0, 0, G)
place("SM_Bench_Simple", -1500, -1390, 0, 0, G)
place("SM_Rock_Large", -400, -1600, 0, 35, G)
place("SM_Rock_Medium", -650, -1450, 0, 120, G)
place("SM_Rock_Small", -560, -1330, 0, 10, G)
place("SM_Rock_Small", -2950, -1250, 0, 200, G, tag=False)
place("SM_Tumbleweed", -1250, -1210, 37, 0, G, tag=False)
label("PARK", -1750, -1850, 900, 90, G, 130)

# ---------------------------------------------------------------- warehouse
G = "Warehouse"
WX0, WX1 = 300, 3200
WH = 400
block(WX0, WX1, NY0, NY1, -5, F, "MI_WA_Concrete", G, "Floor")
wall("x", WX0, WX1, NY0 + 10, F, WH, "MI_WA_Brick_Red", G)
wall("y", NY0 + 20, NY1, WX0 + 10, F, WH, "MI_WA_Brick_Red", G)
wall("y", NY0 + 20, NY1, WX1 - 10, F, WH, "MI_WA_Brick_Red", G)
WB = NY0 + 20                                           # inner face of the back wall

# stairs up to mezzanine platforms (stairs climb toward -Y)
for x, n, rise, run in ((450, 3, 50, 100), (700, 6, 100, 200), (950, 9, 150, 300)):
    block(x - 100, x + 100, WB, WB + 200, F, F + rise, "MI_WA_Metal_Tread", G, "Platform_%d" % rise)
    place("SM_Stairs_%d" % n, x, WB + 200 + run, F, 0, G)
place("SM_Crate_Wood_50", 950, WB + 100, F + 150, 15, G)      # something on top of the tallest landing

# storage: crates and barrels
place("SM_Crate_Wood_100", 1250, WB + 60, F, 0, G)
place("SM_Crate_Wood_100", 1250, WB + 60, F + 100, 8, G)
place("SM_Crate_Wood_50", 1250, WB + 60, F + 200, -10, G)
place("SM_Crate_Wood_100", 1360, WB + 60, F, 0, G)
place("SM_Crate_Metal_100", 1480, WB + 60, F, 0, G)
place("SM_Crate_Metal_100", 1480, WB + 60, F + 100, 0, G)
place("SM_Crate_Metal_100", 1480, WB + 170, F, 5, G)
place("SM_Crate_Wood_50", 1340, WB + 150, F, 30, G)
for x, y in ((560, -950), (622, -950), (591, -1003), (680, -1010)):
    place("SM_Barrel_Red", x, y, F, random.uniform(0, 360), G)
place("SM_Barrel_Plastic", 800, -960, F, 0, G)
place("SM_Barrel_Plastic", 862, -960, F, 40, G)
place("SM_Barrel_Plastic", 1720, -1000, F, 0, G, pitch=0, roll=90, label="SM_Barrel_Plastic_Fallen")

# pickups bench: health, keys and treasure
BX, BY = 1250, -1000
place("SM_Table_Dining", BX, BY, F, 0, G)
T = F + 75
place("SM_Health_Medkit", BX - 55, BY - 10, T, 10, G)
place("SM_Health_FirstAidPouch", BX - 20, BY + 15, T, 0, G)
place("SM_Health_Potion", BX + 5, BY - 15, T, 0, G)
place("SM_Health_Potion", BX + 18, BY - 2, T, 0, G, label="SM_Health_Potion_2")
place("SM_Key_Skeleton", BX + 35, BY + 20, T + 0.6, 40, G)
place("SM_Key_Card", BX + 50, BY - 15, T + 0.2, -20, G)
place("SM_Key_House", BX + 30, BY - 25, T + 0.3, 75, G)
place("SM_Key_CarFob", BX + 62, BY + 18, T + 1.0, 10, G)
hg, hs, hc = mesh_height("SM_Coin_Gold"), mesh_height("SM_Coin_Silver"), mesh_height("SM_Coin_CasinoChip")
for i in range(7):
    place("SM_Coin_Gold", BX - 68, BY + 25, T + hg * (i + 0.5), random.uniform(0, 360), G, label="Coin_Gold_Stack")
for i in range(5):
    place("SM_Coin_Silver", BX - 60, BY + 32, T + hs * (i + 0.5), random.uniform(0, 360), G, label="Coin_Silver_Stack")
for j, chip in enumerate(["MI_CasinoChip_Red", "MI_CasinoChip_Blue", "MI_CasinoChip_Green", "MI_CasinoChip_Black"]):
    if chip not in MATS:
        continue
    for i in range(4 + 2 * j):
        place("SM_Coin_CasinoChip", BX - 45 + j * 5, BY + 30 - j * 2, T + hc * (i + 0.5), random.uniform(0, 360), G,
              mats={0: chip}, label="Chip_Stack")
for i in range(9):
    place("SM_Coin_Gold", BX - 50 + random.uniform(-25, 25), BY + random.uniform(-5, 30), T + hg * 0.5,
          random.uniform(0, 360), G, label="Coin_Gold_Loose")
label("WAREHOUSE", 1100, WB, F + WH + 60, 90, G)

# ---------------------------------------------------------------- armory and cell
G = "Armory"
AX, AY = 2150, -1000
place("SM_Table_Dining", AX, AY, F, 0, G, label="ArmoryTable")
T = F + 75
place("SM_Weapon_ToyRifle", AX - 25, AY - 25, T + 2.7, 0, G, roll=90)
place("SM_Weapon_ToyShotgun", AX - 20, AY + 2, T + 3.0, 0, G, roll=90)
place("SM_Weapon_ToyPistol", AX - 30, AY + 28, T + 2.6, 15, G, roll=90)
place("SM_Ammo_BoxOpen", AX + 50, AY + 25, T, 0, G)
place("SM_Ammo_BoxOpen", AX + 62, AY + 25, T, 10, G)
place("SM_Ammo_Can", AX + 55, AY - 15, T, 90, G)
place("SM_Ammo_Crate", AX + 150, AY - 10, F, 0, G)
place("SM_Ammo_Crate", AX + 150, AY - 10, F + 40, 6, G)
place("SM_Ammo_Can", AX + 150, AY + 50, F, 20, G)
place("SM_Weapon_ToyPistol", AX + 150, AY - 10, F + 80 + 2.6, -30, G, roll=90, label="SM_Weapon_ToyPistol_2")
# big red buttons: all-in-one and two-part, each on a pedestal
place("SM_Button_Pedestal", 1900, -1450, F, 0, G)
place("SM_Button_BigRed", 1900, -1450, F + 100, 0, G)
place("SM_Button_Pedestal", 2000, -1450, F, 0, G)
place("SM_Button_BigRed_Base", 2000, -1450, F + 100, 0, G)
place("SM_Button_BigRed_Cap", 2000, -1450, F + 107, 0, G, mats={0: "MI_Button_Red_Lit"})
# explosives on a crate
place("SM_Crate_Wood_50", 2250, -1500, F, 0, G)
place("SM_Dynamite_Bundle", 2245, -1505, F + 50, 30, G)
place("SM_Dynamite_Stick", 2268, -1488, F + 50, -20, G)
place("SM_Barrel_Red", 2330, -1520, F, 0, G)
# prison cell in the back-right corner
CX0, CY1 = 2650, -1330
wall("y", WB, CY1, CX0, F, WALL_H, "MI_WA_Concrete", G)
wall("x", CX0 - 10, WX1 - 20, CY1, F, WALL_H, "MI_WA_Concrete", G, gaps=[(2930, 124, 232)])
door("SM_Door_Prison_Frame", "SM_Door_Prison", 2930, CY1, 0, 35, G)
place("SM_Bed_Single", 2780, WB + 101, F, 180, G, mats={2: "MI_Fabric_Grey"}, label="SM_Bed_Single_Cell")
place("SM_Terminal_Kiosk", 2600, -1250, F, 0, G)
place("SM_Sign_Exit", 3180, -1100, F + 262, 90, G)
label("ARMORY & CELL", 2600, WB, F + WH + 60, 90, G)

# ---------------------------------------------------------------- material gallery
# Behind the four rooms; walk in through either alley.
SPHERE = "/Engine/BasicShapes/Sphere"
GY0, GY1 = 1650, 5300
block(-3300, 3300, GY0, GY1, -2, 1, "MI_WA_Concrete", "Gallery", "Gallery_Paving")
for i in range(33):                                       # panel fence round the back of the gallery
    place("SM_Fence_Panel_200", -3300 + i * 200, GY1 + 10, 0, 0, "Gallery", tag=False)
label("MATERIAL GALLERY", 0, GY0 + 40, 330, 0, "Gallery", 120)


def mats_in(*folders):
    out = []
    for f in folders:
        root = MAT_ROOT + "/" + f
        out += sorted(n for n, pth in MATS.items() if pth.rsplit("/", 1)[0] == root)
    return out


def swatch(mname, x, y, folder):
    """A material on a sphere, standing on a dark plinth, with its name above."""
    block(x - 25, x + 25, y - 25, y + 25, 0, 70, "MI_Steel_Painted_Dark", folder, "Plinth")
    act = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, 96), rot())
    act.static_mesh_component.set_static_mesh(load(SPHERE))
    act.set_actor_scale3d(unreal.Vector(0.5, 0.5, 0.5))
    act.static_mesh_component.set_material(0, mat(mname))
    act.set_actor_label("Swatch_" + mname)
    act.set_folder_path(folder)
    NAME_QUEUE.append((act, mname, folder, 6.5))


ROWS = [
    ("SURFACES", mats_in("Surfaces")),
    ("PROPS", mats_in("Props", "Props/Buttons", "Props/Drinks", "Props/Explosives", "Props/Signs",
                      "Props/Terminals", "Props/Toy")),
    ("FOOD, VEHICLES AND BOOKS", mats_in("Props/Food", "Props/Vehicles", "Furniture/Books")),
    ("NATURE, STREET, PROCEDURAL AND MASTER", mats_in("Environment/Nature", "Environment/Street", "Procedural",
                                                       "Master")),
]
swatched = set()
for r, (title, names) in enumerate(ROWS):
    y = 1900 + r * 300
    fold = "Gallery/Swatches/" + title.split(",")[0].split(" ")[0].title()
    x0 = -3000
    for i, n in enumerate(names):
        swatch(n, x0 + i * 108, y, fold)
        swatched.add(n)
    label(title, x0 + (len(names) - 1) * 54, y, 215, 0, fold, 34)
leftover = sorted(n for n in MATS if n not in swatched and not n.startswith("MI_WA_"))
if leftover:
    for i, n in enumerate(leftover):
        swatch(n, -3000 + i * 108, 1900 + len(ROWS) * 300, "Gallery/Swatches/Other")

# world-aligned surfaces on real-size panels, plus stretched-vs-aligned comparisons
G = "Gallery/WorldAligned"
WAY = 3250
label("WORLD-ALIGNED SURFACES", -1200, WAY, 380, 0, G, 50)
for i, n in enumerate(mats_in("WorldAligned")):
    x = -3000 + i * 300
    block(x - 130, x + 130, WAY - 130, WAY + 130, 0, 3, n, G, "Pad_" + n)
    panel = block(x - 130, x + 130, WAY + 130, WAY + 150, 0, 260, n, G, "Panel_" + n)
    NAME_QUEUE.append((panel, n, G, 11))
for j, (uv, wa) in enumerate([("MI_Brick_Red", "MI_WA_Brick_Red"), ("MI_Wood_Floor_Oak", "MI_WA_Wood_Floor_Oak")]):
    x = 1350 + j * 900
    a = block(x - 300, x + 300, WAY - 120, WAY - 20, 0, 100, uv, G, "Stretched_" + uv)
    b = block(x - 300, x + 300, WAY + 40, WAY + 140, 0, 100, wa, G, "Aligned_" + wa)
    NAME_QUEUE.append((a, uv + "  (UVs stretch on a scaled box)", G, 10))
    NAME_QUEUE.append((b, wa + "  (world aligned: no stretch)", G, 10))

# variants: the same mesh with each of its swappable materials
G = "Gallery/Variants"
VY = 3900
label("MATERIAL VARIANTS", 1000, VY - 10, 330, 0, G, 50)
for i, f in enumerate(["MI_Fabric_Grey", "MI_Fabric_Blue", "MI_Fabric_Green", "MI_Fabric_Red", "MI_Fabric_Mustard",
                       "MI_Fabric_White"]):
    place("SM_Sofa_Armchair", -700 + i * 130, VY, 1, 180, G, swap={"MI_Fabric_Grey": f}, tag=f, name_size=7)
for i, c in enumerate(["MI_Steel_Painted_Blue", "MI_Steel_Painted_Red", "MI_Steel_Painted_Grey", "MI_Steel_Painted_Dark",
                       "MI_Steel_Painted_Green", "MI_Steel_Painted_Olive", "MI_Steel_Painted_Yellow"]):
    place("SM_Locker_Single", 150 + i * 58, VY, 1, 180, G, swap={"MI_Steel_Painted_Blue": c}, tag=c, name_size=6)
for i, w in enumerate(["MI_Wood_Oak", "MI_Wood_Pine", "MI_Wood_Walnut"]):
    place("SM_Chair_Wood", 660 + i * 80, VY, 1, 180, G, swap={"MI_Wood_Oak": w}, tag=w, name_size=6)
place("SM_Table_Dining", 1060, VY, 1, 0, G, tag=False)
for i, l in enumerate(["MI_Drink_Can_Label", "MI_Drink_Can_Label_Blue", "MI_Drink_Can_Label_Green",
                       "MI_Drink_Can_Label_Orange"]):
    place("SM_Drink_SodaCan", 1000 + i * 40, VY - 15, 76, 0, G, swap={"MI_Drink_Can_Label": l}, tag=l, name_size=4)
for i, sc in enumerate(["MI_Screen_Terminal", "MI_Screen_Terminal_Amber", "MI_Screen_Terminal_Blue"]):
    place("SM_Terminal_Kiosk", 1340 + i * 95, VY, 1, 180, G, swap={"MI_Screen_Terminal": sc}, tag=sc, name_size=7)
block(1700, 1960, VY + 20, VY + 40, 0, 250, "MI_WA_Plaster_White", G, "SignWall")
for i, sg in enumerate(["MI_Sign_Exit", "MI_Sign_Exit_Red"]):
    place("SM_Sign_Exit", 1770 + i * 120, VY + 20, 200, 180, G, swap={"MI_Sign_Exit": sg}, tag=sg, name_size=6)
for i, b in enumerate(["MI_Button_Red", "MI_Button_Red_Lit", "MI_Button_Green"]):
    place("SM_Button_Pedestal", 2100 + i * 90, VY, 1, 0, G, tag=False)
    place("SM_Button_BigRed", 2100 + i * 90, VY, 101, 0, G, swap={"MI_Button_Red": b}, tag=b, name_size=5)
place("SM_Table_Dining", 2650, VY, 1, 0, G, tag=False)
for i, (body, acc) in enumerate([("MI_Toy_Body", "MI_Toy_Accent"), ("MI_Toy_Body_Green", "MI_Toy_Accent_Lime"),
                                 ("MI_Toy_Body_Purple", "MI_Toy_Accent_Yellow"), ("MI_Toy_Body_White", "MI_Toy_Accent")]):
    place("SM_Weapon_ToyRifle", 2610, VY - 33 + i * 22, 76 + 2.7, 0, G, roll=90,
          swap={"MI_Toy_Body": body, "MI_Toy_Accent": acc}, tag=body + " + " + acc, name_size=4)
# car park: every paint
G = "Gallery/CarPark"
block(-3200, -1050, 3650, 4380, -1, 2, "MI_WA_Asphalt", G, "CarPark")
cars = ["SM_Car_Sedan", "SM_Car_Hatchback", "SM_Car_Van", "SM_Car_Sedan", "SM_Car_Hatchback", "SM_Car_Sedan",
        "SM_Car_Hatchback"]
for i, paint in enumerate(["MI_Car_Paint_Red", "MI_Car_Paint_Blue", "MI_Car_Paint_White", "MI_Car_Paint_Yellow",
                           "MI_Car_Paint_Green", "MI_Car_Paint_Black", "MI_Car_Paint_Silver"]):
    x = -3000 + i * 300
    place(cars[i], x, 4020, 2, 90, G, mats={0: paint}, tag=paint, name_size=12)
    block(x + 140, x + 150, 3700, 4330, 2, 2.6, "MI_Plastic_White", G, "BayLine")
# leaves and rocks
G = "Gallery/Nature"
for i, lv in enumerate(["MI_Leaves_Green", "MI_Leaves_Dark", "MI_Leaves_Light", "MI_Leaves_Autumn"]):
    place("SM_Tree_Oak", -2900 + i * 600, 4930, 0, i * 40, G, swap={"MI_Leaves_Green": lv}, tag=lv, name_size=14)
for i, rk in enumerate(["MI_Rock_Grey", "MI_Rock_Sand", "MI_Rock_Dark"]):
    place("SM_Rock_Medium", -1750 + i * 190 + 1000, 4520, 0, i * 70, G,
          swap={"MI_Rock_Grey": rk, "MI_Rock_Sand": rk, "MI_Rock_Dark": rk}, tag=rk, name_size=8)
# procedural: greybox corner, holograms and pulsing glows
G = "Gallery/Procedural"
label("PROCEDURAL MATERIALS", 1600, 4650, 380, 0, G, 50)
block(600, 2600, 4400, 5100, 0, 3, "MI_Proc_Grid", G, "Greybox_Floor")
block(600, 2600, 5080, 5100, 3, 300, "MI_Proc_Grid_Dark", G, "Greybox_BackWall")
block(2580, 2600, 4400, 5080, 3, 300, "MI_Proc_Grid_Orange", G, "Greybox_SideWall")
holo = place("SM_Car_Sedan", 1300, 4750, 3, 20, G, tag="MI_Proc_Hologram_Blue", name_size=12)
for i in range(len(load(MESH["SM_Car_Sedan"]).static_materials)):
    holo.static_mesh_component.set_material(i, mat("MI_Proc_Hologram_Blue"))
for k, (mesh, hm, x, y) in enumerate([("SM_Crate_Metal_100", "MI_Proc_Hologram_Green", 2000, 4650),
                                      ("SM_Crate_Wood_100", "MI_Proc_Hologram_Red", 2200, 4900)]):
    a = place(mesh, x, y, 3, 15, G, tag=hm, name_size=8)
    for i in range(len(load(MESH[mesh]).static_materials)):
        a.static_mesh_component.set_material(i, mat(hm))
for i, pg in enumerate(["MI_Proc_Pulse_Gold", "MI_Proc_Pulse_Green", "MI_Proc_Pulse_Red"]):
    place("SM_Barrel_Red", 800 + i * 90, 4550, 3, 0, G, swap={"MI_Steel_Painted_Red": pg}, tag=pg, name_size=6)

# ---------------------------------------------------------------- cameras
camera("CAM_Overview_South", (0, -2600, 1600), (0, 900, 0))
camera("CAM_Overview_North", (300, 2600, 1600), (0, -1200, 0))
camera("CAM_Bedroom", (-2800, 250, 420), (-2800, 1250, 40))
camera("CAM_LivingRoom", (-1925, 250, 400), (-1925, 1250, 40))
camera("CAM_Diner", (-300, 250, 420), (-300, 1200, 50))
camera("CAM_Office", (1700, 150, 460), (1700, 1200, 40))
camera("CAM_Park", (-1750, 100, 520), (-1750, -1450, 200))
camera("CAM_Warehouse", (1000, 0, 520), (1000, -1500, 60))
camera("CAM_Armory", (2400, -150, 450), (2400, -1300, 60))
camera("CAM_PickupsBench", (BX + 10, BY + 95, F + 160), (BX - 5, BY, F + 75))
camera("CAM_ArmoryTable", (AX + 20, AY + 110, F + 170), (AX + 20, AY, F + 75))
camera("CAM_Street", (-3260, 300, 280), (0, -80, 80))
camera("CAM_Gallery_Overview", (0, 900, 1700), (0, 3600, 0))
camera("CAM_Gallery_Swatches", (-2400, 1550, 330), (-1900, 2300, 90))
camera("CAM_Gallery_WorldAligned", (-1600, 2700, 420), (-1600, 3350, 100))
camera("CAM_Gallery_Variants", (900, 3350, 330), (900, 3920, 90))
camera("CAM_Gallery_CarPark", (-2100, 3200, 600), (-2100, 4100, 50))
camera("CAM_Gallery_Procedural", (1600, 3900, 520), (1600, 4800, 60))
camera("CAM_Names_Diner", (-300, 940, 190), (-300, 1250, 85))
camera("CAM_Names_Park", (-1900, -700, 260), (-1900, -1200, 120))

# ---------------------------------------------------------------- floating names, player
make_floating_names()
gm = unreal.EditorAssetLibrary.load_blueprint_class("/Game/FirstPerson/Blueprints/BP_FirstPersonGameMode")
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
world.get_world_settings().set_editor_property("default_game_mode", gm)

# ---------------------------------------------------------------- report and save
missing = sorted(set(MESH) - used)
unreal.log("CONTEXT_SHOWCASE placed %d/%d meshes; missing: %s" % (len(used & set(MESH)), len(MESH), missing))
les.save_current_level()
unreal.log("CONTEXT_SHOWCASE saved " + LEVEL)
if QUIT_WHEN_DONE:
    unreal.SystemLibrary.quit_editor()
