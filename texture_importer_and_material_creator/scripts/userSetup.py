from maya import cmds

def _init_texture_importer_and_material_creator():
    from texture_importer_and_material_creator import shelf
    shelf.create_shelf()

if not cmds.about(batch=True):
    cmds.evalDeferred(_init_texture_importer_and_material_creator)