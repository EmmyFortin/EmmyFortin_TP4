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

def has_existing_connection(material, texture_infos):
    """Vérifie si les textures sélectionnées remplaceraient des connexions existantes."""

    # Récupèration du type du mat
    node_type = cmds.nodeType(material)

    # Récupère les attributs compatible avec le mat
    attributes = material_attributes.get(node_type, {})

    # Liste des types de textures à vérifier
    texture_types = []

    # Parcourt les textures sélectionnées
    for texture in texture_infos:
        texture_type = texture[1]

        # Si c'est une packed map, on récupère les types de texture
        if texture_type in packed_map_channels:
            texture_types.extend(packed_map_channels[texture_type].keys())

        else: 
            texture_types.append(texture_type)

    # Parcourt les types de texture à vérifier
    for texture_type in texture_types:
        # Vérification du AO
        if texture_type == "Ambient Occlusion":

            attribute = attributes.get("Base Color")

            # Récupère le node connecté a base color
            connections = cmds.listConnections(
                f"{material}.{attribute}",
                source=True,
                destination=False
            )

            if connections:
                connected_node = connections[0]

                # Vérifie si c'est un multiply divide créer par l'outil
                if cmds.nodeType(connected_node) == "multiplyDivide":

                    if cmds.attributeQuery(
                        "is_ao_node",
                        node=connected_node,
                        exists=True
                    ):
                        return True
            continue

        # Vérification pour le height
        if texture_type == "Height":
            shading_groups = cmds.listConnections(
                material,
                type="shadingEngine"
            )

            if shading_groups:
                connections = cmds.listConnections(
                    f"{shading_groups[0]}.displacementShader",
                    source=True,
                    destination=False
                )

                if connections:
                    return True
            continue
            
        # Récupère l'attribut correspondant
        attribute = attributes.get(texture_type)

        # Vérifie si l'attribut est déjà connecté
        if attribute:

            connections = cmds.listConnections(
                f"{material}.{attribute}",
                source=True,
                destination=False
            )

            if connections:
                return True

    return False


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


def get_shading_group(material):
    """Récupère ou créer le Shading Group du material."""

    # Retourne la liste de tout les attributs/ objets du type spécifié qui sont connecté à l'objet visé (material)
    shading_groups = cmds.listConnections(
        material,
        type="shadingEngine"
    )

    # Si un shading group existe déjà
    if shading_groups:
        return shading_groups[0]

    # Création d'un shading group
    shading_group = cmds.sets(
        renderable=True,
        noSurfaceShader=True,
        empty=True,
        name=f"SG_{material}"
    )

    # Connexion du material au Shading Group
    cmds.connectAttr(
        f"{material}.outColor",
        f"{shading_group}.surfaceShader"
    )

    return shading_group

def connect_normal_map(material, file_node, node_type):
    """Crée et connecte la normal map au material."""

    # Récupère le type de node intermédiaire 
    normal_node_type = normal_map_nodes.get(node_type)

    # Vérifie si le mat est compatible avec le node type 
    if not normal_node_type:
        return

    # Création du node intermédiaire
    normal_node = cmds.shadingNode(
        normal_node_type,
        asUtility=True,
        name=f"{file_node}_NormalMap"
    )

    # ARNOLD NORMAL MAP
    if normal_node_type == "aiNormalMap":

        # Connecte la texture au node aiNormalMap
        cmds.connectAttr(
            f"{file_node}.outColor",
            f"{normal_node}.input"
        )
        output = "outValue"

    # MAYA BUMP 2D
    elif normal_node_type == "bump2d":

        # Configure le node en tangent space normals
        cmds.setAttr(f"{normal_node}.bumpInterp", 1)

        cmds.connectAttr(
            f"{file_node}.outAlpha",
            f"{normal_node}.bumpValue"
        )

        output = "outNormal"

    # Connecte le node intermédiaire au mat
    cmds.connectAttr(
        f"{normal_node}.{output}",
        f"{material}.normalCamera",
        force=True
    )


def connect_opacity_map(material, file_node, attribute):
    """Fonction qui permet de connecter les maps d'Opacité / Transparency, en l'inversant avec un node intermédiaire."""

    # Création du node pour inverser l'opacité
    reverse_node = cmds.shadingNode(
        "reverse",
        asUtility=True,
        name=f"{file_node}_Reverse"
    )

    # Connecter la texture au reverse node
    cmds.connectAttr(
        f"{file_node}.outColor",
        f"{reverse_node}.input"
    )

    # Connecter le reverse node au mat
    cmds.connectAttr(
        f"{reverse_node}.output",
        f"{material}.{attribute}",
        force=True
    )

def connect_displacement_map(material, file_node, output="outAlpha"):
    """Connecte la Height Map au Shading Group."""

    # Récupère ou crée le shading group
    shading_group = get_shading_group(material)

    # Création du node displacement shader 
    displacement_node = cmds.shadingNode(
        "displacementShader",
        asShader=True,
        name=f"{file_node}_Displacement"
    )

    # Connection de la texture au displacement shader node
    cmds.connectAttr(
        f"{file_node}.{output}",
        f"{displacement_node}.displacement"
    )

    # Connection du displacement shader au shading group
    cmds.connectAttr(
        f"{displacement_node}.displacement",
        f"{shading_group}.displacementShader",
        force=True
    )

def connect_glossiness_map(material, file_node, attribute):
    """Inverse la Glossiness Map pour l'avoir en Roughness."""

    # Création du node pour inverser la Glossiness
    reverse_node = cmds.shadingNode(
        "reverse",
        asUtility=True,
        name=f"{file_node}_Reverse"
    )

    # Connecter la texture au reverse node
    cmds.connectAttr(
        f"{file_node}.outAlpha",
        f"{reverse_node}.inputX"
    )

    # Connecter le reverse node au mat
    cmds.connectAttr(
        f"{reverse_node}.outputX",
        f"{material}.{attribute}",
        force=True
    )

def connect_phong_roughness_glossiness_map(material, file_node, texture_type, output="outAlpha"):
    """Convertit la Glossiness Map pour un Phong."""

    # Création du node remap value pour convertir
    remap_node = cmds.shadingNode(
        "remapValue",
        asUtility=True,
        name=f"{file_node}_Remap"
    )

    # On doit configurer les valeurs des outputs selon le texture type (glossiness ou roughness)
    # Valeur à tester
    if texture_type == "Glossiness":
        cmds.setAttr(f"{remap_node}.outputMin", 2)
        cmds.setAttr(f"{remap_node}.outputMax", 100)

    else:
        cmds.setAttr(f"{remap_node}.outputMin", 100)
        cmds.setAttr(f"{remap_node}.outputMax", 2)

    # Connecter la texture au remap value node
    cmds.connectAttr(
        f"{file_node}.{output}",
        f"{remap_node}.inputValue"
    )

    # Connecter la texture au remap value node
    cmds.connectAttr(
        f"{remap_node}.outValue",
        f"{material}.cosinePower",
        force=True
    )

def connect_packed_map(material, file_node, texture_type, node_type):
    """Connection des maps packées selon leur différents channel."""

    # Récupère les channels des maps packed
    channels = packed_map_channels[texture_type]

    # Récupère les attributs du mat
    attributes = material_attributes.get(node_type, {})

    # Parcourt les types de textures et leurs channels
    for channel_texture_type, output in channels.items():

        # Ambient Occlusion
        if channel_texture_type == "Ambient Occlusion":
            connect_ambient_occlusion_map(
                material, file_node, node_type, output
            )
            continue

        # Height / Displacement 
        if channel_texture_type == "Height":
            connect_displacement_map(material, file_node, output)
            continue

        # Roughness pour Phong
        if channel_texture_type == "Roughness" and node_type == "phong":
            connect_phong_roughness_glossiness_map(
                material, file_node, channel_texture_type, output
            )
            continue

        # Connexions directes
        # Récupère l'attribut qui correspond au type de textures (basecolor, metallic, roughness etc)
        attribute = attributes.get(channel_texture_type)

        # Connecter la texture au material
        if attribute:
            cmds.connectAttr(
                f"{file_node}.{output}",
                f"{material}.{attribute}",
                force=True
            )

def connect_ambient_occlusion_map(material, file_node, node_type, output="outColor"):
    """Combine l'Ambient Occlusion avec la Base Color via un node intermédaire multiplyDivide."""

    # Récupère l'attribut de Base Color du mat
    attribute = material_attributes[node_type]["Base Color"]

    # Récupère la connexion actuelle de la base color
    base_color_connection = cmds.listConnections(
        f"{material}.{attribute}",
        source=True,
        destination=False,
        plugs=True
    )

    # Vérifie si un node Ambient Occlusion existe déjà 
    existing_multiply_node = None

    if base_color_connection:
        # Récupère le nom du node connecté à la base color
        connected_node = base_color_connection[0].split(".")[0]

        # Vérifie si c'est un multiply divide créer par l'outil
        if cmds.nodeType(connected_node) == "multiplyDivide":

            if cmds.attributeQuery(
                "is_ao_node",
                node=connected_node,
                exists=True
            ):
                existing_multiply_node = connected_node

    # On utilise le multiply node existant
    if existing_multiply_node:
        multiply_node = existing_multiply_node

        # Puisque l'AO utilise un attribut composé de input2 et les packed maps utilisent 3 sous attr
        # on doit déconnecter les anciennes connexion et reconnecter
        for input_attribute in ["input2","input2X","input2Y","input2Z"]:
            destination = f"{multiply_node}.{input_attribute}"

            # Récupère la connexion existante
            source = cmds.connectionInfo(
                destination,
                sourceFromDestination=True
            )

            # Déconnecter les connexions directes
            if source and cmds.connectionInfo(
                destination,
                isExactDestination=True
            ):
                cmds.disconnectAttr(source, destination)

    else:
        # Création du multiplyDivde node
        multiply_node = cmds.shadingNode(
            "multiplyDivide",
            asUtility=True,
            name=f"{file_node}_Multiply"
        )

        # Identifie le node comme un node Ambient Occlusion créé par l'outil pour pas mélangé avec les autres multiply dans maya
        cmds.addAttr(
            multiply_node,
            longName="is_ao_node",
            attributeType="bool",
            defaultValue=True
        )

        # Configurer l'opération en multiply (pour être sur car peut être changer en power et divide)
        cmds.setAttr(f"{multiply_node}.operation", 1)
    
        # Vérifie si une texture est déjà connectée au base color
        if base_color_connection:
            # on doit déconnecter :(
            cmds.disconnectAttr(
                base_color_connection[0],
                f"{material}.{attribute}"
            )
    
            # on la connecte au premier input du multiply node
            cmds.connectAttr(
                base_color_connection[0],
                f"{multiply_node}.input1"
            )

        # Si ya pas rien de connecter dans le base color on récupère la couleur actuelle du mat
        else:
            color = cmds.getAttr(f"{material}.{attribute}")[0]

            cmds.setAttr(
                f"{multiply_node}.input1",
                *color,
                type="float3"
            )

    if output == "outColor":
        # On connecte l'ambient occlusion au multiply node
        cmds.connectAttr(
            f"{file_node}.{output}",
            f"{multiply_node}.input2"
        )

    else:
        # Pour ARM/ORM et ORD
        for axis in ["X", "Y", "Z"]:
            cmds.connectAttr(
                f"{file_node}.{output}",
                f"{multiply_node}.input2{axis}"
        )
    # Enfin on connecte l'ambient occlusion au mat
    if not existing_multiply_node:
        cmds.connectAttr(
            f"{multiply_node}.output",
            f"{material}.{attribute}"
        )


def connect_textures(material, file_nodes):
    """Connecte les textures au matériau selon leur type."""

    # Récupère le type du mat dans Maya
    node_type = cmds.nodeType(material)

    # Récupère les attributs compatibles avec le matériau
    attributes = material_attributes.get(node_type, {})

    # Fait en sorte que l'ambient occlusion et les maps packed soient en dernière place dans la liste 
    # car elles doivent être traitées en dernier pour pas faire de conflit avec la base color
    file_nodes = sorted(
        file_nodes, 
        key=lambda texture: texture[1] in ["Ambient Occlusion", "ARM", "ORM", "ORD"]
    )

    # Parcourt les files nodes et leurs type de texture
    for file_node, texture_type in file_nodes:

        # Gestion des normals maps
        if texture_type == "Normal":
            connect_normal_map(material, file_node, node_type)
            continue

        # Gestion des opacity maps
        # Opacity vers Transparency (Lambert, Blinn et Phong)
        if texture_type == "Opacity" and node_type in ["lambert", "blinn", "phong"]:
            connect_opacity_map(material, file_node, "transparency")
            continue
        
        # Transparency vers Opacity (Arnold Standard Surface et Standard Surface)
        if texture_type == "Transparency" and node_type in ["aiStandardSurface", "standardSurface"]:
            connect_opacity_map(material, file_node, "opacity")
            continue

        # Gestion des height maps
        if texture_type == "Height":
            connect_displacement_map(material, file_node)
            continue

        # Gestion de la glossiness
        if texture_type == "Glossiness":
            if node_type in ["aiStandardSurface", "standardSurface"]:
                connect_glossiness_map(material, file_node, "specularRoughness")

            elif node_type == "blinn":
                connect_glossiness_map(material, file_node, "eccentricity")

            elif node_type == "phong":
                connect_phong_roughness_glossiness_map(material, file_node, texture_type)

            continue

        # Gestion de la roughness pour Phong
        if texture_type == "Roughness" and node_type == "phong":
            connect_phong_roughness_glossiness_map(material, file_node, texture_type)
            continue


        # Gestion des Ambient Occlusion Maps
        if texture_type == "Ambient Occlusion":
            connect_ambient_occlusion_map(material, file_node, node_type)
            continue

        # Gestion des Packed Maps
        if texture_type in packed_map_channels:
            connect_packed_map(material, file_node, texture_type, node_type)
            continue


        # Récupère l'attribut qui correspond au type de textures (basecolor, metallic, roughness etc)
        attribute = attributes.get(texture_type)

        # Gestion de la base color si ya déjà une AO
        if texture_type == "Base Color":

            attribute = attributes.get("Base Color")

            # Récupère le node connecté a base color
            connections = cmds.listConnections(
                f"{material}.{attribute}",
                source=True,
                destination=False
            )

            if connections:
                connected_node = connections[0]

                # Vérifie si c'est un multiply divide créer par l'outil
                if cmds.nodeType(connected_node) == "multiplyDivide":

                    if cmds.attributeQuery(
                        "is_ao_node",
                        node=connected_node,
                        exists=True
                    ):
                        # Remplace juste la base color
                        cmds.connectAttr(
                            f"{file_node}.outColor",
                            f"{connected_node}.input1",
                            force=True
                        )
                        continue

        # Connecte la texture au material si un attribut est compatible
        if attribute:

            # Détermine le canal de sortie de la texture OutColor ou OutAlpha
            # AO peut aussi parfois être en outColor donc sRGB on doit gérer sa éventuellement
            if texture_type in ["Base Color", "Emissive", "Specular", "Opacity", "Transparency"]:
                output = "outColor"

            else:
                output = "outAlpha"

            # Connecter la texture au material
            cmds.connectAttr(
                f"{file_node}.{output}",
                f"{material}.{attribute}",
                force=True
            )

            # Active l'émission pour les standard surface
            if texture_type == "Emissive":
                if node_type in ["aiStandardSurface", "standardSurface"]:
                    cmds.setAttr(f"{material}.emission", 1)


# Dict pour les maps packed
packed_map_channels = {
    "ARM" : {
        "Ambient Occlusion" : "outColorR",
        "Roughness" : "outColorG",
        "Metallic" : "outColorB"
    },

    "ORM" : {
        "Ambient Occlusion" : "outColorR",
        "Roughness" : "outColorG",
        "Metallic" : "outColorB"
    },

    "ORD" : {
        "Ambient Occlusion" : "outColorR",
        "Roughness" : "outColorG",
        "Height" : "outColorB"
    },

}
# Dict pour les types de normal map
normal_map_nodes = {
    "aiStandardSurface": "aiNormalMap",
    "standardSurface": "bump2d",
    "lambert": "bump2d",
    "blinn": "bump2d",
    "phong": "bump2d"
}

# Dict des types de matériaux qu'on peut créer
material_types = {
    "Arnold Standard Surface" : "aiStandardSurface",
    "Standard Surface" : "standardSurface",
    "Lambert" : "lambert",
    "Blinn" : "blinn",
    "Phong" : "phong"
}

# Dict des attributs (de destinations) des différents types de materials.
# Utilisé pour les connexions directes et la vérification
# des connexions existantes
# Les maps nécessitant des nodes intermédiaires sont
# traitées séparément dans leurs fonctions respectives.

material_attributes = {
    "aiStandardSurface": {
        "Base Color" : "baseColor",
        "Roughness": "specularRoughness",
        "Metallic" : "metalness",
        "Emissive": "emissionColor",
        "Opacity": "opacity",
        "Specular": "specularColor",
        "Specular Level" : "specular",
        # Pour vérifier si plusieurs même textures sélectionnées en meme temps
        "Normal" : "normalCamera",
        "Transparency": "opacity",
        "Glossiness" : "specularRoughness"
    },

    "standardSurface": {
        "Base Color" : "baseColor",
        "Roughness": "specularRoughness",
        "Metallic" : "metalness",
        "Emissive": "emissionColor",
        "Opacity": "opacity",
        "Specular": "specularColor",
        "Specular Level" : "specular",
        # Pour vérifier si plusieurs même textures sélectionnées en meme temps
        "Normal" : "normalCamera",
        "Transparency": "opacity",
        "Glossiness" : "specularRoughness"
    },

    "lambert":{
        "Base Color" : "color",
        "Emissive": "incandescence",
        "Transparency" : "transparency",
        # Pour vérifier si plusieurs même textures sélectionnées en meme temps
        "Normal" : "normalCamera",
        "Opacity" : "transparency"

    },

    "blinn":{
        "Base Color" : "color",
        "Emissive": "incandescence",
        "Specular": "specularColor",
        "Transparency" : "transparency",
        "Roughness" : "eccentricity",
        # Pour vérifier si plusieurs même textures sélectionnées en meme temps
        "Normal" : "normalCamera",
        "Opacity" : "transparency",
        "Glossiness" : "eccentricity"
    },

    "phong":{
        "Base Color" : "color",
        "Emissive": "incandescence",
        "Specular": "specularColor",
        "Transparency" : "transparency",
        # Pour vérifier si plusieurs même textures sélectionnées en meme temps
        "Normal" : "normalCamera",
        "Opacity" : "transparency",
        "Roughness" : "cosinePower",
        "Glossiness" : "cosinePower"
    },
}