import os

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
    QTableWidgetItem,
)
from PySide6.QtCore import Qt
from maya import cmds
import maya.OpenMayaUI as omui
from shiboken6 import wrapInstance

from . import texture_importer
from . import material_creator

# -------------------- CONSTANTES --------------------
WINDOW_MIN_WIDTH = 450
FIELD_HEIGHT = 40
TABLE_MIN_HEIGHT = 150
TABLE_MAX_HEIGHT = 250
BROWSE_BUTTON_MIN_HEIGHT = 80
REMOVE_BUTTON_MIN_WIDTH = 26


# Window Always On Top
def maya_main_window():
    """Récupère la fenêtre principale de Maya comme de parent."""

    pointer = omui.MQtUtil.mainWindow()
    return wrapInstance(int(pointer), QWidget)


class NoScrollComboBox(QComboBox):
    """Empêche les changements de sélection
    avec la molette dans les QComboBox.
    """

    def wheelEvent(self, event):
        event.ignore()


class TextureImporterMaterialCreator(QWidget):

    def __init__(self):
        super().__init__(maya_main_window())
        self.setWindowFlags(Qt.Window)

        # Stocke les chemins complets et les noms des textures
        self.texture_paths = []
        self.texture_file_names = []

        # Stocke les textures du mode Create New Material
        self.new_material_texture_infos = []

        self.setWindowTitle("Texture Importer and Material Creator")
        self.setMinimumWidth(WINDOW_MIN_WIDTH)
        self.create_ui()
        self.adjustSize()

        # Actualise l'interface après un CTRL+Z / CTRL+Y
        self.undo_job = cmds.scriptJob(
            event=["Undo", self.refresh_after_undo_redo]
        )
        self.redo_job = cmds.scriptJob(
            event=["Redo", self.refresh_after_undo_redo]
        )

    def add_widgets_to_layout(self, layout, *widgets):
        """Ajoute plusieurs widgets à un même layout."""

        for widget in widgets:
            layout.addWidget(widget)

    def resize_window(self, group_box):
        """Adapte la taille de la fenêtre selon son contenu."""

        group_box.updateGeometry()
        self.main_layout.activate()
        self.resize(self.width(), self.main_layout.minimumSize().height())

    def get_material_name_and_type(self):
        """Récupère le nom et le type du matériau sélectionné."""

        material_name = self.existing_material_box.currentText()

        if not material_creator.existing_material_name(material_name):
            self.create_message("invalid_material")
            return None, None
        
        node_type = material_creator.get_material_type(material_name)

        return material_name, node_type

    def create_ui(self):
        """Crée et configure l'interface utilisateur de l'outil."""

        # Création du layout principal
        self.main_layout = QVBoxLayout(self)

        # Création des 3 sections de l'outil
        self.material_mode_group_box = QGroupBox("Material Mode")
        self.texture_group_box = QGroupBox("Texture Importer")
        self.material_group_box = QGroupBox("Material Creator")

        # Création des layouts des GroupBox
        self.material_mode_layout = QVBoxLayout()
        self.texture_group_layout = QVBoxLayout()
        self.material_group_layout = QVBoxLayout()

        # -------------------- MATERIAL MODE --------------------

        # Crée les QRadioButtons et active Create New Material
        self.radio_button_create_new_material = QRadioButton(
            "Create New Material"
        )
        self.radio_button_use_existing_material = QRadioButton(
            "Edit Existing Material"
        )
        self.radio_button_create_new_material.setChecked(True)

        self.add_widgets_to_layout(
            self.material_mode_layout,
            # Widgets
            self.radio_button_create_new_material,
            self.radio_button_use_existing_material,
        )

        # Ajoute les GroupBox dans les layouts
        self.material_mode_group_box.setLayout(self.material_mode_layout)
        self.texture_group_box.setLayout(self.texture_group_layout)
        self.material_group_box.setLayout(self.material_group_layout)

        # -------------------- TEXTURE IMPORTER --------------------

        # Bouton Browse Textures
        self.texture_files_label = QLabel("Select Texture Files")
        self.browse_texture_button = QPushButton("Browse Textures")
        self.browse_texture_button.setMinimumHeight(BROWSE_BUTTON_MIN_HEIGHT)
        self.browse_texture_button.setIcon(
            self.style().standardIcon(QStyle.SP_DirOpenIcon)
        )

        # Crée le QTableWidget pour afficher les textures sélectionnées
        self.texture_table_box = QTableWidget(columnCount=3)
        self.texture_table_box.setMinimumHeight(TABLE_MIN_HEIGHT)
        self.texture_table_box.setMaximumHeight(TABLE_MAX_HEIGHT)

        # Empêche la modification des cellules du tableau
        # afin de ne pas briser les chemins
        self.texture_table_box.setEditTriggers(QTableWidget.NoEditTriggers)

        # Définit les noms des colonnes
        self.texture_table_box.setHorizontalHeaderLabels(
            ["Texture Name", "Texture Map Type", ""]
        )

        # 2 colonnes de 50% de largeur - la largeur du bouton x
        self.texture_table_box.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )

        # Pour le bouton x
        self.texture_table_box.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.ResizeMode.ResizeToContents
        )

        # QTableWidget invisible par défaut
        self.texture_table_box.setVisible(False)

        self.browse_texture_button.clicked.connect(self.browse_textures)

        # Ajoute les widgets dans le Texture Group Layout
        self.add_widgets_to_layout(
            self.texture_group_layout,

            # Widgets
            self.texture_files_label,
            self.browse_texture_button,
            self.texture_table_box,
        )

        # -------------------- MATERIAL CREATOR --------------------

        # Liste des matériaux existants
        self.existing_material_box_label = QLabel("Select Existing Material")
        self.existing_material_box = NoScrollComboBox()
        self.existing_material_box.setFixedHeight(FIELD_HEIGHT)

        # Caché par défaut
        self.existing_material_box.setVisible(False)
        self.existing_material_box_label.setVisible(False)

        # Actualise les champs (changement de mode ou de matériau)
        self.radio_button_use_existing_material.toggled.connect(
            self.update_materials_fields
        )
        self.existing_material_box.currentTextChanged.connect(
            self.update_materials_fields
        )

        self.material_type_label = QLabel("Material Type")
        self.material_name_label = QLabel("Material Name")

        # QComboBox qui affiche les material Types
        self.material_type_box = NoScrollComboBox()
        self.material_type_box.setFixedHeight(FIELD_HEIGHT)

        # Ajoute la liste des matériaux qu'on peut créer
        self.material_type_box.addItems(material_creator.MATERIAL_TYPES.keys())

        # Champ du nom du matériau
        self.material_name_field = QLineEdit()
        self.material_name_field.setFixedHeight(FIELD_HEIGHT)

        # Ajoute les widgets dans le Material Group Layout
        self.add_widgets_to_layout(
            self.material_group_layout,

            # Widgets
            self.existing_material_box_label,
            self.existing_material_box,
            self.material_type_label,
            self.material_type_box,
            self.material_name_label,
            self.material_name_field,
        )

        # Création du bouton pour créer le matériau
        self.create_material_button = QPushButton("Create Material")
        self.create_material_button.clicked.connect(
            self.material_creation_process
        )

        # -------------------- MAIN LAYOUT --------------------

        self.add_widgets_to_layout(
            self.main_layout,
            # Widgets
            self.material_mode_group_box,
            self.texture_group_box,
            self.material_group_box,
            self.create_material_button,
        )

    def browse_textures(self):
        """Ouvre l'explorateur pour ajouter des textures."""

        files_to_browse, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Textures",
            "",
            "Image Files (*.png *.jpg *.jpeg *.tif *.tiff *.tga *.exr)",
        )

        if files_to_browse:
            edit_mode = self.radio_button_use_existing_material.isChecked()

            # Conserve uniquement les nouvelles textures valides
            new_file_paths = []
            new_texture_infos = []
            new_texture_types = []
            incompatible_textures = False

            if edit_mode:
                material_name, node_type = self.get_material_name_and_type()

                if material_name is None:
                    self.refresh_after_undo_redo()
                    return

            for file_path in files_to_browse:

                # Empêche l'ajout d'une texture déjà sélectionnée
                if file_path not in self.texture_paths:

                    # Valide la compatibilité des textures en Edit mode
                    if edit_mode:
                        texture_type = texture_importer.detect_texture_type(
                            os.path.basename(file_path)
                        )

                        if not self.validate_texture_types(
                            [(file_path, texture_type)], node_type, False
                        ):
                            incompatible_textures = True
                            continue

                        new_texture_infos.append((file_path, texture_type))
                        new_texture_types.append(texture_type)

                    new_file_paths.append(file_path)

            # Affiche un avertissement pour les textures incompatibles
            if incompatible_textures:
                self.create_message("incompatible_texture_type")

            # Continue seulement si de nouvelles textures sont ajoutées
            if new_file_paths:

                # CTRL+Z
                cmds.undoInfo(openChunk=True)
                try:
                    # Remplacement des textures en LIVE UPDATE
                    if edit_mode:

                        old_texture_infos = self.transmit_texture_infos()
                        textures_to_replace = []
                        final_texture_infos = []

                        # Sépare les textures à remplacer et à garder
                        for texture in old_texture_infos:
                            if (
                                texture[1] in new_texture_types
                                and texture[1] != "Unknown"
                            ):
                                textures_to_replace.append(texture)
                            else:
                                final_texture_infos.append(texture)

                        # Ajoute les nouvelles textures
                        final_texture_infos.extend(new_texture_infos)

                        # Vérifie les conflits avant le remplacement
                        if not self.validate_texture_types(
                            final_texture_infos, node_type
                        ):
                            return

                        # Message de confirmation
                        if textures_to_replace:
                            if not self.create_message(
                                "replace_texture_confirmation"
                            ):
                                return

                            for file_path, texture_type in textures_to_replace:
                                self.remove_texture(file_path)

                    textures_are_valid = self.add_textures_in_table(
                        new_file_paths
                    )

                    if edit_mode:
                        # Retire les nouvelles textures si un conflit
                        if not textures_are_valid:
                            for file_path in new_file_paths:
                                self.remove_texture(
                                    file_path, live_update=False
                                )
                            return

                        # LIVE UPDATE : Création et connexion des nouvelles textures
                        file_nodes = texture_importer.create_file_nodes(
                            new_texture_infos
                        )
                        material_creator.connect_textures(
                            material_name, file_nodes
                        )

                except Exception as error:
                    QMessageBox.warning(self, "Error", str(error))

                finally:
                    cmds.undoInfo(closeChunk=True)

    def add_textures_in_table(self, file_paths, texture_infos=None):
        """Ajoute les textures sélectionnées dans le tableau."""

        self.texture_table_box.setVisible(True)
        self.browse_texture_button.setText("Add Textures")

        # Empêche l'ajout d'une texture déjà sélectionnée
        for file_path in file_paths:

            file_name = os.path.basename(file_path)

            # Stocke les chemins et les noms des textures
            self.texture_paths.append(file_path)
            self.texture_file_names.append(file_name)

            # Ajoute une nouvelle rangée avec le nom de la texture
            row = self.texture_table_box.rowCount()
            self.texture_table_box.insertRow(row)

            self.texture_table_box.setItem(row, 0, QTableWidgetItem(file_name))

            # Création du bouton x pour retirer des textures
            remove_texture_button = QPushButton("x")
            remove_texture_button.setObjectName("removeTextureButton")
            remove_texture_button.setMinimumWidth(REMOVE_BUTTON_MIN_WIDTH)

            # Associe le bouton au chemin de sa texture
            remove_texture_button.clicked.connect(
                lambda checked=False, path=file_path: self.remove_texture(path)
            )

            self.texture_table_box.setCellWidget(row, 2, remove_texture_button)

        textures_are_valid = self.display_texture_types(texture_infos)

        # Permet le layout responsive
        self.resize_window(self.texture_group_box)

        return textures_are_valid

    def clear_texture_table(self):
        """Vide le QTableWidget et les listes de textures."""

        self.texture_paths.clear()
        self.texture_file_names.clear()
        self.texture_table_box.setRowCount(0)

    def remove_texture(self, file_path, live_update=True):
        """Retire une texture du tableau et du matériau si besoin."""

        # Récupère l'index de la texture dans les listes et le tableau
        row = self.texture_paths.index(file_path)

        # LIVE UPDATE : déconnecte la texture du matériau existant
        if self.radio_button_use_existing_material.isChecked() and live_update:

            material_name, node_type  = self.get_material_name_and_type()
            if material_name is None:
                self.refresh_after_undo_redo()
                return
            
            texture_type = self.texture_table_box.cellWidget(
                row, 1
            ).currentText()

            # CTRL+Z
            cmds.undoInfo(openChunk=True)
            try:
                material_creator.disconnect_texture(
                    material_name, file_path, texture_type
                )

            except Exception as error:
                QMessageBox.warning(self, "Error", str(error))
                return

            finally:
                cmds.undoInfo(closeChunk=True)

        # Retire la texture des listes et du tableau
        self.texture_paths.pop(row)
        self.texture_file_names.pop(row)
        self.texture_table_box.removeRow(row)

        # Remet le texte de base du bouton pour browse
        if not self.texture_paths:
            self.texture_table_box.setVisible(False)
            self.browse_texture_button.setText("Browse Textures")
            self.resize_window(self.texture_group_box)

    def display_texture_types(self, texture_infos=None):
        """Détecte et affiche les types de textures sélectionnées."""

        # Pour chaque texture sélectionnée
        for row, file_name in enumerate(self.texture_file_names):

            # Conserve les ComboxBox et les types
            # déjà sélectionnés pour ne rien écraser
            existing_combo_box = self.texture_table_box.cellWidget(row, 1)

            if existing_combo_box:
                continue

            # Récupère le type de texture existant
            # ou le détecte automatiquement
            if texture_infos is not None:
                texture_type = texture_infos[row][1]
            else:
                texture_type = texture_importer.detect_texture_type(file_name)

            texture_type_box = NoScrollComboBox()

            # Ajoute les types de textures disponibles dans le ComboBox
            texture_type_box.addItems(
                ["Unknown"] + list(texture_importer.TEXTURE_TYPES.keys())
            )

            texture_type_box.setCurrentText(texture_type)

            # LIVE UPDATE : modification manuelle du type de texture
            texture_type_box.textActivated.connect(self.update_texture_type)

            # Ajoute le QComboBox dans la deuxième colonne
            self.texture_table_box.setCellWidget(row, 1, texture_type_box)

            # Affiche un messgae si le type de texture est inconnu
            if texture_type == "Unknown":
                self.create_message("unknown_texture", file_name)

        texture_infos = self.transmit_texture_infos()

        # Vérifie la comptabilité du matériau en mode Edit
        if self.radio_button_use_existing_material.isChecked():
            material_name, node_type = self.get_material_name_and_type()

            if material_name is None:
                return False
            
            return self.validate_texture_types(texture_infos, node_type)

        return self.validate_texture_types(texture_infos)

    def update_texture_type(self, texture_type):
        """Met à jour le type de texture en Live Update."""

        # Live Update fonctionne uniquement en Edit Existing Material
        if self.radio_button_use_existing_material.isChecked():

            # Identifie le matériau que je modifie
            material_name, node_type = self.get_material_name_and_type()

            if material_name is None:
                self.refresh_after_undo_redo()
                return

            # Identifie le ComboBox modifié et la texture correspondante
            texture_type_box = self.sender()

            for row, file_path in enumerate(self.texture_paths):
                if (
                    self.texture_table_box.cellWidget(row, 1)
                    == texture_type_box
                ):
                    modified_file_path = file_path
                    break

            # Récupère les textures actuellement connectées au matériau
            existing_file_node_names = material_creator.get_material_textures(
                material_name, True
            )

            # Stocke seulement les chemins et les types de textures
            old_texture_infos = []

            # Type par defaut si pas de connection
            previous_texture_type = "Unknown"

            # Récupère les anciennes informations de la texture modifiée
            for (file_node, file_path, old_texture_type
            ) in existing_file_node_names:
                old_texture_infos.append((file_path, old_texture_type))

                if file_path == modified_file_path:
                    previous_texture_type = old_texture_type

            # Récupère les informations actuelles du tableau
            new_texture_infos = self.transmit_texture_infos()

            # Vérifie si une autre texture utilise déjà le nouveau type
            for file_path, existing_texture_type in new_texture_infos:
                if (
                    file_path != modified_file_path
                    and existing_texture_type == texture_type
                    and texture_type != "Unknown"
                ):
                    if self.create_message("replace_texture_confirmation"):
                        new_texture_infos.remove(
                            (file_path, existing_texture_type)
                        )

                        if self.validate_texture_types(
                            new_texture_infos, node_type
                        ):
                            self.remove_texture(file_path, live_update=False)
                            break

                    # Remet le type précédent
                    # si le remplacement est annulé ou non valide
                    texture_type_box.setCurrentText(previous_texture_type)
                    return

            # Remet le type précédent en cas de conflits
            if not self.validate_texture_types(new_texture_infos, node_type):
                texture_type_box.setCurrentText(previous_texture_type)
                return

            # Stocke les textures à déconnecter et à connecter
            textures_to_disconnect = []
            textures_to_connect = []

            # Compare les anciennes et les nouvelles informations
            # pour identifer les modifications
            for texture in old_texture_infos:
                if texture not in new_texture_infos:
                    textures_to_disconnect.append(texture)

            for texture in new_texture_infos:
                if (
                    texture not in old_texture_infos
                    and texture[0] == modified_file_path
                ):
                    textures_to_connect.append(texture)

            # CTRL+Z
            cmds.undoInfo(openChunk=True)
            try:
                # Déconnecte les textures dont le type a changé
                for file_path, old_texture_type in textures_to_disconnect:
                    material_creator.disconnect_texture(
                        material_name, file_path, old_texture_type
                    )

                # Stocke les file nodes avec leur nouveau type
                file_nodes_to_connect = []

                for file_path, new_texture_type in textures_to_connect:
                    for (
                        file_node,
                        existing_file_path,
                        old_texture_type,
                    ) in existing_file_node_names:
                        if file_path == existing_file_path:
                            # Met à jour les paramètre du file node
                            texture_importer.configure_file_node(
                                file_node, new_texture_type
                            )
                            file_nodes_to_connect.append(
                                (file_node, new_texture_type)
                            )
                            break

                    # Si aucun node existant trouvé on crée un file node
                    else:
                        file_nodes_to_connect.extend(
                            texture_importer.create_file_nodes(
                                [(file_path, new_texture_type)]
                            )
                        )

                # Reconnecte les textures selon leur nouveau type
                material_creator.connect_textures(
                    material_name, file_nodes_to_connect
                )

            except Exception as error:
                QMessageBox.warning(self, "Error", str(error))

            finally:
                cmds.undoInfo(closeChunk=True)

    def transmit_texture_infos(self):
        """Récupère les chemins et les types
        des textures sélectionnées.
        """

        # Stocke les infos des textures
        texture_infos = []

        # Récupère le type de texture sélectionné dans chaque ComboBox
        for row, file_path in enumerate(self.texture_paths):
            texture_type_box = self.texture_table_box.cellWidget(row, 1)
            texture_type = texture_type_box.currentText()

            texture_infos.append((file_path, texture_type))

        return texture_infos

    def load_existing_material_textures(self, material_name):
        """Charge les textures du matériau existant sélectionné."""

        # Récupère les textures connectées au matériau
        texture_infos = material_creator.get_material_textures(material_name)

        self.clear_texture_table()

        # Récupère les chemins des textures
        file_paths = []

        for texture in texture_infos:
            file_paths.append(texture[0])

        # Affiche les textures existantes avec leurs types
        if file_paths:
            self.add_textures_in_table(file_paths, texture_infos)

        else:
            self.texture_table_box.setVisible(False)
            self.browse_texture_button.setText("Browse Textures")

            self.resize_window(self.texture_group_box)

    def update_materials_fields(self, value):
        """Met à jour les champs selon le mode choisi."""

        # Récupère l'état actuel du radio button
        checked = self.radio_button_use_existing_material.isChecked()

        # Affiche la liste des matériaux existant en mode Edit
        self.existing_material_box.setVisible(checked)
        self.existing_material_box_label.setVisible(checked)

        # Désactive les champs de création en mode Edit
        self.material_name_field.setEnabled(not checked)
        self.material_type_box.setEnabled(not checked)
        self.create_material_button.setEnabled(not checked)

        # EDIT EXISTING MATERIAL
        if checked:

            # Actualise la liste seulement quand on change de mode
            if isinstance(value, bool):

                # Stocke les textures du mode Create New Material
                self.new_material_texture_infos = self.transmit_texture_infos()
                self.update_existing_materials()

            # Récupère le nom et charge les textures
            # du matériau sélectionné
            material_name = self.existing_material_box.currentText()
            self.load_existing_material_textures(material_name)

            if (
                material_name
                and material_creator.existing_material_name(material_name)
            ):

                # Récupère le type et affiche son nom
                material_type = material_creator.get_material_type(
                    material_name
                )
                self.material_name_field.setText(material_name)

                # Affiche le type du matériau dans le ComboBox
                for (
                    display_name,
                    maya_material_type,
                ) in material_creator.MATERIAL_TYPES.items():
                    if maya_material_type == material_type:
                        self.material_type_box.setCurrentText(display_name)
                        break
                else:
                    self.material_type_box.setCurrentIndex(-1)

        # CREATE NEW MATERIAL
        else:
            # Remet les valeurs par défaut des champs
            self.material_name_field.clear()
            self.material_type_box.setCurrentIndex(0)
            self.clear_texture_table()

            # Récupère les chemins des texture stockées
            file_paths = []

            for texture in self.new_material_texture_infos:
                file_paths.append(texture[0])

            # Restaure les textures du mode Create New Material
            if file_paths:
                self.add_textures_in_table(
                    file_paths, self.new_material_texture_infos
                )

            else:
                self.texture_table_box.setVisible(False)
                self.browse_texture_button.setText("Browse Textures")
                self.resize_window(self.texture_group_box)

        self.resize_window(self.material_group_box)

    def update_existing_materials(self):
        """Met à jour la liste des matériaux existants dans Maya."""

        # Récupère les matériaux dans la scène
        materials = material_creator.get_existing_materials()

        # Pour éviter plusieurs chargement d'un matériau existant
        # lorsque la ComboBox s'actualise automatiquement
        # Bloque de facon temporaire les signaux
        self.existing_material_box.blockSignals(True)

        # Vide la liste pour pas avoir de double
        self.existing_material_box.clear()

        # Ajoute les matériaux dans exisiting material box
        self.existing_material_box.addItems(materials)

        # Réactive les signaux
        self.existing_material_box.blockSignals(False)

    def transmit_material_infos(self):
        """Récupère et transmet les informations du nouveau matériau."""

        # Récupère le type et le nom du matériau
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

        return material_name, material_type

    def create_message(self, message_type, unknown_texture_message=""):
        """Affiche un message d'avertissement,
        d'information ou de confirmation.
        """

        # Dictionnaire des messages d'avertissement
        warning_messages = {
            "name_warning": (
                "WARNING", "Please add a name to your new material."
            ),
            "name_already_used": (
                "WARNING",
                "This material name is already used. "
                "Please choose another name.",
            ),
            "unknown_texture": (
                "WARNING Unknown Texture",
                f"Could not detect the texture type for : "
                f"{unknown_texture_message}",
            ),
            "roughness_glossiness_conflict": (
                "Texture Conflict",
                "Roughness and Glossiness maps can't be used together.\n"
                "Please, select only one of these textures.",
            ),
            "opacity_transparency_conflict": (
                "Texture Conflict",
                "Opacity and Transparency maps can't be used together.\n"
                "Please, select only one of these textures.",
            ),
            "multiple_packed_maps": (
                "Multiple Packed Maps Selected",
                "Only one Packed Map can be use at a time.",
            ),
            "packed_map_conflict": (
                "Packed Maps Conflict",
                "The selected Packed Map contains channels that "
                "conflict with other selected textures.\n"
                "Please remove the conflicting textures before continuing.",
            ),
            "duplicate_texture_type": (
                "Duplicate Texture Type",
                "More than one texture of the same type have been selected.\n"
                "Please select only one texture per texture type.",
            ),
            "incompatible_texture_type": (
                "Incompatible Texture Type",
                "This texture type is not compatible "
                "with the selected material.",
            ),
            "invalid_material" : (
                "Invalid Material",
                "The selected material no longer exists."
            ),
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
                "To modify your material, switch to Edit Existing Material.",
            )

        # Message avec une question et des boutons
        # pour confirmer le remplacement de texture
        elif message_type == "replace_texture_confirmation":
            answer = QMessageBox.question(
                self,
                "Existing Texture Connections",
                "Some texture attributes are already connected."
                "Do you want to replace the exisiting connections ?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )

            return answer == QMessageBox.StandardButton.Yes

    def validate_texture_types(
            self, texture_infos, node_type=None, show_message=True
        ):
        """Vérifie les conflits et la compatibilité
        des types de textures sélectionnés.
        """

        # Récupère les types de textures sélectionnées
        texture_types = []

        for file_path, texture_type in texture_infos:
            texture_types.append(texture_type)

        # Vérifie s'il y a des types de textures en double
        for texture_type in texture_types:
            if texture_types.count(texture_type) > 1:
                self.create_message("duplicate_texture_type")
                return False

        # Vérifie le conflit entre Opacity et Transparency
        if "Opacity" in texture_types and "Transparency" in texture_types:
            self.create_message("opacity_transparency_conflict")
            return False

        # Vérifie le conflit entre Glossiness et Roughness
        if "Roughness" in texture_types and "Glossiness" in texture_types:
            self.create_message("roughness_glossiness_conflict")
            return False

        # Récupère les Packed Maps sélectionnées
        packed_maps = []
        for texture_type in texture_types:
            if texture_type in material_creator.PACKED_MAP_CHANNELS:
                packed_maps.append(texture_type)

        # Message si plusieurs Packed Maps sont sélectionnées
        if len(packed_maps) > 1:
            self.create_message("multiple_packed_maps")
            return False

        # Vérifie les conflits entre les Packed Maps
        # et les textures individuelles
        for packed_map in packed_maps:
            for channel_texture_type in material_creator.PACKED_MAP_CHANNELS[
                packed_map
            ]:
                if channel_texture_type in texture_types:
                    self.create_message("packed_map_conflict")
                    return False

        # Vérifie le conflit entre
        # la Roughness des Packed Maps et la Glossiness
        if packed_maps and "Glossiness" in texture_types:
            self.create_message("packed_map_conflict")
            return False

        # Vérifie la comptabilité des textures avec le matériau
        if node_type is not None:
            attributes = material_creator.MATERIAL_ATTRIBUTES.get(
                node_type, {}
            )

            for texture_type in texture_types:

                # Ignore les types traités séparément des connexions directes
                if (
                    texture_type in ["Unknown", "Ambient Occlusion", "Height"]
                    or texture_type in material_creator.PACKED_MAP_CHANNELS
                ):
                    continue

                if texture_type not in attributes:
                    if show_message:
                        self.create_message("incompatible_texture_type")
                    return False

        return True

    def material_creation_process(self):
        """Récupère les informations et crée le matériau."""

        # Récupère les informations des textures et du matériau
        texture_infos = self.transmit_texture_infos()
        material_infos = self.transmit_material_infos()

        # Arrête la fonction si les informations sont pas valides
        if material_infos is None:
            return

        # Décompose material infos (tuple) pour avoir les 2 infos
        material_name, material_type = material_infos

        # Vérifie les conflits et la compatiblité avant la création
        node_type = material_creator.MATERIAL_TYPES[material_type]
        if not self.validate_texture_types(texture_infos, node_type):
            return

        # CTRL+Z
        cmds.undoInfo(openChunk=True)

        try:

            # Crée les file nodes et le matériau
            # Transmet les informations à texture_importer
            file_nodes = texture_importer.create_file_nodes(texture_infos)
            material = material_creator.create_material(
                material_name, material_type
            )

            # Connecte les textures au matériau
            material_creator.connect_textures(material, file_nodes)

        except Exception as error:
            QMessageBox.warning(self, "Error", str(error))
            return

        finally:
            cmds.undoInfo(closeChunk=True)

        self.create_message("done")

        # Reset l'interface après la création du matériau
        self.new_material_texture_infos.clear()
        self.update_materials_fields(False)

    def refresh_after_undo_redo(self):
        """Actualise l'interface après un Undo ou un Redo."""

        if self.radio_button_use_existing_material.isChecked():

            material_name = self.existing_material_box.currentText()

            # Actualise la liste des matériaux existants
            self.update_existing_materials()

            # Restaure la sélection si le matériau existe encore
            if material_creator.existing_material_name(material_name):
                self.existing_material_box.blockSignals(True)
                self.existing_material_box.setCurrentText(material_name)
                self.existing_material_box.blockSignals(False)

            # Actualise les champs et le tableau du UI
            self.update_materials_fields(
                self.existing_material_box.currentText()
            )

    def closeEvent(self, event):
        """Supprime les scriptsJobs à la fermeture de l'outil."""

        for job in [self.undo_job, self.redo_job]:
            if cmds.scriptJob(exists=job):
                cmds.scriptJob(kill=job)

        super().closeEvent(event)
