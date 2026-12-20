import os
from .ui import TextureImporterMaterialCreator

# Ajoute le dossier des fichiers au path
# -------------------- CONSTANTES --------------------
ABSOLUTE_FILE_PATH = os.path.abspath(__file__)
ABSOLUTE_FOLDER_PATH = os.path.dirname(ABSOLUTE_FILE_PATH)

# Fichier style
STYLE_PATH = os.path.join(ABSOLUTE_FOLDER_PATH, "style.qss")

_ui_instance = None


def show():
    global _ui_instance

    if _ui_instance is not None:

        try:
            _ui_instance.close()

        except RuntimeError:
            pass

    _ui_instance = TextureImporterMaterialCreator()

    if os.path.isfile(STYLE_PATH):
        with open(STYLE_PATH, "r", encoding="utf-8") as f:
            _ui_instance.setStyleSheet(f.read())

    _ui_instance.show()