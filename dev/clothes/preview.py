import bpy, math
def shoot(meshes, path, extra=None, cam=((0.85, -1.6, -0.25), (0, 0, -0.55)), res=(620, 760), lens=50):
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        if o != extra: bpy.data.objects.remove(o)
    mat = bpy.data.materials.new("m"); mat.use_nodes = True; mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.5, .5, .52, 1); mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .9
    for m in meshes:
        m.shade_smooth(); m.materials.append(mat); o = bpy.data.objects.new("o", m); sc.collection.objects.link(o)
    from mathutils import Vector
    c = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(c); c.location = cam[0]; c.data.lens = lens
    c.rotation_euler = (Vector(cam[1]) - Vector(cam[0])).to_track_quat("-Z", "Y").to_euler(); sc.camera = c
    l = bpy.data.lights.new("s", "SUN"); l.energy = 3; l.angle = .15; lo = bpy.data.objects.new("s", l); lo.rotation_euler = (math.radians(50), 0, math.radians(-50)); sc.collection.objects.link(lo)
    w = bpy.data.worlds.new("w"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.35, .4, .45, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .6; sc.world = w
    sc.render.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.device = "CPU"; sc.cycles.use_denoising = False
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = path; bpy.ops.render.render(write_still=True)
