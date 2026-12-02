import math
import pygame
from constants import (
    WINDOW_WIDTH, WINDOW_HEIGHT, TILE_SIZE,
    COLOR_BG, COLOR_TEXT, COLOR_ACCENT, COLOR_PANEL, COLOR_PANEL_BORDER,
    GameState, CIRCUITS, CARS, TOTAL_LAPS, SHOW_CHECKPOINTS,
    CAR_WIDTH, FLOOR_TYPE, FLOOR_COLOR, DIFFICULTY_COLORS, CAR_STAT_RANGES, CAR_STAT_LABELS, OBJET_POIDS
)
from model.game_model import GameModel
from model.car_sprites import car_sprite
from view.objets_sprites import dessiner_icone, dessiner_boite, dessiner_entite, est_au_sol, arc_en_ciel


class GameView:
    """Vue : dessine l'état du modèle avec pygame, sans le modifier."""
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.font = pygame.font.SysFont("Arial", 24)
        self.big_font = pygame.font.SysFont("Arial", 120)
        self.small_font = pygame.font.SysFont("Arial", 18)
        self._minimaps = {}

    def draw(self, model: GameModel) -> None:
        self.screen.fill(COLOR_BG)
        if model.state == GameState.MENU:
            self._draw_menu(model)
        elif model.state == GameState.MODE_SELECT:
            self._draw_mode_select(model)
        elif model.state == GameState.CAR_SELECT:
            self._draw_car_select(model)
        elif model.state == GameState.CIRCUIT_SELECT:
            self._draw_circuit_select(model)
        elif model.state in (GameState.RACING, GameState.FINISHED):
            self._draw_racing(model)
        pygame.display.flip()

    def _draw_circuit_select(self, model: GameModel) -> None:
        cx = WINDOW_WIDTH // 2

        title_surf = self.font.render(
            "Selection du circuit", True, COLOR_ACCENT)
        self.screen.blit(title_surf, title_surf.get_rect(center=(cx, 160)))

        for i, circuit in enumerate(CIRCUITS):
            y = 320 + i * 80
            selected = (i == model.selected_circuit)
            rect = pygame.Rect(cx - 140, y - 25, 280, 50)
            pygame.draw.rect(self.screen, COLOR_PANEL, rect, border_radius=8)
            border_color = COLOR_ACCENT if selected else COLOR_PANEL_BORDER
            border_width = 4 if selected else 2
            pygame.draw.rect(self.screen, border_color,
                             rect, border_width, border_radius=8)
            text_color = COLOR_ACCENT if selected else COLOR_TEXT
            text_surf = self.font.render(circuit["name"], True, text_color)
            self.screen.blit(text_surf, text_surf.get_rect(center=rect.center))
            self._draw_difficulte(circuit, rect)

        self._draw_circuit_preview(model)

    def _draw_mode_select(self, model: GameModel) -> None:
        """Choix du nombre de joueurs (haut/bas pour changer, Entrée pour valider)."""
        cx = WINDOW_WIDTH // 2
        title_surf = self.font.render("Nombre de joueurs", True, COLOR_ACCENT)
        self.screen.blit(title_surf, title_surf.get_rect(center=(cx, 160)))

        labels = ["1 JOUEUR", "2 JOUEURS"]
        for i, label in enumerate(labels):
            y = 320 + i * 80
            selected = (i + 1 == model.nb_players)
            rect = pygame.Rect(cx - 140, y - 25, 280, 50)
            pygame.draw.rect(self.screen, COLOR_PANEL, rect, border_radius=8)
            pygame.draw.rect(self.screen,
                             COLOR_ACCENT if selected else COLOR_PANEL_BORDER,
                             rect, 4 if selected else 2, border_radius=8)
            text_surf = self.font.render(
                label, True, COLOR_ACCENT if selected else COLOR_TEXT)
            self.screen.blit(text_surf, text_surf.get_rect(center=rect.center))

    def _draw_car_select(self, model: GameModel) -> None:
        """Choix des voitures : un panneau par joueur."""
        cx = WINDOW_WIDTH // 2
        title_surf = self.font.render("Choix de la voiture", True, COLOR_ACCENT)
        self.screen.blit(title_surf, title_surf.get_rect(center=(cx, 100)))

        if model.nb_players == 1:
            centers = [cx]
        else:
            centers = [3 * WINDOW_WIDTH // 4, WINDOW_WIDTH // 4]
        controls = ["< >  (fleches)", "Q  D"]

        for player in range(model.nb_players):
            px = centers[player]
            car = CARS[model.player_cars[player]]

            # Panneau
            panel = pygame.Rect(px - 150, 200, 300, 560)
            pygame.draw.rect(self.screen, COLOR_PANEL, panel, border_radius=8)
            pygame.draw.rect(self.screen, COLOR_ACCENT, panel, 3, border_radius=8)

            # Titre du joueur
            label = self.font.render(f"Joueur {player + 1}", True, COLOR_ACCENT)
            self.screen.blit(label, label.get_rect(center=(px, 235)))

            # Aperçu de la voiture (dessin du modèle)
            preview = car_sprite(car, 2)
            self.screen.blit(preview, preview.get_rect(center=(px, 340)))

            # Flèches
            left = self.font.render("<", True, COLOR_TEXT)
            right = self.font.render(">", True, COLOR_TEXT)
            self.screen.blit(left, left.get_rect(center=(px - 110, 340)))
            self.screen.blit(right, right.get_rect(center=(px + 110, 340)))

            # Nom de la voiture
            name = self.font.render(car["name"], True, COLOR_TEXT)
            self.screen.blit(name, name.get_rect(center=(px, 420)))
            self._draw_car_stats(car, px)

            # Rappel des touches
            hint = self.font.render(controls[player], True, COLOR_PANEL_BORDER)
            self.screen.blit(hint, hint.get_rect(center=(px, 700)))
            objet = self.small_font.render(["Objet : Espace", "Objet : Maj gauche"][player], True, COLOR_PANEL_BORDER)
            self.screen.blit(objet, objet.get_rect(center=(px, 735)))

        enter = self.font.render("Entree : continuer   Echap : retour",
                                 True, COLOR_TEXT)
        self.screen.blit(enter, enter.get_rect(center=(cx, WINDOW_HEIGHT - 60)))

    def _draw_menu(self, model: GameModel) -> None:
        """Dessine le menu principal (titre et boutons)."""
        cx = WINDOW_WIDTH // 2

        title_surf = self.font.render(
            "Jeu de course 2D", True, COLOR_ACCENT)
        self.screen.blit(title_surf, title_surf.get_rect(center=(cx, 160)))

        options = [("JOUER (Enter)", GameState.RACING),
                   ("QUITTER (Escape)", None)]
        for i, (label, _) in enumerate(options):
            y = 320 + i * 80
            rect = pygame.Rect(cx - 140, y - 25, 280, 50)
            pygame.draw.rect(self.screen, COLOR_PANEL, rect, border_radius=8)
            pygame.draw.rect(self.screen, COLOR_PANEL_BORDER,
                             rect, 2, border_radius=8)
            text_surf = self.font.render(
                label, True, COLOR_ACCENT if i == 0 else COLOR_TEXT)
            self.screen.blit(text_surf, text_surf.get_rect(center=rect.center))

    def _draw_racing(self, model: GameModel) -> None:
        """Dessine le circuit, les voitures, le HUD, le décompte et le vainqueur."""
        if model.circuit is None:
            return

        for row_idx, row in enumerate(model.circuit.grid):
            for col_idx, tile in enumerate(row):
                sprite = tile.get_sprite(TILE_SIZE)
                self.screen.blit(
                    sprite, (col_idx * TILE_SIZE, row_idx * TILE_SIZE))

        if SHOW_CHECKPOINTS:
            self._draw_checkpoints(model)

        self._draw_objets(model, au_sol=True)

        for car in model.cars:
            self._draw_effets(car)
            surf, rect = car.get_rotated_sprite()
            self.screen.blit(surf, rect)

        self._draw_objets(model, au_sol=False)

        self._draw_hud(model)
        self._draw_hud_objets(model)

        if model.countdown > 0:
            self._draw_center_text(str(math.ceil(model.countdown)), self.big_font)

        if model.state == GameState.FINISHED:
            self._draw_finish(model)

    def _draw_checkpoints(self, model: GameModel) -> None:
        """Checkpoints en pointillés discrets, plots aux extrémités.

        La ligne d'arrivée (n°0) est déjà peinte sur le circuit, on ne la
        redessine pas. Le prochain checkpoint d'un joueur prend sa couleur.
        """
        overlay = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        for i, (p1, p2) in enumerate(model.checkpoints):
            if i == 0:
                continue
            color = (255, 255, 255, 90)
            for car in model.cars:
                if car.next_checkpoint == i:
                    color = (*car.color, 200)
            seg = p2 - p1
            length = seg.length()
            step = seg / length
            dash, gap = 8, 6
            d = 0.0
            while d < length:
                a = p1 + step * d
                b = p1 + step * min(d + dash, length)
                pygame.draw.line(overlay, color, a, b, 3)
                d += dash + gap
            for p in (p1, p2):
                pygame.draw.circle(overlay, color, p, 5)
                pygame.draw.circle(overlay, (20, 20, 20, 200), p, 5, 1)
        self.screen.blit(overlay, (0, 0))

    def _draw_finish(self, model: GameModel) -> None:
        """Panneau de fin : vainqueur, classement et temps."""
        shade = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 150))
        self.screen.blit(shade, (0, 0))

        cx, cy = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2
        n = len(model.cars)
        panel = pygame.Rect(0, 0, 560, 230 + 50 * n)
        panel.center = (cx, cy)
        pygame.draw.rect(self.screen, COLOR_PANEL, panel, border_radius=16)
        pygame.draw.rect(self.screen, COLOR_ACCENT, panel, 3, border_radius=16)

        winner_car = model.cars[model.winner]
        title = "Course terminee !" if n == 1 else f"Joueur {model.winner + 1} gagne !"
        title_font = pygame.font.SysFont("Arial", 56, bold=True)
        surf = title_font.render(title, True, winner_car.color if n > 1 else COLOR_ACCENT)
        self.screen.blit(surf, surf.get_rect(center=(cx, panel.top + 60)))

        minutes, seconds = divmod(model.race_time, 60)
        time_surf = self.font.render(f"Temps : {int(minutes)}:{seconds:05.2f}",
                                     True, COLOR_TEXT)
        self.screen.blit(time_surf, time_surf.get_rect(center=(cx, panel.top + 120)))

        # Classement : vainqueur d'abord, puis par tours et checkpoints
        def progress(i):
            car = model.cars[i]
            cp = (car.next_checkpoint - 1) % len(model.checkpoints)
            return (i == model.winner, car.laps_done, cp)
        ranking = sorted(range(n), key=progress, reverse=True)
        for rank, i in enumerate(ranking):
            car = model.cars[i]
            y = panel.top + 175 + rank * 50
            pygame.draw.rect(self.screen, car.color,
                             pygame.Rect(panel.left + 70, y - 12, 40, 24), border_radius=6)
            laps = min(car.laps_done, TOTAL_LAPS)
            line = f"{rank + 1}.  Joueur {i + 1}   -   {laps}/{TOTAL_LAPS} tours"
            surf = self.font.render(line, True, COLOR_ACCENT if rank == 0 else COLOR_TEXT)
            self.screen.blit(surf, surf.get_rect(midleft=(panel.left + 130, y)))

        hint = self.font.render("Entree : retour au menu", True, (170, 170, 190))
        self.screen.blit(hint, hint.get_rect(center=(cx, panel.bottom - 35)))

    def _draw_hud(self, model: GameModel) -> None:
        """Affiche le tour de chaque joueur en haut à gauche."""
        for i, car in enumerate(model.cars):
            tour = min(car.laps_done + 1, TOTAL_LAPS)
            text = f"J{i + 1} : Tour {tour}/{TOTAL_LAPS}"
            surf = self.font.render(text, True, COLOR_TEXT)
            self.screen.blit(surf, (20, 20 + i * 30))

    def _draw_center_text(self, text: str, font: pygame.font.Font) -> None:
        """Écrit un texte au centre de l'écran."""
        surf = font.render(text, True, COLOR_ACCENT)
        self.screen.blit(surf, surf.get_rect(
            center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2)))

    # --- Sélection du circuit (ajouts) ---
    def _draw_difficulte(self, circuit, rect: pygame.Rect) -> None:
        """Badge de difficulté à droite du nom du circuit."""
        badge = pygame.Rect(rect.right + 15, rect.centery - 15, 150, 30)
        pygame.draw.rect(self.screen, DIFFICULTY_COLORS[circuit["difficulte"]], badge, border_radius=15)
        text_surf = self.small_font.render(circuit["difficulte"], True, (20, 20, 20))
        self.screen.blit(text_surf, text_surf.get_rect(center=badge.center))

    def _minimap(self, index: int) -> pygame.Surface:
        """Aperçu du circuit : une couleur par case, agrandi 4 fois."""
        if index not in self._minimaps:
            layout = CIRCUITS[index]["layout"]
            petite = pygame.Surface((len(layout[0]), len(layout)))
            for r, ligne in enumerate(layout):
                for c, lettre in enumerate(ligne):
                    petite.set_at((c, r), FLOOR_COLOR[FLOOR_TYPE[lettre]])
            self._minimaps[index] = pygame.transform.scale(petite, (petite.get_width() * 4,
                                                                    petite.get_height() * 4))
        return self._minimaps[index]

    def _draw_circuit_preview(self, model: GameModel) -> None:
        """Mini-carte, description et sols du circuit sélectionné."""
        cx = WINDOW_WIDTH // 2
        info = CIRCUITS[model.selected_circuit]
        minimap = self._minimap(model.selected_circuit)
        map_rect = minimap.get_rect(topleft=(1330, 295))
        self.screen.blit(minimap, map_rect)
        pygame.draw.rect(self.screen, COLOR_ACCENT, map_rect.inflate(6, 6), 3, border_radius=6)

        desc = self.font.render(info["description"], True, COLOR_TEXT)
        self.screen.blit(desc, desc.get_rect(center=(cx, 760)))

        sols = []
        for ligne in info["layout"]:
            for lettre in ligne:
                sol = FLOOR_TYPE[lettre]
                if sol not in sols and sol not in ("Mur", "Ligne"):
                    sols.append(sol)
        x = cx - len(sols) * 65
        for sol in sols:
            pygame.draw.rect(self.screen, FLOOR_COLOR[sol], (x, 800, 20, 20), border_radius=4)
            label = self.small_font.render(sol, True, COLOR_TEXT)
            self.screen.blit(label, (x + 28, 800))
            x += 130

    # --- Sélection de la voiture (ajouts) ---
    def _draw_car_stats(self, car: dict, px: int) -> None:
        """Style du modèle et jauges de ses caractéristiques."""
        style = self.small_font.render(car["style"], True, COLOR_TEXT)
        self.screen.blit(style, style.get_rect(center=(px, 455)))
        for k, (cle, label) in enumerate(CAR_STAT_LABELS.items()):
            y = 500 + k * 34
            bas, haut = CAR_STAT_RANGES[cle]
            ratio = max(0.05, min(1.0, (car["stats"][cle] - bas) / (haut - bas)))
            label_surf = self.small_font.render(label, True, COLOR_TEXT)
            self.screen.blit(label_surf, label_surf.get_rect(midleft=(px - 135, y)))
            barre = pygame.Rect(px - 15, y - 7, 150, 14)
            pygame.draw.rect(self.screen, (20, 20, 35), barre, border_radius=7)
            plein = pygame.Rect(barre.left, barre.top, int(barre.width * ratio), barre.height)
            pygame.draw.rect(self.screen, (int(230 - 150 * ratio), int(90 + 140 * ratio), 70), plein, border_radius=7)

    # --- Course (ajouts) ---
    def _draw_objets(self, model: GameModel, au_sol: bool) -> None:
        """Boîtes et pièges posés (sous les voitures), ou projectiles (au-dessus)."""
        t = pygame.time.get_ticks() / 1000
        if au_sol:
            for boite in model.boites:
                dessiner_boite(self.screen, boite, t)
        for entite in model.entites:
            if est_au_sol(entite) == au_sol:
                dessiner_entite(self.screen, entite, t)

    def _draw_effets(self, car) -> None:
        """Aura de l'étoile et flammes du boost, dessinées sous la voiture."""
        t = pygame.time.get_ticks() / 1000
        if car.is_invincible:
            halo = pygame.Surface((100, 100), pygame.SRCALPHA)
            pygame.draw.circle(halo, (*arc_en_ciel(t, vitesse=2.0), 120), (50, 50), 40 + 4 * math.sin(t * 12))
            self.screen.blit(halo, halo.get_rect(center=car.position))
        if car.is_boosting:
            arriere = car.position - car.forward * (CAR_WIDTH / 2 + 1)
            for k, (couleur, longueur, largeur) in enumerate((((255, 120, 20), 26, 9), ((120, 200, 255), 15, 5))):
                longueur *= 0.8 + 0.3 * math.sin(t * 40 + k)
                for signe in (-1, 1):
                    base = arriere + car.lateral * signe * 7
                    pointe = base - car.forward * longueur
                    cote = car.lateral * largeur / 2
                    pygame.draw.polygon(self.screen, couleur, [base + cote, base - cote, pointe])

    def _draw_hud_objets(self, model: GameModel) -> None:
        """Case de l'objet en réserve, à droite du texte du HUD de chaque joueur."""
        t = pygame.time.get_ticks() / 1000
        for i, car in enumerate(model.cars):
            case = pygame.Rect(200, 17 + i * 30, 28, 28)
            pygame.draw.rect(self.screen, COLOR_PANEL, case, border_radius=6)
            pygame.draw.rect(self.screen, arc_en_ciel(t) if car.objet else COLOR_PANEL_BORDER, case, 2, border_radius=6)
            if car.objet is not None:
                noms = list(OBJET_POIDS)
                nom = noms[int(t * 14) % len(noms)] if car.roulette > 0 else car.objet.nom
                dessiner_icone(self.screen, nom, case.center, 10)
