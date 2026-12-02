"""Dessin des objets (icônes du HUD), des boîtes et des entités posées ou lancées.

Toutes les fonctions dessinent directement sur la surface donnée, avec des
primitives pygame ; `t` est le temps en secondes, pour les animations.
"""
import colorsys
import math
import pygame
from constants import (BOMBE_DELAI, BOMBE_RAYON_EXPLOSION, EXPLOSION_DUREE, HUILE_RAYON,
                       HUILE_DUREE_VIE)

_polices: dict = {}


def _police(taille):
    if taille not in _polices:
        _polices[taille] = pygame.font.SysFont("Arial", taille, bold=True)
    return _polices[taille]


def arc_en_ciel(t, decalage=0.0, vitesse=0.6):
    r, g, b = colorsys.hsv_to_rgb((t * vitesse + decalage) % 1.0, 0.75, 1.0)
    return int(r * 255), int(g * 255), int(b * 255)


def _etoile(centre, r_ext, r_int, rotation=-90):
    cx, cy = centre
    points = []
    for i in range(10):
        r = r_ext if i % 2 == 0 else r_int
        a = math.radians(rotation + i * 36)
        points.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return points


# ---------------------------------------------------------------- icônes
def _champignon(s, c, r):
    cx, cy = c
    pied = pygame.Rect(cx - r * 0.4, cy - r * 0.05, r * 0.8, r * 0.85)
    pygame.draw.rect(s, (245, 230, 196), pied, border_radius=int(r * 0.25))
    for dx in (-0.15, 0.15):
        pygame.draw.circle(s, (30, 30, 30), (cx + dx * r, cy + r * 0.32), max(1, r * 0.08))
    # chapeau : demi-ellipse posée sur le pied
    dome = [(cx + r * math.cos(math.radians(a)), cy + r * 0.05 - r * 0.85 * math.sin(math.radians(a)))
            for a in range(0, 181, 12)]
    pygame.draw.polygon(s, (215, 35, 40), dome)
    for dx, dy, rr in ((-0.5, -0.25, 0.2), (0.45, -0.3, 0.22), (0.0, -0.6, 0.17)):
        pygame.draw.circle(s, (255, 255, 255), (cx + dx * r, cy + dy * r), max(1, rr * r))


def _banane(s, c, r):
    cx, cy = c
    exterieur = [(cx + r * math.cos(math.radians(a)), cy - r * 0.45 + r * math.sin(math.radians(a)))
                 for a in range(20, 161, 10)]
    interieur = [(cx + r * 0.95 * math.cos(math.radians(a)), cy - r * 0.75 + r * 0.95 * math.sin(math.radians(a)))
                 for a in range(160, 19, -10)]
    pygame.draw.polygon(s, (250, 215, 40), exterieur + interieur)
    pygame.draw.polygon(s, (175, 135, 20), exterieur + interieur, max(1, int(r * 0.08)))
    pygame.draw.circle(s, (90, 60, 20), exterieur[0], max(1, r * 0.12))
    pygame.draw.circle(s, (90, 60, 20), exterieur[-1], max(1, r * 0.12))


def _huile(s, c, r):
    cx, cy = c
    pygame.draw.ellipse(s, (20, 20, 26), (cx - r, cy - r * 0.65, 2 * r, r * 1.3))
    pygame.draw.circle(s, (20, 20, 26), (cx + r * 0.6, cy + r * 0.45), r * 0.35)
    pygame.draw.circle(s, (20, 20, 26), (cx - r * 0.7, cy - r * 0.4), r * 0.3)
    pygame.draw.ellipse(s, (90, 70, 160), (cx - r * 0.5, cy - r * 0.35, r * 0.7, r * 0.25))
    pygame.draw.ellipse(s, (60, 150, 140), (cx - r * 0.2, cy - r * 0.15, r * 0.7, r * 0.22))


def _bombe(s, c, r, clignote=False):
    cx, cy = c
    pygame.draw.line(s, (120, 90, 50), (cx + r * 0.4, cy - r * 0.5), (cx + r * 0.75, cy - r * 0.95),
                     max(2, int(r * 0.14)))
    pygame.draw.circle(s, (255, 200, 40), (cx + r * 0.78, cy - r * 0.98), max(2, r * 0.2))
    pygame.draw.circle(s, (230, 40, 30) if clignote else (25, 25, 30), (cx, cy + r * 0.1), r * 0.78)
    pygame.draw.circle(s, (110, 110, 125), (cx - r * 0.28, cy - r * 0.18), max(1, r * 0.2))


def _etoile_icone(s, c, r):
    pygame.draw.polygon(s, (255, 220, 40), _etoile(c, r, r * 0.45))
    pygame.draw.polygon(s, (200, 140, 0), _etoile(c, r, r * 0.45), max(1, int(r * 0.1)))
    cx, cy = c
    pygame.draw.circle(s, (40, 30, 0), (cx - r * 0.18, cy - r * 0.05), max(1, r * 0.08))
    pygame.draw.circle(s, (40, 30, 0), (cx + r * 0.18, cy - r * 0.05), max(1, r * 0.08))


def _carapace(s, c, r, couleur, ailes=False):
    cx, cy = c
    if ailes:
        for signe in (-1, 1):
            pygame.draw.ellipse(s, (240, 240, 255),
                                (cx + signe * r * 0.7 - r * 0.45, cy - r * 0.9, r * 0.9, r * 0.6))
    pygame.draw.circle(s, (245, 245, 235), c, r)
    pygame.draw.circle(s, couleur, c, r * 0.82)
    clair = tuple(min(255, v + 70) for v in couleur)
    hexagone = [(cx + r * 0.38 * math.cos(math.radians(a)), cy + r * 0.38 * math.sin(math.radians(a)))
                for a in range(0, 360, 60)]
    pygame.draw.polygon(s, clair, hexagone, max(1, int(r * 0.1)))
    for a in range(0, 360, 60):
        x, y = hexagone[a // 60]
        pygame.draw.line(s, clair, (x, y), (cx + r * 0.78 * math.cos(math.radians(a)),
                                            cy + r * 0.78 * math.sin(math.radians(a))), max(1, int(r * 0.1)))


ICONES = {
    "Champignon": _champignon,
    "Banane": _banane,
    "Huile": _huile,
    "Bombe": _bombe,
    "Etoile": _etoile_icone,
    "Carapace verte": lambda s, c, r: _carapace(s, c, r, (40, 170, 60)),
    "Carapace bleue": lambda s, c, r: _carapace(s, c, r, (40, 90, 230), ailes=True),
}


def dessiner_icone(surface, nom, centre, rayon):
    """Icône de l'objet `nom` centrée sur `centre`."""
    if nom in ICONES:
        ICONES[nom](surface, centre, rayon)


# ---------------------------------------------------------------- boîtes
def dessiner_boite(surface, boite, t):
    """Boîte à objets : cube translucide au contour arc-en-ciel, avec un « ? »."""
    if not boite.active:
        return
    taille = int(boite.rayon * 2)
    flottement = math.sin(t * 3 + boite.position.x * 0.05) * 2
    image = pygame.Surface((taille + 6, taille + 6), pygame.SRCALPHA)
    rect = pygame.Rect(3, 3, taille, taille)
    pygame.draw.rect(image, (255, 255, 255, 120), rect, border_radius=6)
    pygame.draw.rect(image, arc_en_ciel(t, boite.position.y * 0.01), rect, 3, border_radius=6)
    texte = _police(int(taille * 0.75)).render("?", True, (255, 255, 255))
    image.blit(texte, texte.get_rect(center=rect.center))
    image = pygame.transform.rotate(image, math.sin(t * 2 + boite.position.y) * 12)
    surface.blit(image, image.get_rect(center=(boite.position.x, boite.position.y + flottement)))


# ---------------------------------------------------------------- entités
def _dessiner_explosion(surface, entite, t):
    avancement = min(1.0, entite.age / EXPLOSION_DUREE)
    rayon = int(BOMBE_RAYON_EXPLOSION * (0.3 + 0.7 * avancement))
    alpha = int(220 * (1 - avancement))
    calque = pygame.Surface((rayon * 2 + 2, rayon * 2 + 2), pygame.SRCALPHA)
    centre = (rayon + 1, rayon + 1)
    pygame.draw.circle(calque, (255, 120, 20, alpha), centre, rayon)
    pygame.draw.circle(calque, (255, 230, 80, alpha), centre, int(rayon * 0.6))
    pygame.draw.circle(calque, (255, 255, 255, alpha), centre, int(rayon * 0.25))
    surface.blit(calque, calque.get_rect(center=entite.position))


def _dessiner_huile(surface, entite, t):
    restant = max(0.0, 1 - entite.age / HUILE_DUREE_VIE)
    rayon = HUILE_RAYON
    calque = pygame.Surface((rayon * 2 + 4, rayon * 2 + 4), pygame.SRCALPHA)
    _huile(calque, (rayon + 2, rayon + 2), rayon)
    calque.set_alpha(int(80 + 175 * min(1.0, restant * 4)))
    surface.blit(calque, calque.get_rect(center=entite.position))


def dessiner_entite(surface, entite, t):
    """Dessine une entité de entites.py selon sa classe."""
    nom = type(entite).__name__
    centre = (entite.position.x, entite.position.y)
    if nom == "BananePosee":
        _banane(surface, centre, entite.rayon * 1.3)
    elif nom == "HuilePosee":
        _dessiner_huile(surface, entite, t)
    elif nom == "BombePosee":
        reste = BOMBE_DELAI - entite.age
        frequence = 3 if reste > 1.5 else 10
        _bombe(surface, centre, entite.rayon * 1.2, clignote=int(t * frequence) % 2 == 0)
    elif nom == "CarapaceVerteLancee":
        _carapace(surface, centre, entite.rayon, (40, 170, 60))
    elif nom == "CarapaceBleueLancee":
        _carapace(surface, centre, entite.rayon * 1.2, (40, 90, 230), ailes=True)
    elif nom == "ExplosionEffet":
        _dessiner_explosion(surface, entite, t)


def est_au_sol(entite) -> bool:
    """True pour les pièges posés (dessinés sous les voitures)."""
    return type(entite).__name__ in ("BananePosee", "HuilePosee", "BombePosee")
