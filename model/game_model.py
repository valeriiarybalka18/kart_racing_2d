from constants import GameState, GRID_ROWS, GRID_COLS, CIRCUITS, CARS, FLOOR_TYPE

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
        self.car: Car | None = None
        self.selected_circuit:int=0 #Indice dans CIRCUITS
        self.nb_players = 1
        self.player_cars=[0,0]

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
            color = CARS[self.player_cars[0]]["color"]
            self.spawn_car(info["start_col"], info["start_row"],
                           info["start_orientation"], color)

    def spawn_car(self, start_col: int, start_row: int,
                  orientation: float, color: tuple) -> None:
        self.car = Car(start_col, start_row, orientation, color)
        


    def _toucher_mur(self)-> bool:
        coins=self.car.coins()
        for i in coins:
            tile=self.circuit.get_tile_at_pixel(i.x, i.y)
            

            if tile is None or tile.terrain.is_wall:
                return True 
        return False

    def update(self, dt:float) -> None:
        if self.state != GameState.RACING or self.circuit is None:
            return
        pos_x=self.car.position.x
        pos_y=self.car.position.y
        tile=self.circuit.get_tile_at_pixel(pos_x, pos_y)
        if tile is None or tile.terrain.is_void:
            self.car.teleport(self.car.start_postion, self.car.start_orientation)
            return
        pos=pygame.math.Vector2(self.car.position.copy())
        degre=self.car.orientation
        self.car.update(dt, tile.terrain)
        if self._toucher_mur():
            self.car.position=pos
            self.car.orientation=degre
            self.car.velocity=self.car.bounce()



    def return_to_menu(self) -> None:
        self.state=GameState.MENU
        self.circuit=None
        self.car=None

