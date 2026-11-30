<<<<<<< HEAD
from constants import GameState, GRID_ROWS, GRID_COLS, CIRCUITS, CARS, FLOOR_TYPE
=======
from constants import (GameState, GRID_ROWS, GRID_COLS, CIRCUITS, CARS,
                       FLOOR_TYPE, TOTAL_LAPS, COUNTDOWN_SECONDS,
                       TILE_SIZE, CHECKPOINT_ROAD, CHECKPOINT_MARGIN)
>>>>>>> feature/two-players

from model.car import Car
from model.circuit import Circuit
from model.road_tile import RoadTile
from model.terrain import Terrain
import pygame



class GameModel:
    """Modèle global : état du jeu, circuit et voiture.

    Ne dépend ni du clavier ni de l'affichage.
    """

    def __init__(self):
        self.state: str = GameState.MENU
        self.circuit: Circuit | None = None
        self.cars: list[Car] = []
        self.selected_circuit:int=0 #Indice dans CIRCUITS
        self.nb_players = 1
        self.player_cars=[0,0]
        self.countdown: float = 0.0
        self.winner: int | None = None
        self.race_time: float = 0.0
        # Checkpoints du circuit courant, en pixels : liste de (p1, p2)
        self.checkpoints: list[tuple[pygame.math.Vector2, pygame.math.Vector2]] = []

    def select_next_player_count(self):
        self.nb_players = (self.nb_players % 2) + 1

    def select_previous_player_count(self):
        self.nb_players = (self.nb_players - 2) % 2 + 1


    def select_next_car(self, player: int) -> None:
        self.player_cars[player] = (self.player_cars[player] + 1) % len(CARS)

    def select_previous_car(self, player: int) -> None:
        self.player_cars[player] = (self.player_cars[player] - 1) % len(CARS)


    def select_next_circuit(self) -> None:
        self.selected_circuit=(self.selected_circuit+1)%len(CIRCUITS)

    def select_previous_circuit(self) -> None:
        self.selected_circuit=(self.selected_circuit-1)%len(CIRCUITS)

    def load_circuit(self) -> None:
            info = CIRCUITS[self.selected_circuit]
            terrains = {lettre: Terrain(mot) for lettre, mot in FLOOR_TYPE.items()}
            grid = []
            liste = []
            for row_idx in range(GRID_ROWS):
                for col_idx in range(GRID_COLS):
                    ltr = info["layout"][row_idx][col_idx]
                    liste.append(RoadTile(col=col_idx, row=row_idx,
                                          terrain=terrains[ltr]))
                grid.append(liste)
                liste = []
            self.circuit = Circuit(grid=grid)
<<<<<<< HEAD
            color = CARS[self.player_cars[0]]["color"]
            self.spawn_car(info["start_col"], info["start_row"],
                           info["start_orientation"], color)

    def spawn_car(self, start_col: int, start_row: int,
                  orientation: float, color: tuple) -> None:
        self.car = Car(start_col, start_row, orientation, color)
        

=======
            self.checkpoints = [self._build_checkpoint(info["layout"], *cp)
                                for cp in info["checkpoints"]]
            color = CARS[self.player_cars[0]]["color"]
            self.cars = []
            for player in range(self.nb_players):
                color = CARS[self.player_cars[player]]["color"]
                self.spawn_car(info["start_col"], info["start_row"] + player,
                            info["start_orientation"], color)
            self.countdown = COUNTDOWN_SECONDS
            self.winner = None
            self.race_time = 0.0

    @staticmethod
    def _build_checkpoint(layout, col: int, row: int, axis: str):
        """Construit un checkpoint (p1, p2) en pixels, ajusté à la largeur de la route.

        Part de la case (col, row) et s'étend tant que les cases voisines sont
        de la route, puis ajoute CHECKPOINT_MARGIN cases de chaque côté.
        """
        def is_road(c, r):
            return (0 <= r < len(layout) and 0 <= c < len(layout[0])
                    and layout[r][c] in CHECKPOINT_ROAD)
>>>>>>> feature/two-players

        dc, dr = (0, 1) if axis == "v" else (1, 0)
        start = 0
        while is_road(col + (start - 1) * dc, row + (start - 1) * dr):
            start -= 1
        end = 0
        while is_road(col + (end + 1) * dc, row + (end + 1) * dr):
            end += 1
        start -= CHECKPOINT_MARGIN
        end += 1 + CHECKPOINT_MARGIN
        center = pygame.math.Vector2(col + 0.5, row + 0.5)
        if axis == "v":
            p1 = pygame.math.Vector2(center.x, row + start)
            p2 = pygame.math.Vector2(center.x, row + end)
        else:
            p1 = pygame.math.Vector2(col + start, center.y)
            p2 = pygame.math.Vector2(col + end, center.y)
        return p1 * TILE_SIZE, p2 * TILE_SIZE

    def spawn_car(self, start_col, start_row, orientation, color) -> None:
        self.cars.append(Car(start_col, start_row, orientation, color))
        


    def _toucher_mur(self, car: Car) -> bool:
        for coin in car.coins():
            tile = self.circuit.get_tile_at_pixel(coin.x, coin.y)
            if tile is None or tile.terrain.is_wall:
                return True
        return False

    def update(self, dt: float) -> None:
        if self.state != GameState.RACING or self.circuit is None:
            return
        if self.countdown > 0:          # décompte : personne ne bouge
            self.countdown -= dt
            return
        self.race_time += dt
        for player, car in enumerate(self.cars):
            old_pos = pygame.math.Vector2(car.position)
            if self._update_car(car, dt):
                self._check_checkpoints(player, car, old_pos)

    @staticmethod
    def _segments_intersect(a, b, c, d) -> bool:
        """True si le segment [a, b] coupe le segment [c, d]."""
        def cross(o, p, q):
            return (p.x - o.x) * (q.y - o.y) - (p.y - o.y) * (q.x - o.x)
        d1, d2 = cross(c, d, a), cross(c, d, b)
        d3, d4 = cross(a, b, c), cross(a, b, d)
        return (d1 * d2 < 0) and (d3 * d4 < 0)

    def _check_checkpoints(self, player: int, car: Car,
                           old_pos: pygame.math.Vector2) -> None:
        """Valide le prochain checkpoint si la voiture vient de le franchir."""
        if not self.checkpoints:
            return
        p1, p2 = self.checkpoints[car.next_checkpoint]
        if not self._segments_intersect(old_pos, car.position, p1, p2):
            return
        if car.next_checkpoint == 0:
            if car.lap_started:                 # vrai retour sur la ligne : un tour fini
                car.laps_done += 1
                if car.laps_done >= TOTAL_LAPS and self.winner is None:
                    self.winner = player
                    self.state = GameState.FINISHED
            car.lap_started = True              # le 1er passage (départ) ne compte pas
        car.next_checkpoint = (car.next_checkpoint + 1) % len(self.checkpoints)

    def _update_car(self, car: Car, dt: float) -> bool:
        """Fait avancer la voiture. Renvoie False si elle a été téléportée."""
        tile = self.circuit.get_tile_at_pixel(car.position.x, car.position.y)
        if tile is None or tile.terrain.is_void:
            car.teleport(car.start_postion, car.start_orientation)
            return False  # téléportée : pas de franchissement à vérifier
        old_pos = pygame.math.Vector2(car.position)
        old_orientation = car.orientation
        car.update(dt, tile.terrain)
        if self._toucher_mur(car):
            car.position = old_pos
            car.orientation = old_orientation
            car.velocity = car.bounce()
        return True



    def return_to_menu(self) -> None:
        self.state=GameState.MENU
        self.circuit=None
        self.cars = []

