"""Textures des cases : une image par type de sol, avec quelques variantes.

Les images sont créées une seule fois puis partagées entre toutes les cases
du même sol, ce qui évite de redessiner des milliers de petites surfaces.
"""
import random
import pygame
from constants import FLOOR_COLOR

NB_VARIANTES = 8
_cache: dict = {}


def _teinte(couleur: tuple, delta: int) -> tuple:
    """Éclaircit (delta > 0) ou assombrit (delta < 0) une couleur."""
    return tuple(max(0, min(255, v + delta)) for v in couleur)


def _grains(surface, base, rng, n, proportion, deltas):
    """Sème des pixels légèrement plus clairs ou plus sombres que la base."""
    for _ in range(int(n * n * proportion)):
        x, y = rng.randrange(n), rng.randrange(n)
        surface.set_at((x, y), _teinte(base, rng.choice(deltas)))


def _asphalte(surface, base, rng, n):
    _grains(surface, base, rng, n, 0.30, (-9, -6, 6, 10, 16))


def _herbe(surface, base, rng, n):
    for _ in range(n):
        x, y = rng.randrange(n), rng.randrange(n)
        delta = rng.choice((-24, -14, 14, 26))
        pygame.draw.line(surface, _teinte(base, delta), (x, y), (x, y - rng.randint(1, 3)))


def _terre(surface, base, rng, n):
    _grains(surface, base, rng, n, 0.35, (-26, -16, 12, 20))
    for _ in range(max(2, n // 5)):
        x, y = rng.randrange(n - 1), rng.randrange(n - 1)
        pygame.draw.rect(surface, _teinte(base, rng.choice((-34, 30))), (x, y, 2, 2))


def _glace(surface, base, rng, n):
    _grains(surface, base, rng, n, 0.08, (-14, -8))
    for _ in range(3):
        x, y = rng.randrange(n), rng.randrange(n)
        longueur = rng.randint(3, 6)
        pygame.draw.line(surface, (232, 247, 255), (x, y), (x + longueur, y - longueur))


def _sable(surface, base, rng, n):
    _grains(surface, base, rng, n, 0.30, (-18, -10, 8, 14))
    for _ in range(2):
        x, y = rng.randrange(n - 5), rng.randrange(n)
        pygame.draw.line(surface, _teinte(base, -24), (x, y), (x + rng.randint(3, 5), y))


def _boue(surface, base, rng, n):
    _grains(surface, base, rng, n, 0.20, (-14, -8, 8))
    for _ in range(2):
        x, y = rng.randrange(n - 4), rng.randrange(n - 3)
        pygame.draw.ellipse(surface, _teinte(base, 26), (x, y, 4, 3))
        surface.set_at((x + 1, y), _teinte(base, 60))


def _eau(surface, base, rng, n):
    _grains(surface, base, rng, n, 0.12, (-10, 8))
    for _ in range(3):
        x, y = rng.randrange(n - 5), rng.randrange(n)
        pygame.draw.line(surface, (70, 130, 200), (x, y), (x + rng.randint(3, 5), y))


def _mur(surface, base, rng, n):
    mortier = (196, 186, 174)
    h = max(3, n // 3)
    for rang, y in enumerate(range(0, n, h)):
        pygame.draw.line(surface, mortier, (0, y), (n, y))
        joints = (0, n // 2) if rang % 2 == 0 else (n // 4, 3 * n // 4)
        for x in joints:
            pygame.draw.line(surface, mortier, (x, y), (x, y + h))
    _grains(surface, base, rng, n, 0.15, (-14, 12))


def _damier(surface, base, rng, n):
    """Ligne d'arrivée : 2 x 2 carrés par case, le damier se poursuit d'une case à l'autre."""
    bords = (0, n // 2, n)
    for i in range(2):
        for j in range(2):
            couleur = (0, 0, 0) if (i + j) % 2 == 0 else (255, 255, 255)
            surface.fill(couleur, (bords[i], bords[j], bords[i + 1] - bords[i], bords[j + 1] - bords[j]))


def _boost(surface, base, rng, n):
    """Case boost : bandes diagonales orange/jaune sans sens (la piste peut aller partout)."""
    jaune = (255, 214, 40)
    for k in range(-n, n, max(4, n // 3)):
        pygame.draw.line(surface, jaune, (k, n), (k + n, 0), max(2, n // 6))
    pygame.draw.rect(surface, _teinte(base, 60), surface.get_rect(), 1)


TEXTURES = {
    "Boost": _boost,
    "Asphalte": _asphalte,
    "Herbe": _herbe,
    "Terre": _terre,
    "Glace": _glace,
    "Mur": _mur,
    "Sable": _sable,
    "Boue": _boue,
    "Vide": _eau,
    "Ligne": _damier,
}


def _creer(sol: str, variante: int, n: int) -> pygame.Surface:
    base = FLOOR_COLOR[sol]
    surface = pygame.Surface((n, n))
    surface.fill(base)
    rng = random.Random(f"{sol}-{variante}")
    if sol in TEXTURES:
        TEXTURES[sol](surface, base, rng, n)
    return surface


def tile_sprite(sol: str, col: int, row: int, tile_size: int) -> pygame.Surface:
    """Image de la case (col, row) pour le sol donné. Surface partagée : ne pas la modifier."""
    variante = 0 if sol == "Ligne" else (col * 7 + row * 13 + col * row) % NB_VARIANTES
    cle = (sol, variante, tile_size)
    if cle not in _cache:
        _cache[cle] = _creer(sol, variante, tile_size)
    return _cache[cle]
