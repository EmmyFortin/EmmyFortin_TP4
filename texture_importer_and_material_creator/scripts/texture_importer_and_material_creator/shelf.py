from maya import cmds
from maya import mel


def create_shelf():
    """Création du shelf où se trouvera l'outil."""

    shelf_name = "TextureImporterAndMaterialCreator"
    top_shelf = mel.eval("$tmp = $gShelfTopLevel")

    if cmds.shelfLayout(shelf_name, exists=True):
        buttons = cmds.shelfLayout(
            shelf_name,
            query=True,
            childArray=True
        ) or []
        for button in buttons:
            cmds.deleteUI(button)

    else:
        cmds.shelfLayout(shelf_name, parent=top_shelf)

    cmds.shelfButton(
        parent=shelf_name,
        label="Texture Importer & Material Creator",
        annotation="Ouvrir Texture Importer & Material Creator",
        image1="timc.png",
        imageOverlayLabel="TIMC",
        command=(
            "import texture_importer_and_material_creator.main;"
            "texture_importer_and_material_creator.main.show()"
        ),
        sourceType="python",
    )
    