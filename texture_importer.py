import os
import re
from maya import cmds

def detect_texture_type(file_name):
    """Détecte le type de texture à partir du nom du fichier."""

    # Récupère le file_name, retire les espaces sup, l'extension et met tout en minuscule
    file_name = os.path.splitext(file_name)[0].strip().lower()

    # Sépare différentes partie du nom pour avoir une détection plus fiable (utilisation de re )
    # on enleve les caractère spéciaux pour garder uniquement les parties du nom
    name_parts = re.split(r"[_\-\s]+", file_name)

    # Détecte le type de texture map selon le nom et le dict
    for texture_type, keynames in texture_types.items():
        # vérifie dans tout les keynames du dict car un type a plusieurs keyname
        for keyname in keynames:
            if keyname in name_parts:
                return texture_type
            
    # Si aucun keyname correspond au nom du fichier on retourne unknown
    return "Unknown"

def create_file_nodes(texture_infos):
    """Crée un File node pour chaque texture sélectionée."""

    # Liste des nodes textures file ajouté
    file_nodes = []
    # Parcourt chaque chemin des textures selectionnées
    for file_path, texture_type in texture_infos:

        # On récupère le no du fichier texture
        file_name = os.path.splitext(os.path.basename(file_path))[0]

        # Création du node file et on lui donne le nom du fichier de texture
        file_node = cmds.shadingNode(
            "file",
            asTexture=True,
            name=file_name
        )

        # Création du Place2DTexture le truc qui se met qunad on importe une texture manuellement dans Maya
        place2d_node = cmds.shadingNode(
            "place2dTexture",
            asUtility=True,
            name=f"{file_node}_Position"
        )

        # On donne le path de la texture
        cmds.setAttr(
            f"{file_node}.fileTextureName",
            file_path,
            type="string"
        )

        # GESTION COLOR SPACE
        # BaseColor = srgb le reste = raw

        if texture_type == "Base Color":
            color_space = "sRGB"

        else:
            color_space = "Raw"

        # On désactive l'option que tout les files importer sont mise auto en sRGB
        cmds.setAttr(f"{file_node}.ignoreColorSpaceFileRules", True)

        # Attribution du Color Space
        cmds.setAttr(
            f"{file_node}.colorSpace",
            color_space,
            type="string"
        )

        # Ajoute les file nodes crées dans la liste
        file_nodes.append((file_node, texture_type))

    return file_nodes




# Dictionnaire des types de textures possibles
# doit rajouter les préfixes pour convention UE
texture_types = {
    "Base Color" : [
        "basecolor", "base_color", "albedo", "diffuse",
        "color", "diff", "dif", "col"
    ],

    "Normal" : [
        "normal", "nrm", "normalgl",
        "normaldx","nor"
    ],

    "Roughness" : [
        "roughness", "rough", "rgh"
    ],

    "Metallic" : [
        "metallic", "metalness", "metal", "mtl"
    ],

    "Ambient Occlusion" : [
        "ao","ambient", "occlusion",
        "ambientocclusion", "ambient_occlusion"
    ],

    "Height" : [
        "height", "displacement", "disp", "heightmap"
    ],

    "Opacity" : [
        "opacity", "alpha", "transparency", "mask"

    ],

    "Emissive" : [
        "emissive", "emission", "emit"
    ],

    "Specular" : [
        "specular", "spec"
    ],

    "Glossiness" : [
        "glossiness", "gloss", "glossmap", 
        "gloss_map", "glossy"
    ],

    "ARM" : [
        "arm"
    ],

    "ORM" : [
        "orm"
    ]
}

