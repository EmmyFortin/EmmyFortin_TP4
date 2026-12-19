# Texture Importer & Material Creator

Module Maya développé en Python avec PySide6 permettant
d'automatiser l'imporation de textures ainsi que la création
et modification de matériaux dans Maya 2026.

L'outil permet d'accéler la création de matériaux
en automatisant la création, la configuration et la connexions
des textures dans l'hypershade de Maya.

## Installation

1. Télécharger le module depuis la branch `main` du repository.

2. Copier le fichier **`texture_importer_and_material_creator.mod`**
   et le dossier **`texture_importer_and_material_creator`**
   dans le dossier `modules` de Maya côte à côte :

   `C:\Users\<nom>\Documents\maya\modules`

   > Note : Si le dossier `modules` n'existe pas, crée-le.

3. Redémarrer Maya.

4. Dans le shelf Maya, un onglet nommé **TextureImporterAndMaterialCreator**
   est présent.

5. Cliquer sur l'icone de l'outil pour ouvrir l'interface.


## Utilisation

### Mode : Create New Material

Création d'un nouveau materiau :

1. Sélectionner le mode **Create New Material**.

2. Cliquer sur **Browse Textures** pour importer vos textures.

3. Vérifier les types des textures importées et
   modifier-les au besoin à l'aide de la spinbox qui affiche le type.

4. Sélectionner le type de materiau que vous souhaiter créer.

5. Entrer le nom que vous souhaiter donner au materiau.

6. Cliquer sur le bouton **Create New Material**.


### Mode : Edit Existing Material

Modification d'un materiau existant :

1. Sélectionner le mode **Edit Existing Material**.

2. Sélectionner un matériau existant.

3. Les textures déjà connectées dans le matériau sont automatiquement
   affichées dans le tableau.

4. Ajouter, retirer, remplacer ou modifier les textures et ou leur type.

Les modifications sont appliquées directement au matériau
dans Maya grâce au Live Update.


## Matériaux Compatibles 

- Arnold Standard Surface
- Standard Surface
- OpenPBR Surface
- Lambert


## Fonctionnalités 

- Imporation de plusieurs textures simultanément.
- Détection automatique des types de textures selon leur nom.
- Prise en charge des conventions de nommage Unreal Engine.
- Configuration automatique du Color Space et de l'Alpha is Luminance.
- Création et connexion automatique des nodes.
- Prise en charge des Packed Maps (ARM/ORM, ORD).
- Combinaison de l'Ambient Occlusion avec la Base Color.
- Conversion des Glossiness Maps en Roughness.
- Inversion automatique du canal vert des Normal Maps DirectX.
- Modification des matériaux en temps réel.
- Support du CTRL+Z et du CTRL+Y. 
- Validation des conflits et des textures incompatibles.

## Notes

- La compatibilité des types de textures varie selon le
  matériau sélectionné.
- L'inversion automatique du canal vert des Normal Maps
  DirectX est prévue pour le rendu Arnold.
- Les raccourcis CTRL+Z et CTRL+Y doivent être utilisés
  lorsque Maya possède le focus.
- Les nodes déconnectés sont conservés dans la scène.
  Pour les supprimer, utiliser l'option **Edit > Delete Unused Nodes**
  dans l'Hypershade.

## Développement

Développé par Emmy Fortin dans le cadre du cours
**NAND403 - Création et conception d'application en 3D**,
à l'automne 2026, du baccalauréat en création 3D pour le jeu vidéo,
concentration arts techniques, au NAD-UQAC.






