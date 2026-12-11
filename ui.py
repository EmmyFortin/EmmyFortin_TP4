from PySide6.QtWidgets import (
    QWidget,
    QLineEdit,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QMessageBox,
    QGroupBox,
    QComboBox,
    QStyle,
    QRadioButton,
    QFileDialog,
    QHeaderView,
    QTableWidget,
    QTableWidgetItem
)
from PySide6.QtCore import Qt
import texture_importer
import material_creator
import os

import maya.OpenMayaUI as omui
from shiboken6 import wrapInstance

# Pour avoir la fênetre du tool always on top
def maya_main_window():
    pointer = omui.MQtUtil.mainWindow()
    return wrapInstance(int(pointer),QWidget)


# Petite classe pour ne pas scroll accidentellement dans les QComboBox
# Au lieu de mettre un QComboBox je vais dircement mettre NoScrollQComboBox 
# car c'est une modif de la classe QComboBox de PySide6
class NoScrollComboBox(QComboBox):
    """Empêche le scroll dans les QComboBox."""

    def wheelEvent(self, event):
        event.ignore()

class TextureImporterMaterialCreator(QWidget):

    def __init__(self):
        super().__init__(maya_main_window())
        self.setWindowFlags(Qt.Window)
        self.source = None

        # Stock les chemins complets des textures
        self.texture_paths = []
        
        # Stock juste les noms des textures
        self.texture_file_names = []

        self.setWindowTitle("Texture Importer and Material Creator")
        self.setMinimumWidth(450)
        self.create_ui()
        self.adjustSize()

    def add_widgets_to_layout(self, layout, *widgets):
        """Ajoute plusieurs widgets à un meme layout."""

        for widget in widgets:
            layout.addWidget(widget)

    def create_ui(self):

        # Création du layout principal
        self.main_layout = QVBoxLayout(self)

        # Création des 2 sections de l'outil
        self.texture_group_box = QGroupBox("Texture Importer")
        self.material_group_box = QGroupBox("Material Creator")

        # Variable pour la hauteur des champs
        self.height_value = 40
        
        # Création des layouts des group box
        self.texture_group_layout = QVBoxLayout()
        self.material_group_layout = QVBoxLayout()

        # Ajout des groups box dans les groups layout
        self.texture_group_box.setLayout(self.texture_group_layout)
        self.material_group_box.setLayout(self.material_group_layout)
        
################################################### UI DU GROUP BOX TEXTURE ###############################################

        # Browse Texture Button
        self.texture_files_label = QLabel("Select Texture Files")
        self.browse_texture_button = QPushButton("Browse Textures")
        self.browse_texture_button.setMinimumHeight(80)
        self.browse_texture_button.setIcon(
            self.style().standardIcon(QStyle.SP_DirOpenIcon)
        )

        # Création du QTableWidget pour afficher les texture sélectionné
        self.texture_table_box = QTableWidget(columnCount=3)
        self.texture_table_box.setMinimumHeight(150)
        self.texture_table_box.setMaximumHeight(250)

        # Définit les noms des colonnes
        self.texture_table_box.setHorizontalHeaderLabels([
            "Texture Name",
            "Texture Map Type",
            ""
        ])

        # Permet d'avoir deux colonnes qui prennent 50% de largeur chaque - la largeur du bouton add
        self.texture_table_box.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )

        # Pour le bouton remove
        self.texture_table_box.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.ResizeMode.ResizeToContents
        )

        self.texture_table_box.setVisible(False)

        # Appelle la fonction browse_textures
        self.browse_texture_button.clicked.connect(self.browse_textures)

        # Ajoute les widgets dans le layout texture group
        self.add_widgets_to_layout(
            self.texture_group_layout,

            # Widgets
            self.texture_files_label,
            self.browse_texture_button,
            self.texture_table_box
        )


################################################### UI DU GROUP BOX MATERIAL ###############################################

        # Label du du layout de choix de mat
        # Trouver un meilleur label
        self.material_mode_label = QLabel("Material Mode")

        # Création des QRadioButtons
        self.radio_button_create_new_material = QRadioButton("Create New Material")
        self.radio_button_use_existing_material = QRadioButton("Use Existing Material")

        # Actif par défaut
        self.radio_button_create_new_material.setChecked(True)

        # QComboxBox et QLabel qui affiche les mat existants
        self.existing_material_box_label = QLabel("Select Existing Material")
        self.existing_material_box = QComboBox()
        self.existing_material_box.setFixedHeight(self.height_value)

        # Hidden au départ
        self.existing_material_box.setVisible(False)
        self.existing_material_box_label.setVisible(False)

        # Si on selectionne le radio button use existing mat on affiche le QComboBox
        self.radio_button_use_existing_material.toggled.connect(
            self.update_materials_fields
        )

        # Pour update le nom et le type quand on choisi un autre material dans existing_material_box
        self.existing_material_box.currentTextChanged.connect(
            self.update_materials_fields
        )

        # Ajoute les widgets dans le layout du material mode
        self.add_widgets_to_layout(
            self.material_group_layout,

            # Widgets
            self.material_mode_label,
            self.radio_button_create_new_material,
            self.radio_button_use_existing_material,
            self.existing_material_box_label,
            self.existing_material_box
        )
        
        # Layout de material type 
        self.material_type_label = QLabel("Material Type")
        self.material_name_label = QLabel("Material Name")

        # QComboBox qui affiche les material Type
        self.material_type_box = QComboBox()
        self.material_type_box.setFixedHeight(self.height_value)

        # Ajoute la liste des materials qu'on peut créer (dict material_types)
        self.material_type_box.addItems(material_creator.material_types.keys())

        # QLineEdit du nom du material 
        self.material_name_field = QLineEdit()
        self.material_name_field.setFixedHeight(self.height_value)

        # Ajoute les widgets dans le layout du material type
        self.add_widgets_to_layout(
            self.material_group_layout,

            # Widgets
            self.material_type_label,
            self.material_type_box,
            self.material_name_label,
            self.material_name_field
        )

        # Création du QPushButton pour la création du material
        self.create_material_button = QPushButton("Create Material")
        self.create_material_button.clicked.connect(
            self.material_creation_process
        )

        # Ajout les widgets et les sub layout au layout
        self.add_widgets_to_layout(
            self.main_layout,

            # Widgets
            self.texture_group_box,
            self.material_group_box,
            self.create_material_button
        )

    def browse_textures(self):
        """Ouvre l'explorateur pour sélectionner des textures."""

        #self.texture_table_box.setVisible(True)

        files_to_browse, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Textures",
            "",
            "Image Files (*.png *.jpg *.jpeg *.tif *.tiff *.tga *.exr)"
        )

        # Si des fichiers sont browser
        if files_to_browse:

            self.texture_table_box.setVisible(True)
            self.browse_texture_button.setText("Add Textures")

            # Empêche l'ajout d'une texture déjà sélectionné
            for file_path in files_to_browse:
                if file_path in self.texture_paths:
                    continue

                # Ajoute les chemins et les noms des nouvelles textures
                self.texture_paths.append(file_path)
                self.texture_file_names.append(os.path.basename(file_path))
    
                # Ajoute une nouvelle rangée
                row = self.texture_table_box.rowCount()
                self.texture_table_box.insertRow(row)
    
                # Affiche le nom de la texture
                self.texture_table_box.setItem(
                    row, 0, QTableWidgetItem(os.path.basename(file_path))
                )
    
                # Création du bouton x pour retirer des textres
                remove_texture_button = QPushButton("x")
                remove_texture_button.setObjectName("removeTextureButton")
                remove_texture_button.setMinimumWidth(26)

                # Call la fonction pour remove
                remove_texture_button.clicked.connect(
                    lambda checked=False, path=file_path: self.remove_texture(path)
                )
    
                # Ajoute le bouton 
                self.texture_table_box.setCellWidget(
                    row, 2, remove_texture_button
                )

            # Appelle la fonction transmit_texture_info
            self.display_texture_types()


    def remove_texture(self, file_path):
        """Supprime une texture ajoutée au tableau."""

        # Récupère l'index de ma texture / row de celle-ci
        row = self.texture_paths.index(file_path)

        # Supprime le chemin et le nom des listes
        self.texture_paths.pop(row)
        self.texture_file_names.pop(row)

        # Supprime la rangée du tableau
        self.texture_table_box.removeRow(row)

        # Remettre le texte de base du button pour browse
        if not self.texture_paths:
            self.texture_table_box.setVisible(False)
            self.browse_texture_button.setText("Browse Textures")

            # Permet le layout responsive
            self.texture_group_box.updateGeometry()
            self.main_layout.activate()
            self.resize(self.width(), self.main_layout.minimumSize().height())



    def display_texture_types(self):
        """Détecte et affiche les types de textures sélectionnées."""

        # Listes des textures déjà détectées
        detected_texture_types = []

        # Pour chaque texture sélectionnée
        for row, file_name in enumerate(self.texture_file_names):

            # Pour ne pas écraser ce qui existe déjà
            existing_combo_box = self.texture_table_box.cellWidget(row, 1)

            if existing_combo_box:
                detected_texture_types.append(existing_combo_box.currentText())
                continue

            # Récupère le type de texture détecté
            texture_type = texture_importer.detect_texture_type(file_name)
            texture_type_box = NoScrollComboBox()

            # On ajoute les types de texture map disponible dans le texture_type_box 
            texture_type_box.addItems(
                ["Unknown"] + list(texture_importer.texture_types.keys())
            )

            # Détecte le texture type de la texture sélectionné
            texture_type_box.setCurrentText(texture_type)

            # Ajoute le QComboBox dans la deuxième colonne de la table
            self.texture_table_box.setCellWidget(row, 1, texture_type_box)

            # Si le type de texture détecté n'est pas connu (pas dans dict)
            # On appelle create_message avec le type de message unknown texture
            if texture_type == "Unknown":
                self.create_message("unknown_texture", file_name)

            elif texture_type in detected_texture_types:
                self.create_message("duplicate_texture_type")

            else:
                detected_texture_types.append(texture_type)

    def transmit_texture_infos(self):
        """Récupère et transmet les infos des textures."""

        # Stock les infos des textures
        texture_infos = []

        # Récupère les données et les stock dans texture_info
        for row, file_path in enumerate(self.texture_paths):
            # Check toutes les textures types box (QComboBox) et les textures type
            texture_type_box = self.texture_table_box.cellWidget(row,1)
            texture_type = texture_type_box.currentText()

            # Ajout à texture_info
            texture_infos.append((file_path, texture_type))

        return texture_infos

    def update_materials_fields(self, value):
        """Met à jour les champs selon le mode de matériaux choisi."""

        # Récupère l'état actuel du radio button
        checked = self.radio_button_use_existing_material.isChecked()

        # Affiche ou cache le existing_material_box 
        self.existing_material_box.setVisible(checked)
        self.existing_material_box_label.setVisible(checked)

        # Active ou désactive le champ de nom (car si mat existe déjà, y déja un nom) et le material_type_box (car le type de mat est déjà définit)
        self.material_name_field.setEnabled(not checked)
        self.material_type_box.setEnabled(not checked)

        # on doit update la liste des materials existants
        # Vérifie si on utilise un matérial qui existe
        if self.radio_button_use_existing_material.isChecked():
            # Update la liste lorsqu'on change de mode (existing mat or new mat)
            if isinstance(value, bool) and checked:
                self.update_existing_materials()

            # Récupère le matérial sélectionné dans exising mat
            material_name = self.existing_material_box.currentText()

            if material_name:
                # Récupere le type maya
                material_type = material_creator.get_material_type(material_name)

                # Affiche le nom
                self.material_name_field.setText(material_name)

                # Affiche son type
                for display_name, maya_material_type in material_creator.material_types.items():
                    if maya_material_type == material_type:
                        self.material_type_box.setCurrentText(display_name)
                        break
                else:
                    self.material_type_box.setCurrentIndex(-1)

        else:
            # Active les valeurs par défaut pour un nouveau mat
            self.material_name_field.clear()
            self.material_type_box.setCurrentIndex(0)

        # Permet le layout responsive
        self.material_group_box.updateGeometry()
        self.main_layout.activate()
        self.resize(self.width(), self.main_layout.minimumSize().height())


    def update_existing_materials(self):
        """Met à jour la liste des matériaux existant dans Maya."""

        # Récupère les matériaux dans la scène avec la fonction get_existing_materials dans material_creator
        materials = material_creator.get_existing_materials()

        # Vide la liste pour pas avoir de double
        self.existing_material_box.clear()

        # Ajout les materiaux dans exisiting material box
        self.existing_material_box.addItems(materials)

        # Pour le material sélectionner dans le existing_material_box
        material_name = self.existing_material_box.currentText()

        if material_name:
            # Récupère le type du mat
            material_type = material_creator.get_material_type(material_name)

            # Affiche son nom
            self.material_name_field.setText(material_name)

            # Affiche son type (check le dict material_types dans importer creator)
            for current_material_name, maya_material_type in material_creator.material_types.items():
                if maya_material_type == material_type:
                    self.material_type_box.setCurrentText(current_material_name)
                    # on arrete quand on trouve
                    break

    def transmit_material_infos(self):
        """Récupère et transmet les infos des matériaux."""

        # CREATE NEW MATERIAL
        if self.radio_button_create_new_material.isChecked():

            # Récupère le type choisi dans material_type_box et son nom enter dans material name
            material_type = self.material_type_box.currentText()
            material_name = self.material_name_field.text().strip()

            # Message si nom est vide
            if not material_name:
                self.create_message("name_warning")
                return None

            # Si le nom est déjà utilisé
            if material_creator.existing_material_name(material_name):
                self.create_message("name_already_used")
                return None

        # USE EXISTING MATERIAL
        elif self.radio_button_use_existing_material.isChecked():

            # Récupère le nom du material existant sélectionné dans le existing material box et son type
            material_name = self.existing_material_box.currentText()

            # Vérifie si le material existe encore dans Maya
            if not material_name or not material_creator.existing_material_name(material_name):
                self.create_message("invalid_material")
                return None
            
            material_type = self.material_type_box.currentText()

        return material_name, material_type, self.radio_button_create_new_material.isChecked()

    def create_message(self, message_type, unknown_texture_message = ""):

        if message_type == "name_warning":
            QMessageBox.warning(
                self,
                "WARNING",
                "Please add a name to your new material."
            )

        elif message_type == "name_already_used":
            QMessageBox.warning(
                self,
                "WARNING",
                "This material name is already used. Please chose another name."
            )

        elif message_type == "unknown_texture":
            QMessageBox.warning(
                self,
                "Unknown Texture",
                f"Could not detect the texture type for : {unknown_texture_message}"
            )

        elif message_type == "invalid_material":
            QMessageBox.warning(
                self,
                "Invalid Material",
                "Please select a valid existing material."
            )

        elif message_type == "done":
            QMessageBox.information(
                self,
                "Material Created",
                "Material created succesfully."
            )

        elif message_type == "no_changes":
            QMessageBox.warning(
                self,
                "No Changes Detected",
                "Please, in order to modified an already exisiting material, select textures."
            )

        elif message_type == "roughness_glossiness_conflict":
            QMessageBox.warning(
                self,
                "Texture Conflict",
                "Roughness and Glossiness maps can't be used together."
                "Please, select only one of these textures."
            )
        
        elif message_type == "multiple_packed_maps":
            QMessageBox.warning(
                self,
                "Multiple Packed Maps Selected",
                "Only one Packed Map can be use at a time."
            )

        elif message_type == "packed_map_conflict":
            QMessageBox.warning(
                self,
                "Packed Maps Conflict",
                "The selected Packed Map contains channels that conflict with other selected textures."
                "Please remove the conflicting textures before continuing."
            )

        elif message_type == "duplicate_texture_type":
            QMessageBox.warning(
                self,
                "Duplicate Texture Type",
                "More than one texture of the same type have been selected."
                "Please select only one texture per texture type."
            )

        elif message_type == "replace_texture_confirmation":
            answer =  QMessageBox.question(
                self,
                "Existing Texture Connections",
                "Some texture attributes are already connected."
                "Do you want to replace the exisiting connections ?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )

            return answer == QMessageBox.StandardButton.Yes



    def material_creation_process(self):
        """Récupère les infos des textures et des matériaux et créer le material."""

        # Récupère les infos des textures et des materiaux
        texture_infos = self.transmit_texture_infos()
        material_infos = self.transmit_material_infos()

        # Arrête la fonction si les infos sont pas valides
        if material_infos is None:
            return

        # Décomposer material infos (car est un tuple) pour avoir les 3 infos
        material_name, material_type, create_new_material = material_infos

        # si ya pas de changement fait au material qui existe déjà on affiche un message et on ne crée pas le mat
        if not create_new_material and not texture_infos:
            self.create_message("no_changes")
            return

        # Pour éviter un conflit entre la roughness et la glossiness car on peut pas avoir les deux. 
        # texture[1] = type de texture et texture = file_path
        texture_types = [texture[1] for texture in texture_infos]

        # Vérifie si un même type de texture est présent plus d'une fois avant de créer le mat
        for texture_type in texture_types:
            if texture_types.count(texture_type) > 1:
                self.create_message("duplicate_texture_type")
                return

        # Vérifie si on a une roughness et une glossiness
        if "Roughness" in texture_types and "Glossiness" in texture_types:
            # On veut donner afficher un message
            self.create_message("roughness_glossiness_conflict")
            return

        # Pour éviter un conflit entre les packeds map et les autres textures
        # On récupère les ou la packed maps sélectionnées
        packed_maps = []
        for texture_type in texture_types :
            if texture_type in material_creator.packed_map_channels:
                packed_maps.append(texture_type)

        # Envoyer un message si plusieurs packed maps sont sélectionnées
        if len(packed_maps) > 1:
            self.create_message("multiple_packed_maps")
            return

        # Vérifie si ya des conflits entre les packed maps et les textures individuelles
        for packed_map in packed_maps:
            for channel_texture_type in material_creator.packed_map_channels[packed_map]:
                if channel_texture_type in texture_types:
                    self.create_message("packed_map_conflict")
                    return

        # Vérification supplémentaire pour la glossiness
        if packed_maps and "Glossiness" in texture_types:
            self.create_message("packed_map_conflict")
            return

        if not create_new_material:
            if material_creator.has_existing_connection(material_name, texture_infos):
                if not self.create_message("replace_texture_confirmation"):
                    return
        
        # Transmet les infos à texture_importer
        file_nodes = texture_importer.create_file_nodes(texture_infos)

        # Transmet les infos du ui à material_creator
        material = material_creator.create_material(material_name, material_type, create_new_material)

        # Transmet les infos de textures_importer à material_creator
        material_creator.connect_textures(material, file_nodes)
        self.create_message("done")




