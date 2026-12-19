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
    combined_name_parts = f"_{'_'.join(name_parts)}_"

    # Pour éviter les erreur avec les nommenclatures qui ont des _ 
    # et qui peuvent contenir des noms utilisé par d'autre texture
    # On fait une détection en premier juste pour eux
    for texture_type, keynames in TEXTURE_TYPES.items():
        for keyname in keynames:
            # Pour les nommenclature avec un _
            if "_" in keyname:
                if f"_{keyname}_" in combined_name_parts:
                    return texture_type

    # Détecte le type de texture map selon le nom et le dict
    for texture_type, keynames in TEXTURE_TYPES.items():
        for keyname in keynames:

            # Pour UE
            if len(keyname) == 1:
                # On vérifie si le keyname est à la fin
                if keyname == name_parts[-1]:
                    return texture_type

            elif keyname in name_parts:
                return texture_type
            
    # Si aucun keyname correspond au nom du fichier on retourne unknown
    return "Unknown"

def configure_file_node(file_node, texture_type):
    """Configure les paramètres du file node selon le type de la texture."""

    # GESTION COLOR SPACE
    # BaseColor et emissive = srgb le reste = raw
    file_path = cmds.getAttr(f"{file_node}.fileTextureName")

    if texture_type in ["Base Color", "Emissive", "Specular"]:
        if file_path.lower().endswith(".exr"):
            color_space = "scene-linear Rec.709-sRGB"
        else:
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

    # Détermine si la texture est en alpha Luminance (ON)
    cmds.setAttr(
        f"{file_node}.alphaIsLuminance",
        texture_type in [
            "Roughness", "Metallic", "Glossiness", 
            "Height", "Opacity", "Specular Level"
        ]
    )

def create_file_nodes(texture_infos):
    """Crée un File node pour chaque texture sélectionée."""

    # Liste des nodes textures file ajouté
    file_nodes = []
    # Parcourt chaque chemin des textures selectionnées
    for file_path, texture_type in texture_infos:

        # Ignore les textures sans type connu
        if texture_type == "Unknown":
            continue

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

        # Configure les paramètres du file node
        configure_file_node(file_node, texture_type)

        # Ajoute les file nodes crées dans la liste
        file_nodes.append((file_node, texture_type))

        # Connexion du node Place2DTexture au File Node
        connect_place2d_texture_node(place2d_node, file_node)

    return file_nodes

def connect_place2d_texture_node(place2d_node, file_node):
    """Connecte le node Place2DTexture au file node."""

    # Liste des nombreux attributs du Place2DTexture node
    attributes = [
    "coverage",
    "mirrorU",
    "mirrorV",
    "noiseUV",
    "offset",
    "repeatUV",
    "rotateFrame",
    "rotateUV",
    "stagger",
    "translateFrame",
    "wrapU",
    "wrapV",
    "vertexCameraOne",
    "vertexUvOne",
    "vertexUvTwo",
    "vertexUvThree"
    ]

    # Connexions des attributs du Place2DTexture node au attributs du File_Node ayant le meme nom
    # Connexion des attributs ayant le même nom
    for attribute in attributes:
        cmds.connectAttr(
            f"{place2d_node}.{attribute}",
            f"{file_node}.{attribute}"
        )

    # Connexion des attributs qui vont ensemble mais qui ne portent pas le même nom

    # Connecte les UV
    cmds.connectAttr(
        f"{place2d_node}.outUV",
        f"{file_node}.uvCoord"
    )

    # Connecte le filtrage UV
    cmds.connectAttr(
        f"{place2d_node}.outUvFilterSize",
        f"{file_node}.uvFilterSize"
    )


# CONSTANTE DICTIONNAIRE des types de textures possibles et convention unreal
TEXTURE_TYPES = {
    "Base Color" : [
        "basecolor", "base_color", "albedo", "diffuse",
        "color", "diff", "dif", "col", "d"
    ],

    "Normal" : [
        "normal", "nrm", "normalgl",
        "normaldx","nor", "normgl", 
        "normdx", "normaldirectx", 
        "normalopengl", "nordx", "norgl",
        "nrmdx", "nrmgl", "n"
    ],

    "Roughness" : [
        "roughness", "rough", "rgh", "r"
    ],

    "Metallic" : [
        "metallic", "metalness", "metal", 
        "mtl", "m"
    ],

    "Ambient Occlusion" : [
        "ao","ambient", "occlusion",
        "ambientocclusion", "ambient_occlusion"
    ],

    "Height" : [
        "height", "displacement", "disp", 
        "heightmap", "dp", "h"
    ],

    "Opacity" : [
        "opacity", "alpha", "mask", "o"
    ],

    "Transparency" : [
        "transparency"
    ],

    "Emissive" : [
        "emissive", "emission", "emit", "e"
    ],

    "Specular Level" : [
        "specularlevel", "spec_level", "speclevel",
        "specular_level"
    ],

    "Specular" : [
        "specular", "spec", "speccolor",
        "specular_color", "specularcolor", "s"
    ],

    "Glossiness" : [
        "glossiness", "gloss", "glossmap", 
        "gloss_map", "glossy"
    ],

    "ARM / ORM" : [
        "arm", "orm"
    ],

    "ORD" : [
        "ord"
    ]
}

