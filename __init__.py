"""Cut List Table: every part with its size and quantity, on screen and as CSV."""
import os


def register():
    import bpy
    from bpy.props import CollectionProperty, EnumProperty, PointerProperty, StringProperty

    from . import reader, table, units

    class Row(bpy.types.PropertyGroup):
        text: StringProperty()

    class Settings(bpy.types.PropertyGroup):
        units: EnumProperty(name="Units", items=(("MM", "Millimetres", ""), ("CM", "Centimetres", ""), ("IN", "Inches", "")))
        out_dir: StringProperty(name="Folder", default="//cut-list", subtype="DIR_PATH", options={"PATH_SUPPORTS_BLEND_RELATIVE"})
        rows: CollectionProperty(type=Row)

    class CUTLISTFREE_OT_make(bpy.types.Operator):
        bl_idname = "cutlist_free.make_table"
        bl_label = "Make cut list"

        def execute(self, context):
            s = context.scene.cutlist_free
            parts, notes = reader.read(context)
            out = s.out_dir or "//cut-list"
            out = os.path.join(os.path.expanduser("~"), "cut-list") if out.startswith("//") and not bpy.data.filepath else bpy.path.abspath(out)
            if not parts:
                self.report({"ERROR"}, "No part was found: the cut list needs mesh objects with a thickness.")
                return {"CANCELLED"}
            rows = table.write_table(out, parts, notes, {"units": s.units})
            s.rows.clear()
            for n, names, qty, length, width, thick, material, _ in rows:
                s.rows.add().text = f"{n}.  {qty} ×  {length} × {width} × {thick}  {material}  ({names.split('; ')[0]})"
            self.report({"INFO"}, f"{len(parts)} parts. parts.csv is in {out}")
            return {"FINISHED"}

    class CUTLISTFREE_PT_main(bpy.types.Panel):
        bl_label = "Cut List Table"
        bl_space_type = "VIEW_3D"
        bl_region_type = "UI"
        bl_category = "Cut List"

        def draw(self, context):
            s = context.scene.cutlist_free
            col = self.layout.column()
            col.prop(s, "units")
            col.prop(s, "out_dir")
            col.operator("cutlist_free.make_table", icon="SPREADSHEET")
            for row in s.rows:
                col.label(text=row.text)

    global _classes
    _classes = (Row, Settings, CUTLISTFREE_OT_make, CUTLISTFREE_PT_main)
    for c in _classes:
        bpy.utils.register_class(c)
    bpy.types.Scene.cutlist_free = PointerProperty(type=Settings)


def unregister():
    import bpy
    del bpy.types.Scene.cutlist_free
    for c in reversed(_classes):
        bpy.utils.unregister_class(c)
