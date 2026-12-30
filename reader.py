"""The visible mesh objects of the scene as parts, measured after their modifiers."""
import bpy

from .parts import analyse

NO_MATERIAL = "No material"


def material_of(obj, mesh):
    for slot in obj.material_slots:
        if slot.material:
            return slot.material.name
    return next((m.name for m in mesh.materials if m), None)


def read(context, selected_only=False):
    """Returns (parts, notes). All lengths in mm."""
    scale = context.scene.unit_settings.scale_length * 1000.0
    depsgraph = context.evaluated_depsgraph_get()
    chosen = {o.name for o in context.selected_objects} if selected_only else None
    parts, notes, names = [], [], set()
    for inst in depsgraph.object_instances:
        obj = inst.object
        original = obj.original
        if obj.type != "MESH" or original.display_type in ("WIRE", "BOUNDS") or getattr(original, "cutlist_skip", False):
            continue
        owner = inst.parent.original if inst.is_instance and inst.parent else original
        if chosen is not None and owner.name not in chosen:
            continue
        linked = original.library or (original.data and original.data.library)
        name = base = original.name
        n = 1
        while name in names:
            n += 1
            name = f"{base} ({n})"
        names.add(name)
        matrix = inst.matrix_world.copy()
        mesh = obj.to_mesh()
        try:
            mesh.calc_loop_triangles()
            verts = [tuple(c * scale for c in matrix @ v.co) for v in mesh.vertices]
            flipped = matrix.determinant() < 0
            faces = [list(p.vertices)[::-1 if flipped else 1] for p in mesh.polygons]
            tris = [list(t.vertices)[::-1 if flipped else 1] for t in mesh.loop_triangles]
            material = material_of(obj, mesh)
        finally:
            obj.to_mesh_clear()
        own = []
        for i in range(3):
            column = matrix.col[i].to_3d()
            if column.length > 1e-9:
                own.append(tuple(column.normalized()))
        found, said = analyse(name, material or NO_MATERIAL, verts, faces, tris, own, getattr(original, "cutlist_grain", "LENGTH"))
        notes += said
        if linked:
            where = bpy.path.basename((original.library or original.data.library).filepath)
            notes.append(f"{name}: comes from the linked file {where} (instance {owner.name}). It is counted here; change its size in that file.")
        if found and not material:
            notes.append(f"{name}: has no material, so it is listed under '{NO_MATERIAL}'. Give it a material to set its board size and price.")
        parts += found
    return parts, notes
