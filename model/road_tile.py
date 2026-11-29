import pygame
from constants import TILE_SIZE
from model.terrain import Terrain
from model.textures import tile_sprite

class RoadTile:
    """Case de la grille du circuit.

    Attributes:
        col, row: Coordonnées de la case dans la grille.
        terrain:type de terrain sur lequel on roule
        sprite: Image mise en cache après le premier dessin.
    """

    def __init__(self, col: int, row: int,terrain:Terrain):
        self.col = col
        self.row = row
        self.terrain=terrain
        self.sprite: pygame.Surface | None = None

    def get_sprite(self, tile_size: int = TILE_SIZE) -> pygame.Surface:
        if self.sprite and self.sprite.get_width() == tile_size:
            return self.sprite
        self.sprite = tile_sprite(self.terrain.sol, self.col, self.row, tile_size)
        return self.sprite
