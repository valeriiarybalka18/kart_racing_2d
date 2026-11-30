import math
import pygame
from constants import (
    WINDOW_WIDTH, WINDOW_HEIGHT, TILE_SIZE,
    COLOR_BG, COLOR_TEXT, COLOR_ACCENT, COLOR_PANEL, COLOR_PANEL_BORDER,
    GameState, CIRCUITS, CARS, TOTAL_LAPS, SHOW_CHECKPOINTS
)
from model.game_model import GameModel


class GameView:
    """Vue : dessine l'état du modèle avec pygame, sans le modifier."""
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.font = pygame.font.SysFont("Arial", 24)
        self.big_font = pygame.font.SysFont("Arial", 120)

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
            panel = pygame.Rect(px - 150, 200, 300, 320)
            pygame.draw.rect(self.screen, COLOR_PANEL, panel, border_radius=8)
            pygame.draw.rect(self.screen, COLOR_ACCENT, panel, 3, border_radius=8)

            # Titre du joueur
            label = self.font.render(f"Joueur {player + 1}", True, COLOR_ACCENT)
            self.screen.blit(label, label.get_rect(center=(px, 235)))

            # Aperçu de la voiture (rectangle de sa couleur)
            preview = pygame.Rect(0, 0, 120, 70)
            preview.center = (px, 340)
            pygame.draw.rect(self.screen, car["color"], preview, border_radius=10)
            pygame.draw.rect(self.screen, COLOR_TEXT, preview, 2, border_radius=10)

            # Flèches
            left = self.font.render("<", True, COLOR_TEXT)
            right = self.font.render(">", True, COLOR_TEXT)
            self.screen.blit(left, left.get_rect(center=(px - 110, 340)))
            self.screen.blit(right, right.get_rect(center=(px + 110, 340)))

            # Nom de la voiture
            name = self.font.render(car["name"], True, COLOR_TEXT)
            self.screen.blit(name, name.get_rect(center=(px, 420)))

            # Rappel des touches
            hint = self.font.render(controls[player], True, COLOR_PANEL_BORDER)
            self.screen.blit(hint, hint.get_rect(center=(px, 480)))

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

        for car in model.cars:
            surf, rect = car.get_rotated_sprite()
            self.screen.blit(surf, rect)

        self._draw_hud(model)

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