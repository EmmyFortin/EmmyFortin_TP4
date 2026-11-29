from maya import cmds
import re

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

def is_valid_material_name(material_name):
    """Vérifie que le nom du material est valide et ne continent pas d'accents ou autres charactères interdit."""

# Dict des types de matériaux qu'on peut créer
material_types = {
    "Arnold Standard Surface" : "aiStandardSurface",
    "Standard Surface" : "standardSurface",
    "Lambert" : "lambert",
    "Blinn" : "blinn",
    "Phong" : "phong"

}