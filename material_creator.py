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


def connect_textures(material, file_nodes):
    """Connecte les textures au matériau selon leur type."""

    print("Material : ", material)
    print("File Nodes : ", file_nodes)

    # Récupère le type du mat dans Maya
    node_type = cmds.nodeType(material)

    # Récupère les attributs compatibles avec le matériau
    attributes = material_attributes.get(node_type, {})

    print("Node Type : ", node_type)
    print("Attributes : ", attributes)


    # Parcourt les files nodes et leurs type de texture
    for file_node, texture_type in file_nodes:

        # Récupère l'attribut qui correspond au type de textures (basecolor, metalic etc)
        attribute = attributes.get(texture_type)

        # Connecte la texture au material si un attribut est compatible
        # pour pas écraser une connexion existante j'ai pas mis force true. Je vais l'ajouter éventuellement 
        if attribute:

            # Détermine le canal de sortie de la texture OutColor ou OutAlpha
            # (ORM ARM ORD à faire éventuellement)
            # AO peut aussi parfois être en outColor donc sRGB on doit gérer sa éventuellement
            if texture_type in ["Base Color", "Emissive"]:
                output = "outColor"

            else:
                output = "outAlpha"

            # Connect la texture au material
            cmds.connectAttr(
                f"{file_node}.{output}",
                f"{material}.{attribute}"
            )

            # Active l'émission pour les standard surface
            if texture_type == "Emissive":
                if node_type in ["aiStandardSurface", "standardSurface"]:
                    cmds.setAttr(f"{material}.emission", 1)


# Dict des types de matériaux qu'on peut créer
material_types = {
    "Arnold Standard Surface" : "aiStandardSurface",
    "Standard Surface" : "standardSurface",
    "Lambert" : "lambert",
    "Blinn" : "blinn",
    "Phong" : "phong"

}

# Dict des attributs des différents types de materials
# va falloir ajouter aussi les autres maps
material_attributes = {
    "aiStandardSurface": {
        "Base Color" : "baseColor",
        "Roughness": "specularRoughness",
        "Metallic" : "metalness",
        "Emissive": "emissionColor"
    },
    "StandardSurface": {
        "Base Color" : "baseColor",
        "Roughness": "specularRoughness",
        "Metallic" : "metalness",
        "Emissive": "emissionColor"
    },
    "lambert":{
        "Base Color" : "color",
        "Emissive": "incandescence"
    },
    "blinn":{
        "Base Color" : "color",
        "Emissive": "incandescence"
    },
    "phong":{
        "Base Color" : "color",
        "Emissive": "incandescence"
    },
}