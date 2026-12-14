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
from maya import cmds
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
        # self.source = None

        # Stock les chemins complets des textures
        self.texture_paths = []
        
        # Stock juste les noms des textures
        self.texture_file_names = []

        # Stock les textures du mode Create New Material
        self.new_material_texture_infos = []

        self.setWindowTitle("Texture Importer and Material Creator")
        self.setMinimumWidth(450)
        self.create_ui()
        self.adjustSize()

        # Pour actualiser le UI lors des CTRL Z
        self.undo_job = cmds.scriptJob(
            event=["Undo", self.refresh_after_undo_redo]
        )

        # Pour actualiser le UI lors des CTRL Z
        self.redo_job = cmds.scriptJob(
            event=["Redo", self.refresh_after_undo_redo]
        )

    def add_widgets_to_layout(self, layout, *widgets):
        """Ajoute plusieurs widgets à un meme layout."""

        for widget in widgets:
            layout.addWidget(widget)

    def resize_window(self, group_box):
        """Adapte la taille de la fenêtre selon le contenu."""
        group_box.updateGeometry()
        self.main_layout.activate()
        self.resize(self.width(), self.main_layout.minimumSize().height())

    def get_material_name_and_type(self):
        """Récupère le nom et le type du material existant sélectionné."""

        material_name = self.existing_material_box.currentText()
        node_type = material_creator.get_material_type(material_name)

        return material_name, node_type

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

        # Empêche la modification des cellules du tableau (nom de texture files)
        # pour ne pas briser les paths
        self.texture_table_box.setEditTriggers(QTableWidget.NoEditTriggers)

        # Définit les noms des colonnes
        self.texture_table_box.setHorizontalHeaderLabels([
            "Texture Name",
            "Texture Map Type",
            ""
        ])

        # Permet d'avoir deux colonnes qui prennent 50% de largeur chaque - la largeur du bouton x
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
        self.radio_button_use_existing_material = QRadioButton("Edit Existing Material")

        # Actif par défaut
        self.radio_button_create_new_material.setChecked(True)

        # QComboxBox et QLabel qui affiche les mat existants
        self.existing_material_box_label = QLabel("Select Existing Material")
        self.existing_material_box = NoScrollComboBox()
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
        
        # Layout de material type 
        self.material_type_label = QLabel("Material Type")
        self.material_name_label = QLabel("Material Name")

        # QComboBox qui affiche les material Type
        self.material_type_box = NoScrollComboBox()
        self.material_type_box.setFixedHeight(self.height_value)

        # Ajoute la liste des materials qu'on peut créer (dict material_types)
        self.material_type_box.addItems(material_creator.material_types.keys())

        # QLineEdit du nom du material 
        self.material_name_field = QLineEdit()
        self.material_name_field.setFixedHeight(self.height_value)

        # Ajoute les widgets dans le layout du material mode
        self.add_widgets_to_layout(
            self.material_group_layout,

            # Widgets Material Mode
            self.material_mode_label,
            self.radio_button_create_new_material,
            self.radio_button_use_existing_material,
            self.existing_material_box_label,
            self.existing_material_box,

            # Material Type et Name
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
        """Ouvre l'explorateur pour sélectionner des textures et ajoute les textures dans le tableau."""

        files_to_browse, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Textures",
            "",
            "Image Files (*.png *.jpg *.jpeg *.tif *.tiff *.tga *.exr)"
        )

        # Si des fichiers sont browser
        if files_to_browse:

            # Conserve uniquement les nouvelles textures valides
            new_file_paths = []
            new_texture_infos = []
            new_texture_types = []
            incompatible_textures = []
            
            if self.radio_button_use_existing_material.isChecked():
                material_name, node_type = self.get_material_name_and_type()

            for file_path in files_to_browse:

                if file_path not in self.texture_paths:

                    # Valider en mode Edit/Use Existing material
                    if self.radio_button_use_existing_material.isChecked():
                        texture_type= texture_importer.detect_texture_type(
                            os.path.basename(file_path)
                        )

                        if not self.validate_texture_types([(file_path, texture_type)], node_type, False):
                            incompatible_textures.append(os.path.basename(file_path))
                            continue

                        new_texture_infos.append((file_path, texture_type))
                        new_texture_types.append(texture_type)

                    new_file_paths.append(file_path)

            # Affiche un seul avertissement pour les textures incomptabiles
            if incompatible_textures:
                self.create_message("incompatible_texture_type")

            # Vérification pour pas call la fonction si ya pas de nouvelles textures ajoutées
            if new_file_paths:

                cmds.undoInfo(openChunk=True)
                try:

                    # Gestion du remplacement de texture en LIVE UPDATE
                    if self.radio_button_use_existing_material.isChecked():

                        old_texture_infos = self.transmit_texture_infos()
                        textures_to_replace = []
                        final_texture_infos = []

                        # material_name, node_type = self.get_material_name_and_type()

                        # Sépare les texture a remplacer de celle a garder
                        for texture in old_texture_infos:
                            if texture[1] in new_texture_types and texture[1] != "Unknown":
                                textures_to_replace.append(texture)
                            else:
                                final_texture_infos.append(texture)

                        # Ajoute les nouvelles textures
                        final_texture_infos.extend(new_texture_infos)

                        # Check les conflits avant le remplacement
                        if not self.validate_texture_types(final_texture_infos, node_type):
                            return

                        # Message avec confirmation
                        if textures_to_replace:
                            if not self.create_message("replace_texture_confirmation"):
                                return

                            # retirer les anciennes textures du table
                            for file_path, texture_type in textures_to_replace:
                                self.remove_texture(file_path)

                    textures_are_valid = self.add_textures_in_table(new_file_paths)

                    # On remove les nouvelles textures si ya un conflit en mode Use Existing mat
                    if self.radio_button_use_existing_material.isChecked():
                        if not textures_are_valid:
                            for file_path in new_file_paths:
                                self.remove_texture(file_path, live_update=False)
                            return

                    # LIVE UPDATE
                    if self.radio_button_use_existing_material.isChecked():

                        # Création des files nodes des nouvelles textures
                        file_nodes = texture_importer.create_file_nodes(new_texture_infos)

                        # Connecte les textures au mat
                        material_creator.connect_textures(material_name, file_nodes)

                except Exception as error:
                    QMessageBox.warning(self, "Error", str(error))

                finally:
                    cmds.undoInfo(closeChunk=True)

    def add_textures_in_table(self, file_paths, texture_infos=None):
        """Ajoute les textures dans le tableau de textures sélectionnées."""

        self.texture_table_box.setVisible(True)
        self.browse_texture_button.setText("Add Textures")

        # Empêche l'ajout d'une texture déjà sélectionné
        for file_path in file_paths:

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

        textures_are_valid = self.display_texture_types(texture_infos)
        
        # Permet le layout responsive
        self.resize_window(self.texture_group_box)

        return textures_are_valid

    def remove_texture(self, file_path, live_update=True):
        """Supprime une texture ajoutée au tableau et du material si besoin."""

        # Récupère l'index de ma texture / row de celle-ci
        row = self.texture_paths.index(file_path)

        # LIVE UPDATE REMOVE TEXTURES

        # Récupère les infos de la texture avant de la remove
        if self.radio_button_use_existing_material.isChecked() and live_update:

            material_name = self.existing_material_box.currentText()
            texture_type = self.texture_table_box.cellWidget(row, 1).currentText()

            # CTRL Z
            cmds.undoInfo(openChunk=True)
            try:
                # Appelle la fonction pour déconnecter les textures supprimées
                material_creator.disconnect_texture(
                    material_name, 
                    file_path, 
                    texture_type
                )

            except Exception as error:
                QMessageBox.warning(self, "Error", str(error))

            finally:
                cmds.undoInfo(closeChunk=True)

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
            self.resize_window(self.texture_group_box)

    def display_texture_types(self, texture_infos=None):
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
            if texture_infos is not None:
                texture_type = texture_infos[row][1]
            else:
                texture_type = texture_importer.detect_texture_type(file_name)

            texture_type_box = NoScrollComboBox()

            # On ajoute les types de texture map disponible dans le texture_type_box 
            texture_type_box.addItems(
                ["Unknown"] + list(texture_importer.texture_types.keys())
            )

            # Détecte le texture type de la texture sélectionné
            texture_type_box.setCurrentText(texture_type)

            # LIVE UPDATE
            texture_type_box.textActivated.connect(self.update_texture_type)

            # Ajoute le QComboBox dans la deuxième colonne de la table
            self.texture_table_box.setCellWidget(row, 1, texture_type_box)

            # Si le type de texture détecté n'est pas connu (pas dans dict)
            # On appelle create_message avec le type de message unknown texture
            if texture_type == "Unknown":
                self.create_message("unknown_texture", file_name)

        # Récupère les types de textures sélectionnées
        texture_infos = self.transmit_texture_infos()

        # Vérifie aussi la comptabilité en mode Edit/Use existing material
        if self.radio_button_use_existing_material.isChecked():
            material_name, node_type = self.get_material_name_and_type()
            return self.validate_texture_types(texture_infos, node_type)

        # Utilise la fonction pour vérifier les possibles conflits
        return self.validate_texture_types(texture_infos)

    def update_texture_type(self, texture_type):
        """Met à jour le type de la texture en Live Update."""

        # Uniquement possible de faire cela en mode use/editing existing mat
        if self.radio_button_use_existing_material.isChecked():

            # Besoin de connaitre le material que je modifie
            material_name, node_type = self.get_material_name_and_type()

            # Récupère la combo box modifiée
            texture_type_box = self.sender()
            # Identifie la texture dont le type a changé
            for row, file_path in enumerate(self.texture_paths):
                if self.texture_table_box.cellWidget(row, 1) == texture_type_box:
                    modified_file_path = file_path
                    break

            # Récupère ses connexions actuelles de ce mat pour pouvoir les changer
            existing_file_node_names = material_creator.get_material_textures(material_name, True)

            # Récupère seulement les chemins et les types de textures
            old_texture_infos = []

            # type par defaut si pas de connection
            previous_texture_type = "Unknown"

            # Récupère l'ancien type de la texture modifier
            for file_node, file_path, old_texture_type in existing_file_node_names:
                old_texture_infos.append((file_path, old_texture_type))
            
                if file_path == modified_file_path:
                    previous_texture_type = old_texture_type

            # Récupère les infos actuelle du tableau 
            new_texture_infos = self.transmit_texture_infos()

            # Vérifie si une autre texture utilise déjà le nouveau type
            for file_path, existing_texture_type in new_texture_infos:
                if file_path != modified_file_path and existing_texture_type == texture_type:
                    if texture_type != "Unknown":
                        if self.create_message("replace_texture_confirmation"):
                            new_texture_infos.remove((file_path, existing_texture_type))
                            if self.validate_texture_types(new_texture_infos, node_type):
                                self.remove_texture(file_path, live_update=False)
                                break
                        texture_type_box.blockSignals(True)
                        texture_type_box.setCurrentText(previous_texture_type)
                        texture_type_box.blockSignals(False)
                        return


            # Checker pour des conflits danss les nouvelles texutres info
            if not self.validate_texture_types(new_texture_infos, node_type):
                texture_type_box.blockSignals(True)
                texture_type_box.setCurrentText(previous_texture_type)
                texture_type_box.blockSignals(False)
                return
                # # Puisqu'il y a un conflit on remet les textures actuellement connectées au mat
                # self.load_existing_material_textures(material_name)
                # return

            # Stock les textures à déco
            textures_to_disconnect = []

            # Stock les textures à connecter
            textures_to_connect = []

            # Comparer les deux variables pour trouver quelle texutre a changer de type
            for texture in old_texture_infos:
                if texture not in new_texture_infos:
                    textures_to_disconnect.append(texture)

            for texture in new_texture_infos:
                if texture not in old_texture_infos and texture[0] == modified_file_path:
                    textures_to_connect.append(texture)

            # CTRL Z
            cmds.undoInfo(openChunk=True)
            try :

                # Déconnecte les textures dont le type a changé
                for file_path, old_texture_type in textures_to_disconnect:
                    material_creator.disconnect_texture(
                        material_name, 
                        file_path,
                        old_texture_type
                    )

                # Stock les file nodes avec leur nouveau type qu'il faut reconnecter
                file_nodes_to_connect = []

                for file_path, new_texture_type in textures_to_connect:
                    for file_node, existing_file_path, old_texture_type in existing_file_node_names:
                        if file_path == existing_file_path:
                            # Met à jour les paramètre du file node
                            texture_importer.configure_file_node(file_node, new_texture_type)
                            file_nodes_to_connect.append((file_node, new_texture_type))
                            break

                    # Si aucun file node connecté n'a été trouvé
                    else:
                        file_nodes_to_connect.extend(
                            texture_importer.create_file_nodes([(file_path, new_texture_type)])
                        )

                # Reconnecte les textures selon leur nouveau type
                material_creator.connect_textures(material_name, file_nodes_to_connect)

            except Exception as error :
                QMessageBox.warning(self, "Error", str(error))

            finally:
                cmds.undoInfo(closeChunk=True)
                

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

    def load_existing_material_textures(self, material_name):
        """Charge les textures du matérial existant sélectionnés."""

        # Récupère les textures connectées au mat
        texture_infos = material_creator.get_material_textures(material_name)

        # Vide les anciennes données et les row afin qu'elles soient vide pour recevoir les textures du mat sélectionné
        self.texture_paths.clear()
        self.texture_file_names.clear()
        self.texture_table_box.setRowCount(0)

        # Récupère les paths des textures
        file_paths = []
        for texture in texture_infos:
            file_paths.append(texture[0])

        # Affiche les textures du mat
        if file_paths:
            self.add_textures_in_table(file_paths, texture_infos)

        else:
            self.texture_table_box.setVisible(False)
            self.browse_texture_button.setText("Browse Textures")

        # Permet le layout responsive
        self.resize_window(self.texture_group_box)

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

        # Temporaire
        self.create_material_button.setEnabled(not checked)

        # on doit update la liste des materials existants
        # Vérifie si on utilise un matérial qui existe
        if checked:
            # Update la liste lorsqu'on change de mode (existing mat or new mat)
            if isinstance(value, bool):
                # Stock les textures du mode Create New Material dans la liste
                self.new_material_texture_infos = self.transmit_texture_infos()

                self.update_existing_materials()

            # Récupère le matérial sélectionné dans exising mat
            material_name = self.existing_material_box.currentText()

            # Charge les textures du mat sélectionn.
            self.load_existing_material_textures(material_name)

            if material_name and material_creator.existing_material_name(material_name):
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

            # Restauration des textures stockées dans new_material_textures infos
            # quand on quitte le mode use existing mat

            # Vide les textures du mat existants
            self.texture_paths.clear()
            self.texture_file_names.clear()
            self.texture_table_box.setRowCount(0)

            # Récupère les path des texture stockées
            file_paths = []

            for texture in self.new_material_texture_infos:
                file_paths.append(texture[0])

            # Restaure les textures du nouveau mat
            if file_paths:
                self.add_textures_in_table(
                    file_paths,
                    self.new_material_texture_infos
                )

            else:
                self.texture_table_box.setVisible(False)
                self.browse_texture_button.setText("Browse Textures")

                # Permet le layout responsive
                self.resize_window(self.texture_group_box)


        # Permet le layout responsive
        self.resize_window(self.material_group_box)

    def update_existing_materials(self):
        """Met à jour la liste des matériaux existant dans Maya."""

        # Récupère les matériaux dans la scène avec la fonction get_existing_materials dans material_creator
        materials = material_creator.get_existing_materials()

        # Pour éviter que le chargement d'un mat existant se fasse plusieurs fois 
        # quand on actualise existing_material_box car on veut que update materials fields 
        # soit call quand on sélectionne un mat et non quand on rempli automatiquement un QComboBox
        # Bloque de facon temporaire les signaux
        self.existing_material_box.blockSignals(True)

        # Vide la liste pour pas avoir de double
        self.existing_material_box.clear()

        # Ajout les materiaux dans exisiting material box
        self.existing_material_box.addItems(materials)

        # Réactive les signaux
        self.existing_material_box.blockSignals(False)

    def transmit_material_infos(self):
        """Récupère et transmet les infos des matériaux."""

        # Récupère le mode de création du mat
        create_new_material_mode = self.radio_button_create_new_material.isChecked()

        # Récupère le type du mat
        material_type = self.material_type_box.currentText()

        # CREATE NEW MATERIAL
        if create_new_material_mode:

            # Récupère le nom enter dans material name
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
        else: 

            # Récupère le nom du material existant sélectionné dans le existing material box 
            material_name = self.existing_material_box.currentText()

            # Vérifie si le material existe encore dans Maya
            if not material_name or not material_creator.existing_material_name(material_name):
                self.create_message("invalid_material")
                return None

        return material_name, material_type, create_new_material_mode

    def create_message(self, message_type, unknown_texture_message = ""):

        # Dict des messages
        warning_messages = {
            "name_warning":(
                "WARNING",
                "Please add a name to your new material."
            ),

            "name_already_used":(
                "WARNING",
                "This material name is already used. Please chose another name."
            ),

            "unknown_texture":(
                "WARNING Unknown Texture",
                f"Could not detect the texture type for : {unknown_texture_message}"
            ),
            
            "invalid_material":(
                "WARNING Invalid Material",
                "Please select a valid existing material."
            ),

            "no_changes":(
                "No Changes Detected",
                "Please, in order to modified an already exisiting material, select textures."
            ),

            "roughness_glossiness_conflict":(
                "Texture Conflict",
                "Roughness and Glossiness maps can't be used together.\n"
                "Please, select only one of these textures."
            ),

            "opacity_transparency_conflict":(
                "Texture Conflict",
                "Opacity and Transparency maps can't be used together.\n"
                "Please, select only one of these textures."
            ),

            "multiple_packed_maps":(
                "Multiple Packed Maps Selected",
                "Only one Packed Map can be use at a time."
            ),

            "packed_map_conflict":(
                "Packed Maps Conflict",
                "The selected Packed Map contains channels that conflict with other selected textures.\n"
                "Please remove the conflicting textures before continuing."
            ),

            "duplicate_texture_type":(
                "Duplicate Texture Type",
                "More than one texture of the same type have been selected.\n"
                "Please select only one texture per texture type."
            ),

            "incompatible_texture_type":(
                "Incompatible Texture Type",
                "This texture type is not compatible with the selected material."
            )
        }

        # Messages warning
        if message_type in warning_messages:
            title, message = warning_messages[message_type]
            QMessageBox.warning(self, title, message)

        # Message d'information que l'opération est fini
        elif message_type == "done":
            QMessageBox.information(
                self,
                "Material Created",
                "Material created succesfully.\n"
                "To modify your material, switch to Edit Existing Material."
            )

        # Message avec une question et des boutons 
        # pour confirmer le remplacement de texture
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

    def validate_texture_types(self, texture_infos, node_type=None, show_message=True):
        """Vérifie les conflits entre les types de textures sélectionnées."""

        # Récupère les types de textures sélectionnées
        # texture[1] = type de texture et texture = file_path
        texture_types = []

        for texture in texture_infos:
            texture_types.append(texture[1])

        # Vérifie si un même type de texture est présent plus d'une fois avant de créer le mat
        for texture_type in texture_types:
            if texture_types.count(texture_type) > 1:
                self.create_message("duplicate_texture_type")
                return False

        # Vérifie si on a une roughness et une glossiness
        if "Opacity" in texture_types and "Transparency" in texture_types:
            self.create_message("opacity_transparency_conflict")
            return False
        
        # Vérifie si on a une roughness et une glossiness
        if "Roughness" in texture_types and "Glossiness" in texture_types:
            self.create_message("roughness_glossiness_conflict")
            return False

        # Pour éviter un conflit entre les packeds map et les autres textures
        # On récupère les ou la packed maps sélectionnées
        packed_maps = []
        for texture_type in texture_types :
            if texture_type in material_creator.packed_map_channels:
                packed_maps.append(texture_type)

        # Envoyer un message si plusieurs packed maps sont sélectionnées
        if len(packed_maps) > 1:
            self.create_message("multiple_packed_maps")
            return False

        # Vérifie si ya des conflits entre les packed maps et les textures individuelles
        for packed_map in packed_maps:
            for channel_texture_type in material_creator.packed_map_channels[packed_map]:
                if channel_texture_type in texture_types:
                    self.create_message("packed_map_conflict")
                    return False

        # Vérification supplémentaire pour la glossiness
        if packed_maps and "Glossiness" in texture_types:
            self.create_message("packed_map_conflict")
            return False
        
        # Vérification de la comptabilité des textures avec le material
        if node_type is not None:
            attributes = material_creator.material_attributes.get(node_type, {})

            for texture_type in texture_types:
                if texture_type in ["Unknown", "Ambient Occlusion", "Height"]:
                    continue

                if texture_type in material_creator.packed_map_channels:
                    continue

                if texture_type not in attributes:
                    if show_message:
                        self.create_message("incompatible_texture_type")
                    return False

        return True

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

        # Utilise la fonction pour vérifier les possibles conflits
        node_type = material_creator.material_types[material_type]
        if not self.validate_texture_types(texture_infos, node_type):
            return

        if not create_new_material:
            if material_creator.has_existing_connection(material_name, texture_infos):
                if not self.create_message("replace_texture_confirmation"):
                    return
        # CTRL Z
        cmds.undoInfo(openChunk=True)

        try:
        
            # Transmet les infos à texture_importer
            file_nodes = texture_importer.create_file_nodes(texture_infos)

            # Transmet les infos du ui à material_creator
            material = material_creator.create_material(material_name, material_type, create_new_material)

            # Transmet les infos de textures_importer à material_creator
            material_creator.connect_textures(material, file_nodes)

        except Exception as error:
            QMessageBox.warning(self, "Error", str(error))
            return

        finally:
            cmds.undoInfo(closeChunk=True)

        self.create_message("done")

        # Pour reset l'interface apres la création du mat
        self.new_material_texture_infos.clear()
        self.update_materials_fields(False)

    def refresh_after_undo_redo(self):
        """Actualise les textures après un Undo ou un Redo."""

        if self.radio_button_use_existing_material.isChecked():

            material_name = self.existing_material_box.currentText()

            # Update la liste des material existant
            self.update_existing_materials()

            # Restore la sélection si le mat existe encore
            if material_creator.existing_material_name(material_name):
                self.existing_material_box.blockSignals(True)
                self.existing_material_box.setCurrentText(material_name)
                self.existing_material_box.blockSignals(False)


            # Actualise les champs et le tableau UI
            self.update_materials_fields(
                self.existing_material_box.currentText()
            )

    def closeEvent(self, event):
        """Supprime les scriptsJobs à la fermeture de l'outil."""

        for job in [self.undo_job, self.redo_job]:
            if cmds.scriptJob(exists=job):
                cmds.scriptJob(kill=job)
        super().closeEvent(event)




