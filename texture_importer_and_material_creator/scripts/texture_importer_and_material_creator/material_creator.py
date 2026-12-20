from maya import cmds
import re

def get_existing_materials():
    """Récupère les matériaux compatibles déjà présents dans la scène Maya."""

    # Récupère les materials
    materials = cmds.ls(materials=True)
    compatible_materials = []

    # Vérifie si les matériaux sont des types pris en charge par l'outil
    for material in materials:
        if get_material_type(material) in MATERIAL_TYPES.values():
            compatible_materials.append(material)

    return compatible_materials

def get_material_type(material_name):
    """Récupère le type d'un matériau existant dans Maya."""
    return cmds.nodeType(material_name)

def existing_material_name(material_name):
    """Vérifie si le nom du matériau est déjà utilisé dans Maya."""
    return cmds.objExists(material_name)

def is_ambient_occlusion_node(node):
    """Vérifie si le node est un multiplyDivide dédié à l'Ambient Occlusion créé par l'outil."""

    return(
        cmds.nodeType(node) == "multiplyDivide"
        and cmds.attributeQuery(
            "is_ao_node",
            node=node,
            exists=True
        )
    )

def is_existing_shading_groups(material):
    """Récupère les Shading Groups existants du matériau."""

    return cmds.listConnections(
        material,
        source=False,
        destination=True,
        type="shadingEngine"
    ) or []
    
def add_texture_info(texture_infos, file_node, texture_type):
    """Récupère le chemin de la texture et ajoute ses informations dans texture_infos."""

    file_path = cmds.getAttr(f"{file_node}.fileTextureName")

    if (file_node, file_path, texture_type) not in texture_infos:
        texture_infos.append((file_node, file_path, texture_type))

def get_material_textures(material, include_file_nodes=False):
    """Récupère les file nodes connectées au matériau et leurs types."""

    # Vérifie si le matériau existe
    if not existing_material_name(material):
        return[]

    # Récupère le type du matériau et les attributs comptabiles
    node_type = get_material_type(material)
    attributes = MATERIAL_ATTRIBUTES.get(node_type, {})

    texture_infos = []

    # Vérife les connexions de chaque attributs
    for texture_type, attribute in attributes.items():

        # Ignore Glossiness et Transparency pour éviter de vérifier deux fois le même attribut
        if texture_type in ["Glossiness", "Transparency"]:
            continue

        connections = cmds.listConnections(
            f"{material}.{attribute}",
            source=True,
            destination=False
        ) or []

        for connected_node in connections:

            # Récupère le type réel de la texture
            detected_type = texture_type

            # Vérifie si la Roughness vient d'une Glossiness map
            if texture_type == "Roughness" and cmds.nodeType(connected_node) == "reverse":
                detected_type = "Glossiness"

            # Gestion de Opacity et Transparency
            elif texture_type == "Opacity":
                is_reverse = cmds.nodeType(connected_node) == "reverse"

                if node_type == "lambert":
                    if not is_reverse:
                        detected_type = "Transparency"
                elif is_reverse:
                    detected_type = "Transparency"

            # Gestion de l'AO
            if texture_type == "Base Color" and is_ambient_occlusion_node(connected_node):

                    # Attributs du multiplyDivide et types des textures associés
                    ao_attributes = {
                        "input1" : "Base Color",
                        "input2" : "Ambient Occlusion",
                        "input2X" : "Ambient Occlusion",
                        "input2Y" : "Ambient Occlusion",
                        "input2Z" : "Ambient Occlusion"
                    }
                    for input_attribute, map_type in ao_attributes.items():
                        # Récupère les textures connectées au inputs
                        file_nodes = cmds.listConnections(
                            f"{connected_node}.{input_attribute}",
                            source=True,
                            destination=False,
                            type="file"
                        ) or []

                        for file_node in file_nodes:
                            add_texture_info(texture_infos, file_node, map_type)

                    continue

            # Récupération des file nodes avec l'historique du node connecté
            material_history = cmds.listHistory(connected_node) or []
            file_nodes = cmds.ls(material_history, type="file") or []

            # Récupère les chemins de chaque textures et leurs types
            for file_node in file_nodes:
                add_texture_info(texture_infos, file_node, detected_type)

    # Gestion des Height Maps / Displacement
    # Récupère les Height Maps à partir des shading groups
    shading_groups = is_existing_shading_groups(material)

    # Parcourt les Shading Group du matériau
    for shading_group in shading_groups:

        # Récupère les displacement nodes
        displacement_nodes = cmds.listConnections(
            f"{shading_group}.displacementShader",
            source=True,
            destination=False
        ) or []

        for displacement_node in displacement_nodes:
            # Récupère les files nodes connectés au displacement
            file_nodes = cmds.listConnections(
                f"{displacement_node}.displacement",
                source=True,
                destination=False,
                type="file",
            ) or []

            for file_node in file_nodes:
                add_texture_info(texture_infos, file_node, "Height")

    # Regroupe les types de textures associés à chaque file node
    # Pour les Packed Maps
    grouped_textures = {}

    for file_node, file_path, texture_type in texture_infos:

        if (file_node, file_path) not in grouped_textures:
            grouped_textures[(file_node, file_path)] = []

        grouped_textures[(file_node, file_path)].append(texture_type)

    # Réinitialise la liste pour reconstruire les informations des textures
    texture_infos = []

    for (file_node, file_path), texture_types in grouped_textures.items():

        # Vérifie si les types regroupés correspondent à une Packed Map
        for packed_type, channels in PACKED_MAP_CHANNELS.items():
            if set(texture_types) == set(channels):

                # Ajoute la Packed Map avec ou sans file node
                if include_file_nodes:
                    texture_infos.append((file_node, file_path, packed_type))
                else:
                    texture_infos.append((file_path, packed_type))
                break

        else: 
            # Ajoute les textures individuelles si aucune Packed Map correspond
            for texture_type in texture_types:
                if include_file_nodes:
                    texture_infos.append((file_node, file_path, texture_type))
                else:
                    texture_infos.append((file_path, texture_type))

    return texture_infos

def is_same_texture(file_node, file_path):
    """Vérifie si le file node correspond à la texture sélectionnée."""

    if cmds.nodeType(file_node) != "file":
        return False
    
    return cmds.getAttr(f"{file_node}.fileTextureName") == file_path

def disconnect_texture(material, file_path, texture_type):
    """Déconnecte une texture du matériau selon son type pour le Live Update."""

    # Récupère le type du matériau et ses attributs compatibles
    node_type = get_material_type(material)
    attributes = MATERIAL_ATTRIBUTES.get(node_type, {})

    # Déconnecte individuellement chaque canal des Packed Maps
    if texture_type in PACKED_MAP_CHANNELS:

        channels = PACKED_MAP_CHANNELS[texture_type]

        # Parcourt chaque type et les déconnectes
        for channel_texture_type in channels:
            disconnect_texture(material, file_path, channel_texture_type)

        return

    # Déconnecte la Height Map du Shading Group
    if texture_type == "Height":
        # Récupère et parcourt les shading groups du matériau
        shading_groups = is_existing_shading_groups(material)
        for shading_group in shading_groups:
            # Récupère la connexion du displacementShader
            connection = cmds.connectionInfo(
                f"{shading_group}.displacementShader",
                sourceFromDestination=True
            )
            
            if connection:

                # Récupère le nom du displacment node sans son attribut
                displacement_node = connection.split(".")[0]

                # Récupère les files nodes connectés au displacement
                file_nodes = cmds.listConnections(
                    f"{displacement_node}.displacement",
                    source=True,
                    destination=False,
                    type="file"
                ) or []

                for file_node in file_nodes:
                    # Vérifie si la texture est celle qu'on veut enlever
                    if is_same_texture(file_node, file_path):
                        cmds.disconnectAttr(
                            connection,
                            f"{shading_group}.displacementShader"
                        )   
                        break
        return
    
    # Utilise l'attribut Base Color pour retrouver la connexion de l'AO
    if texture_type == "Ambient Occlusion":
        attribute = attributes.get("Base Color")
    else:
        attribute = attributes.get(texture_type)

    if not attribute:
        return

    # Récupère la connexion existante de l'attribut
    connection = cmds.connectionInfo(
        f"{material}.{attribute}",
        sourceFromDestination=True
    )

    if not connection:
        return

    # Récupère le nom du node connecté sans son attribut
    connected_node = connection.split(".")[0]

    # Textures avec des connexions directes
    if is_same_texture(connected_node, file_path):
        cmds.disconnectAttr(connection, f"{material}.{attribute}")

    # Textures utilisant un ou des nodes intermédiaires
    elif cmds.nodeType(connected_node) in ["reverse", "bump2d", "aiNormalMap"]:

        # Récupère les files nodes dans l'historique du node intermédiaire
        intermediate_node_history = cmds.listHistory(connected_node)
        file_nodes = cmds.ls(intermediate_node_history, type="file")

        for file_node in file_nodes:
            if is_same_texture(file_node, file_path):
                cmds.disconnectAttr(connection, f"{material}.{attribute}")
                break

    # Déconnecte l'AO en conservant la Base Color
    elif texture_type == "Ambient Occlusion" and is_ambient_occlusion_node(connected_node):

        file_nodes = cmds.listConnections(
            f"{connected_node}.input2",
            source=True,
            destination=False,
            type="file"
        ) or []

        # Vérifie si AO est bien la texture sélectionné
        same_texture = False

        for file_node in file_nodes:
            if is_same_texture(file_node, file_path):
                same_texture = True
                break

        if not same_texture:
            return

        # Récupère la connexion de la Base Color dans le multiplyDivde
        base_color_connection = cmds.connectionInfo(
            f"{connected_node}.input1",
            sourceFromDestination=True
        )

        # Déconnecte le multiplyDivde du matériau
        cmds.disconnectAttr(connection, f"{material}.{attribute}")

        if base_color_connection:

            # Reconnecte directement la Base Color au matériau
            cmds.connectAttr(
                base_color_connection,
                f"{material}.{attribute}"
            )

        else:
            # Remet la couleur de base du matériau
            color = cmds.getAttr(f"{connected_node}.input1")[0]

            cmds.setAttr(
                f"{material}.{attribute}",
                *color,
                type="float3"
            )

    # Déconnecte la Base Color en conservant l'AO
    elif texture_type == "Base Color" and is_ambient_occlusion_node(connected_node):

        # Récupère la connexion de la Base Color dans le multiplyDivde
        base_color_connection = cmds.connectionInfo(
            f"{connected_node}.input1",
            sourceFromDestination=True
        )

        if base_color_connection:
            # Récupère encore le file node de la Base Color
            file_node = base_color_connection.split(".")[0]

            # Vérifie si la texture est bien celle qu'on veut enlever
            if not is_same_texture(file_node, file_path):
                return

            cmds.disconnectAttr(
                base_color_connection,
                f"{connected_node}.input1"
            )

            # Met la couleur blanche pour garder l'effet du AO
            cmds.setAttr(
                f"{connected_node}.input1",
                1,1,1,
                type="float3"
            )
 
def create_material(material_name, material_type):
    """Crée un nouveau matériau dans Maya"""

    # Récupère le type du node correspondant au matériau sélectionné
    node_type = MATERIAL_TYPES[material_type]
    
    # Création du matériau 
    material = cmds.shadingNode(
        node_type,
        asShader=True,
        name=material_name
    )

    return material

def get_shading_group(material):
    """Récupère ou crée le Shading Group du matériau."""

    shading_groups = is_existing_shading_groups(material)

    # Si un shading group existe déjà
    if shading_groups:
        return shading_groups[0]

    # Création d'un shading group s'il n'existe pas
    shading_group = cmds.sets(
        renderable=True,
        noSurfaceShader=True,
        empty=True,
        name=f"SG_{material}"
    )

    # Connecte le matériau au Shading Group
    cmds.connectAttr(
        f"{material}.outColor",
        f"{shading_group}.surfaceShader"
    )

    return shading_group

def connect_normal_map(material, file_node, node_type):
    """Connecte la Normal Map au matériau via un node intermédiaire."""

    # Récupère le type de node intermédiaire compatible
    normal_node_type = NORMAL_MAP_NODES.get(node_type)

    if not normal_node_type:
        return

    # Création du node intermédiaire
    normal_node = cmds.shadingNode(
        normal_node_type,
        asUtility=True,
        name=f"{file_node}_NormalMap"
    )

    # Récupère le nom de la texture pour détecter si on utilise 
    # DirectX au lieu de DirectY
    file_path = cmds.getAttr(f"{file_node}.fileTextureName")
    file_name = file_path.split("/")[-1].lower()

    # Liste de noms DX
    directx_names = [
        "dx", "directx", "normaldx", "normdx",
        "nrmdx", "nordx", "normaldirectx"
    ]

    # Sépare les différentes parties du nom avec re
    name_parts = re.split(r"[_\-\s.]+", file_name)

    # Bool qui détermine si on doit inverser le canal vert
    # False par défaut
    flip_green = False

    for name in directx_names:
        if name in name_parts:
            flip_green = True
            break

    # ARNOLD NORMAL MAP
    if normal_node_type == "aiNormalMap":

        # Pour le flip green
        cmds.setAttr(f"{normal_node}.invertY", flip_green)

        # Connecte la texture au node aiNormalMap
        cmds.connectAttr(
            f"{file_node}.outColor",
            f"{normal_node}.input"
        )
        output = "outValue"

    # MAYA BUMP 2D
    elif normal_node_type == "bump2d":

        # Configure le node en Tangent Space Normals
        cmds.setAttr(f"{normal_node}.bumpInterp", 1)

        # Pour Flip Green channel
        cmds.setAttr(f"{normal_node}.aiFlipG", flip_green)

        cmds.connectAttr(
            f"{file_node}.outAlpha",
            f"{normal_node}.bumpValue"
        )

        output = "outNormal"

    # Connecte le node intermédiaire au matériau
    cmds.connectAttr(
        f"{normal_node}.{output}",
        f"{material}.normalCamera",
        force=True
    )

def connect_opacity_map(material, file_node, attribute):
    """Inverse l'Opacity ou la Transparency Map via un node reverse."""

    # Création du node reverse pour inverser l'opacité
    reverse_node = cmds.shadingNode(
        "reverse",
        asUtility=True,
        name=f"{file_node}_Reverse"
    )

    # Pour OpenPBR
    # Définition des attributs
    if attribute == "geometryOpacity":
        source = "outAlpha"
        input_attribute = "inputX"
        output = "outputX"

    else:
        source = "outColor"
        input_attribute = "input"
        output = "output"

    # Connecte la texture au reverse node
    cmds.connectAttr(
        f"{file_node}.{source}",
        f"{reverse_node}.{input_attribute}"
    )

    # Connecte le reverse node au matériau
    cmds.connectAttr(
        f"{reverse_node}.{output}",
        f"{material}.{attribute}",
        force=True
    )

def connect_displacement_map(material, file_node, output="outAlpha"):
    """Connecte la Height Map au Shading Group."""

    shading_group = get_shading_group(material)

    # Création du node displacementShader
    displacement_node = cmds.shadingNode(
        "displacementShader",
        asShader=True,
        name=f"{file_node}_Displacement"
    )

    # Connecte la texture au displacementShader
    cmds.connectAttr(
        f"{file_node}.{output}",
        f"{displacement_node}.displacement"
    )

    # Connecte le displacementShader au Shading Group
    cmds.connectAttr(
        f"{displacement_node}.displacement",
        f"{shading_group}.displacementShader",
        force=True
    )

def connect_glossiness_map(material, file_node, attribute):
    """Inverse la Glossiness Map pour avoir une Roughness Map."""

    # Création du node pour inverser la Glossiness
    reverse_node = cmds.shadingNode(
        "reverse",
        asUtility=True,
        name=f"{file_node}_Reverse"
    )

    # Connecte la texture au reverse node
    cmds.connectAttr(
        f"{file_node}.outAlpha",
        f"{reverse_node}.inputX"
    )

    # Connecte le reverse node au matériau
    cmds.connectAttr(
        f"{reverse_node}.outputX",
        f"{material}.{attribute}",
        force=True
    )

def connect_packed_map(material, file_node, texture_type, node_type):
    """Connecte les différents canaux d'une Packed Map au matériau."""

    # Récupère les channels des Packed Maps et les attributs du matériau
    channels = PACKED_MAP_CHANNELS[texture_type]
    attributes = MATERIAL_ATTRIBUTES.get(node_type, {})

    # Parcourt les types de textures et leurs channels associés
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

        # Connexion directe à un attribut compatible du matériau
        attribute = attributes.get(channel_texture_type)

        # Connecter la texture au matériau
        if attribute:
            cmds.connectAttr(
                f"{file_node}.{output}",
                f"{material}.{attribute}",
                force=True
            )

def connect_ambient_occlusion_map(material, file_node, node_type, output="outColor"):
    """Combine l'Ambient Occlusion avec la Base Color via un node intermédaire multiplyDivide."""

    # Récupère l'attribut de Base Color du matériau
    attribute = MATERIAL_ATTRIBUTES[node_type]["Base Color"]

    # Récupère la connexion actuelle de la Base Color
    base_color_connection = cmds.listConnections(
        f"{material}.{attribute}",
        source=True,
        destination=False,
        plugs=True
    )

    # Vérifie si un node Ambient Occlusion créé par l'outil existe déjà 
    existing_multiply_node = None

    if base_color_connection:
        # Récupère le nom du node connecté à la base color
        connected_node = base_color_connection[0].split(".")[0]

        if is_ambient_occlusion_node(connected_node):
            existing_multiply_node = connected_node

    # Réutilise le multiply node existant
    if existing_multiply_node:
        multiply_node = existing_multiply_node

        # Déconnecte les anciennes connexions de l'AO (individuelle ou Packed Map)
        for input_attribute in ["input2","input2X","input2Y","input2Z"]:
            destination = f"{multiply_node}.{input_attribute}"

            # Récupère la connexion existante
            source = cmds.connectionInfo(
                destination,
                sourceFromDestination=True
            )

            # Déconnecte seulement les connexions directes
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

        # Identifie le node comme un node AO créé par l'outil 
        # afin de ne pas le mélanger avec les autres multiply dans maya
        cmds.addAttr(
            multiply_node,
            longName="is_ao_node",
            attributeType="bool",
            defaultValue=True
        )

        # Configurer l'opération en multiply
        cmds.setAttr(f"{multiply_node}.operation", 1)
    
        # Transfère la connexion existante de la Base Color vers le multiplyDivde
        if base_color_connection:
            cmds.disconnectAttr(
                base_color_connection[0],
                f"{material}.{attribute}"
            )

            cmds.connectAttr(
                base_color_connection[0],
                f"{multiply_node}.input1"
            )

        # Conserve la couleur actuelle du matériau si aucune texture n'est connectée
        else:
            color = cmds.getAttr(f"{material}.{attribute}")[0]

            cmds.setAttr(
                f"{multiply_node}.input1",
                *color,
                type="float3"
            )        
    # Connexion d'une AO individuelle
    if output == "outColor":
        cmds.connectAttr(
            f"{file_node}.{output}",
            f"{multiply_node}.input2"
        )

    # Connexion du channel AO d'une Packed Map aux trois axes
    else:
        for axis in ["X", "Y", "Z"]:
            cmds.connectAttr(
                f"{file_node}.{output}",
                f"{multiply_node}.input2{axis}"
        )
            
    # Connecte le multiplyDivide au matériau s'il vient d'être créé
    if not existing_multiply_node:
        cmds.connectAttr(
            f"{multiply_node}.output",
            f"{material}.{attribute}"
        )

def connect_textures(material, file_nodes):
    """Connecte les textures au matériau selon leur type."""

    # Récupère le type du matériau et ses attributs compatibles
    node_type = get_material_type(material)
    attributes = MATERIAL_ATTRIBUTES.get(node_type, {})

    # Traite l'AO et les Packed Maps en dernier 
    # pour éviter les conflits avec la Base Color
    file_nodes = sorted(
        file_nodes, 
        key=lambda texture: texture[1] == "Ambient Occlusion"
        or texture[1] in PACKED_MAP_CHANNELS
    )

    # Parcourt les files nodes et leurs types de textures
    for file_node, texture_type in file_nodes:

        # Normal Map
        if texture_type == "Normal":
            connect_normal_map(material, file_node, node_type)
            continue

        # Inverse l'Opacity en Transparency pour Lambert
        if texture_type == "Opacity" and node_type == "lambert":
            connect_opacity_map(material, file_node, "transparency")
            continue
        
        # Inverse la Transparency en Opacity pour les autres matériaux
        if texture_type == "Transparency" and node_type in [
            "aiStandardSurface", "standardSurface", "openPBRSurface"
        ]:
            connect_opacity_map(
                material, file_node, attributes["Transparency"]
            )
            continue

        # Height Map / Displacement
        if texture_type == "Height":
            connect_displacement_map(material, file_node)
            continue

        # Glossiness Map
        if texture_type == "Glossiness":
            if texture_type in attributes:
                connect_glossiness_map(material, file_node, attributes[texture_type])
            continue

        # Ambient Occlusion Map
        if texture_type == "Ambient Occlusion":
            connect_ambient_occlusion_map(material, file_node, node_type)
            continue

        # Packed Maps
        if texture_type in PACKED_MAP_CHANNELS:
            connect_packed_map(material, file_node, texture_type, node_type)
            continue

        # Récupère l'attribut qui correspond au type de texture
        attribute = attributes.get(texture_type)

        # Remplace la Base Color en conservant l'AO existante
        if texture_type == "Base Color":

            # Récupère le node connecté a base color
            connections = cmds.listConnections(
                f"{material}.{attribute}",
                source=True,
                destination=False
            )

            if connections:
                connected_node = connections[0]

                if is_ambient_occlusion_node(connected_node):
                    cmds.connectAttr(
                        f"{file_node}.outColor",
                        f"{connected_node}.input1",
                        force=True
                    )
                    continue

        # Connexion directe à un attribut compatible du matériau
        if attribute:

            # Détermine le canal de sortie de la texture (OutColor ou OutAlpha)
            if texture_type == "Opacity" and node_type == "openPBRSurface":
                output= "outAlpha"

            elif texture_type in ["Base Color", "Emissive", "Specular", "Opacity", "Transparency"]:
                output = "outColor"

            else:
                output = "outAlpha"

            # Connecte la texture au matériau
            cmds.connectAttr(
                f"{file_node}.{output}",
                f"{material}.{attribute}",
                force=True
            )

            # Active l'émission pour les Standard Surface
            if texture_type == "Emissive":
                if node_type in ["aiStandardSurface", "standardSurface"]:
                    cmds.setAttr(f"{material}.emission", 1)

                elif node_type == "openPBRSurface":
                    # 1000 va probablement changer car valeur random 
                    cmds.setAttr(f"{material}.emissionLuminance", 1000)


# DICTIONNAIRE DE CONSTANTES

# Types de Packed Maps et leur canaux associés
PACKED_MAP_CHANNELS = {
    "ARM / ORM" : {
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

# Types de nodes Normal Map compatibles avec chaque matériau
NORMAL_MAP_NODES = {
    "aiStandardSurface": "aiNormalMap",
    "standardSurface": "bump2d",
    "openPBRSurface" :"bump2d",
    "lambert": "bump2d",
}

# Types de matériaux pris en charge par l'outil
MATERIAL_TYPES = {
    "Arnold Standard Surface" : "aiStandardSurface",
    "Standard Surface" : "standardSurface",
    "OpenPBR Surface" : "openPBRSurface",
    "Lambert" : "lambert",
}

# Attributs communs à Arnold Standard Surface et Standard Surface
STANDARD_SURFACE_ATTRIBUTES = {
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
}

# Attributs de destination des textures selon le type de matériau
# Utilisés pour les connexions et la récupération des textures existantes
MATERIAL_ATTRIBUTES = {
    "aiStandardSurface": STANDARD_SURFACE_ATTRIBUTES,
    "standardSurface": STANDARD_SURFACE_ATTRIBUTES,

    "openPBRSurface": {
        "Base Color" : "baseColor",
        "Roughness": "specularRoughness",
        "Metallic" : "baseMetalness",
        "Emissive": "emissionColor",
        "Opacity": "geometryOpacity",
        "Specular": "specularColor",
        "Specular Level" : "specularWeight",
        # Pour vérifier si plusieurs même textures sélectionnées en même temps
        "Normal" : "normalCamera",
        "Transparency": "geometryOpacity",
        "Glossiness" : "specularRoughness"
    },

    "lambert":{
        "Base Color" : "color",
        "Emissive": "incandescence",
        "Transparency" : "transparency",
        # Pour vérifier si plusieurs même textures sélectionnées en même temps
        "Normal" : "normalCamera",
        "Opacity" : "transparency"

    }

}