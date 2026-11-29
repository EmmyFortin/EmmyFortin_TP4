from maya import cmds

def get_existing_materials():
    """Fonction qui récupère les matériaux déjà existant dans le fichier Maya."""

    # Récupère les materials
    materials = cmds.ls(materials=True)
    compatible_materials = []

    for material in materials:
        if get_material_type(material) in material_types.values():
            compatible_materials.append(material)

    # Vérifie le type de matériaux et s'il est compatible
    return compatible_materials


def get_material_type(material_name):
    """Récupère le type d'un material existant dans Maya."""
    return cmds.nodeType(material_name)


def existing_material_name(material_name):
    """Vérifie si le nom du material existe déjà."""
    return cmds.objExists(material_name)


def create_material(material_name, material_type, create_new_material):
    """Crée un nouveau matériau ou utilise un material déjà existant dans Maya."""

    # CREATE NEW MATERIAL
    if create_new_material:
        # Récupère le type du material (future node de material type) via le dictionnaire material_types
        node_type = material_types[material_type]

        # Création du matériau 
        material = cmds.shadingNode(
            node_type,
            asShader=True,
            name=material_name
        )

    else: 
        # Utilise le material existant
        material = material_name
        
    return material



# Dict des types de matériaux qu'on peut créer
material_types = {
    "Arnold Standard Surface" : "aiStandardSurface",
    "Standard Surface" : "standardSurface",
    "Lambert" : "lambert",
    "Blinn" : "blinn",
    "Phong" : "phong"

}