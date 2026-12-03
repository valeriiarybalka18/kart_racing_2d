# Jeu de course 2D (POO 2026)

Jeu de course 2D à deux joueurs en Python (pygame), vu de dessus, avec une physique de voiture
(adhérence, dérapage, frottements selon le terrain), des circuits, des objets à ramasser et
une course en plusieurs tours.

Projet de groupe : Valeriia Rybalka, Fares Remili, Yanis Boukerram

## Installation

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

## Contrôles

| Action | Joueur 1 | Joueur 2 |
|---|---|---|
| Accélérer / freiner | Flèche haut / bas | Z / S |
| Tourner | Flèches gauche / droite | A / D |
| Utiliser l'objet | Espace, Maj droite ou Ctrl droit | Maj gauche ou Ctrl gauche |
| Choisir la voiture (menu) | Flèches gauche / droite | A / D |

Menus : Entrée pour valider, Échap pour revenir, M pour couper la musique.

Les boîtes « ? » donnent un objet (champignon, étoile, banane, huile, bombe,
carapace verte ou bleue). Les cases boost orange donnent une accélération
temporaire.

## Architecture

Le projet suit le modèle **MVC** : le modèle ne dépend ni du clavier ni de l'affichage.

| Dossier / fichier | Rôle |
|---|---|
| `model/` | Logique du jeu : voiture (`car.py`), terrains (`terrain.py`), circuit (`circuit.py`, `road_tile.py`), état de la course (`game_model.py`), objets (`objet.py`), pièges et projectiles (`entites.py`), boîtes à objet (`boite_objet.py`) |
| `view/` | Affichage pygame (`game_view.py`) |
| `controller/` | Lecture du clavier et boucle de jeu (`input_handler.py`, `game_controller.py`) |
| `constants.py` | Constantes du jeu : physique, circuits, terrains, objets |

## Répartition des tâches

| Membre | Partie | Détail |
|---|---|---|
| Valeriia Rybalka | Physique de la voiture | Accélération, freinage, direction (modèle bicyclette), frottements selon le terrain, dérapage |
| Fares Remili  | Terrains, circuits et objets | Terrains et adhérence, circuits, murs et rebonds, objets, pièges, projectiles et boîtes à objet |
| Yanis Boukerram | Gestion de la course | Tours, checkpoints, classement, décompte, mode deux joueurs, entrées clavier des deux joueurs |

Travail commun : intégration des parties, menus, musique, tests, README.

## Utilisation des outils d'IA

1. Aide à la rédaction des docstrings et à la compréhension du sujet
2. Aide à la conception d'un layout plus avancé pour le circuit
3. Conception du design des voitures, autre que de simples rectangles de couleur
4. Aide pour trouver les bonnes formules pour la physique du véhicule
5. Création du design des objets
6. Création des textures visuelles pour les différents types de terrain, qui n'étaient au départ que des couleurs
7. Aide à l'activation de la musique
8. Création des boîtes à objet animées et affichage de leur contenu en haut à gauche de l'écran, dans un carré
9. Codage des collisions entre voitures