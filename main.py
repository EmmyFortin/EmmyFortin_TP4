import os
import sys
import importlib

# Ajoute le dossier des fichiers au path
# CONSTANTES
ABSOLUTE_FILE_PATH = os.path.abspath(__file__)
ABSOLUTE_FOLDER_PATH = os.path.dirname(ABSOLUTE_FILE_PATH)

if ABSOLUTE_FOLDER_PATH not in sys.path:
    sys.path.append(ABSOLUTE_FOLDER_PATH)

# Fichier style
# CONSTANTE
STYLE_PATH = os.path.join(ABSOLUTE_FOLDER_PATH, "style.qss")

import ui
import texture_importer
import material_creator

# Recharge les modules
importlib.reload(texture_importer)
importlib.reload(material_creator)
importlib.reload(ui)

def main():
    global material_tool_window

    try:
        material_tool_window.close()

    except Exception:
        pass

    material_tool_window = ui.TextureImporterMaterialCreator()
    
    with open(STYLE_PATH, "r", encoding="utf-8") as f:
        material_tool_window.setStyleSheet(f.read())
    material_tool_window.show()

main()


