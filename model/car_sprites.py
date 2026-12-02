"""Dessin des voitures vues de dessus, d'après le « design » de chaque modèle (CARS).

Tout est dessiné en primitives pygame, nez vers la droite, dans un repère
de CAR_WIDTH x CAR_HEIGHT unités (la taille de la hitbox) entouré d'une
marge pour le néon. Le dessin est fait en haute résolution puis réduit
(smoothscale) pour adoucir les bords. Les images sont mises en cache.
"""
import math
import pygame
from constants import CAR_WIDTH, CAR_HEIGHT

MARGE = 5            # unités autour de la voiture (halo du néon)
SURECHANTILLON = 4   # dessin 4x plus grand, puis réduction
CY = CAR_HEIGHT / 2

# Demi-largeur de la carrosserie le long de la voiture : (x, demi-largeur),
# de l'arrière (x = 0) vers le nez (x = CAR_WIDTH).
PROFILS = {
    "coupe":    [(0.6, 12.5), (2, 14.6), (5, 15.6), (11, 15.9), (18, 15.7), (24, 14.6), (33, 14.6),
                 (40, 15.5), (46, 15.5), (52, 14.3), (56, 11.6), (57.8, 7.5)],
    "muscle":   [(0.6, 14.2), (1.6, 15.6), (6, 16.1), (20, 16.1), (25, 15.3), (35, 15.3), (41, 16.1),
                 (54, 16.0), (57, 15.0), (58, 12.0)],
    "compacte": [(0.6, 11.5), (2, 14.2), (6, 15.4), (14, 15.7), (22, 14.6), (36, 14.6), (42, 15.4),
                 (50, 15.0), (55, 12.6), (57.6, 8.4)],
    "roadster": [(0.6, 10.5), (2.6, 13.6), (8, 15.3), (16, 15.5), (24, 14.0), (34, 14.0), (42, 15.2),
                 (50, 14.6), (55, 11.2), (57.7, 7.0)],
}
# Position de l'habitacle : (lunette arrière, début du toit, pare-brise, fin du pare-brise)
HABITACLES = {
    "coupe": (15, 21, 31, 38),
    "muscle": (12, 18, 28, 35),
    "compacte": (13, 19, 33, 39),
    "roadster": (18, 20, 33, 36),
}

_cache: dict = {}


def _teinte(couleur, delta):
    return tuple(max(0, min(255, int(v + delta))) for v in couleur[:3])


def _lisser(points, iterations=2):
    """Algorithme de Chaikin : arrondit les angles d'un polygone fermé."""
    for _ in range(iterations):
        nouveaux = []
        for i, p in enumerate(points):
            q = points[(i + 1) % len(points)]
            nouveaux.append((0.75 * p[0] + 0.25 * q[0], 0.75 * p[1] + 0.25 * q[1]))
            nouveaux.append((0.25 * p[0] + 0.75 * q[0], 0.25 * p[1] + 0.75 * q[1]))
        points = nouveaux
    return points


def _demi_largeur(profil, x):
    """Demi-largeur de la carrosserie à l'abscisse x (interpolation linéaire)."""
    if x <= profil[0][0]:
        return profil[0][1]
    for (x0, h0), (x1, h1) in zip(profil, profil[1:]):
        if x0 <= x <= x1:
            return h0 + (h1 - h0) * (x - x0) / (x1 - x0)
    return profil[-1][1]


class _Pinceau:
    """Dessine en unités « voiture » sur une surface haute résolution."""

    def __init__(self, echelle):
        self.k = echelle
        largeur = int((CAR_WIDTH + 2 * MARGE) * echelle)
        hauteur = int((CAR_HEIGHT + 2 * MARGE) * echelle)
        self.surface = pygame.Surface((largeur, hauteur), pygame.SRCALPHA)

    def calque(self):
        return pygame.Surface(self.surface.get_size(), pygame.SRCALPHA)

    def pt(self, x, y):
        return ((x + MARGE) * self.k, (y + MARGE) * self.k)

    def pts(self, points):
        return [self.pt(x, y) for x, y in points]

    def rect(self, x, y, w, h):
        return pygame.Rect(round((x + MARGE) * self.k), round((y + MARGE) * self.k),
                           max(1, round(w * self.k)), max(1, round(h * self.k)))

    def poly(self, couleur, points, epaisseur=0, cible=None):
        pygame.draw.polygon(cible or self.surface, couleur, self.pts(points),
                            0 if not epaisseur else max(1, round(epaisseur * self.k)))

    def rrect(self, couleur, x, y, w, h, rayon, cible=None):
        pygame.draw.rect(cible or self.surface, couleur, self.rect(x, y, w, h),
                         border_radius=max(0, round(rayon * self.k)))

    def ellipse(self, couleur, x, y, w, h, cible=None):
        pygame.draw.ellipse(cible or self.surface, couleur, self.rect(x, y, w, h))

    def cercle(self, couleur, x, y, r, cible=None, epaisseur=0):
        pygame.draw.circle(cible or self.surface, couleur, self.pt(x, y), r * self.k,
                           0 if not epaisseur else max(1, round(epaisseur * self.k)))

    def ligne(self, couleur, a, b, epaisseur, cible=None):
        pygame.draw.line(cible or self.surface, couleur, self.pt(*a), self.pt(*b),
                         max(1, round(epaisseur * self.k)))


def _silhouette(profil, gonflement=0.0):
    haut = [(x, CY - h - gonflement) for x, h in profil]
    bas = [(x, CY + h + gonflement) for x, h in reversed(profil)]
    return _lisser(haut + bas)


# ---------------------------------------------------------------- décors
def _flammes(p, calque, couleur, profil):
    """Flammes qui partent de l'avant et lèchent les flancs vers l'arrière."""
    coeur = (min(255, couleur[0] + 160), min(255, couleur[1] + 30), couleur[2])
    for signe in (-1, 1):
        def bord(x, retrait):
            return (x, CY + signe * (_demi_largeur(profil, x) - retrait))
        langues = [bord(52, 0), bord(44, 10), bord(41, 4), bord(34, 11), bord(30, 4.5),
                   bord(22, 9.5), bord(19, 3.5), bord(10, 6.5), bord(10, -1), bord(52, -1)]
        p.poly(couleur, langues, cible=calque)
        interieur = [bord(49, 0.8), bord(43, 6.5), bord(40, 2.4), bord(34, 7.5), bord(30, 2.2),
                     bord(24, 5.5), bord(22, -1), bord(49, -1)]
        p.poly(coeur, interieur, cible=calque)


def _vagues(p, calque, couleur, profil):
    """Bandeaux ondulés le long des flancs + fine bande centrale."""
    for signe in (-1, 1):
        haut, bas = [], []
        for i in range(0, 49):
            x = 4 + i
            bord = _demi_largeur(profil, x)
            epaisseur = 3.2 + 2.2 * math.sin(i / 48 * math.pi * 2.5)
            haut.append((x, CY + signe * (bord + 1)))
            bas.append((x, CY + signe * (bord - epaisseur)))
        p.poly(couleur, haut + list(reversed(bas)), cible=calque)
    p.rrect(couleur, 38, CY - 0.8, 19, 1.6, 0.8, cible=calque)


def _bandes(p, calque, couleur, profil):
    """Doubles bandes « racing » sur toute la longueur."""
    for dy in (-4.6, 2.0):
        p.rrect(couleur, -1, CY + dy, CAR_WIDTH + 2, 2.6, 0, cible=calque)


def _tribal(p, calque, couleur, profil):
    """Épines tribales qui partent des ailes avant."""
    for signe in (-1, 1):
        for depart, longueur, largeur in ((48, 22, 5.5), (40, 18, 4.0), (33, 14, 3.2)):
            def bord(x, retrait):
                return (x, CY + signe * (_demi_largeur(profil, x) - retrait))
            pointe = depart - longueur
            p.poly(couleur, [bord(depart, -1), bord(depart - 3, largeur),
                             bord(pointe + 4, largeur * 0.55), bord(pointe, 0.2),
                             bord(pointe + 6, -1)], cible=calque)


def _eclaboussures(p, calque, couleur, profil):
    """Taches et volutes de peinture sur les flancs et le capot."""
    for signe in (-1, 1):
        for x, retrait, r in ((14, 3, 2.6), (20, 1.8, 1.8), (27, 3.4, 2.2), (35, 2, 1.5),
                              (42, 3.2, 2.4), (48, 1.6, 1.4)):
            y = CY + signe * (_demi_largeur(profil, x) - retrait)
            p.cercle(couleur, x, y, r, cible=calque)
        p.ligne(couleur, (10, CY + signe * 13), (50, CY + signe * 12), 0.9, cible=calque)
    p.cercle(couleur, 47, CY, 2.8, cible=calque)
    p.cercle(_teinte(couleur, -60), 47, CY, 1.4, cible=calque)


DECORS = {"flammes": _flammes, "vagues": _vagues, "bandes": _bandes,
          "tribal": _tribal, "eclaboussures": _eclaboussures}


# ---------------------------------------------------------------- éléments
def _neon(p, silhouette, couleur):
    halo = p.calque()
    p.poly((*couleur, 255), silhouette, cible=halo)
    w, h = halo.get_size()
    petit = pygame.transform.smoothscale(halo, (max(1, w // 10), max(1, h // 10)))
    halo = pygame.transform.smoothscale(petit, (w, h))
    halo = pygame.transform.smoothscale(pygame.transform.smoothscale(halo, (w // 4, h // 4)), (w, h))
    p.surface.blit(halo, (0, 0))


def _roues(p, jantes):
    pneu = (18, 18, 20)
    for x in (9, 40):
        for y in (CY - CAR_HEIGHT / 2, CY + CAR_HEIGHT / 2 - 4.6):
            p.rrect(pneu, x, y, 11, 4.6, 1.6)
            p.rrect(jantes, x + 2.2, y + (0.9 if y < CY else 1.7), 6.6, 2.0, 0.8)
            for k in range(3):
                p.rrect(pneu, x + 3.2 + k * 2, y + (0.9 if y < CY else 1.7), 0.6, 2.0, 0)


def _vitres(p, design, profil):
    """Lunette arrière, toit, pare-brise et vitres latérales (ou habitacle ouvert)."""
    lunette, toit, parebrise, fin = HABITACLES[design["carrosserie"]]
    verre = design["vitres"]
    reflet = (255, 255, 255, 70)
    largeur_toit = _demi_largeur(profil, (toit + parebrise) / 2) - 2.2

    if design["carrosserie"] == "roadster":
        interieur = (34, 30, 32)
        p.poly(interieur, _lisser([(lunette, CY - largeur_toit + 1), (parebrise, CY - largeur_toit),
                                   (parebrise, CY + largeur_toit), (lunette, CY + largeur_toit - 1)], 1))
        for signe in (-1, 1):
            y = CY + signe * 5.2
            p.rrect((12, 12, 14), toit + 1, y - 3.6, 8.5, 7.2, 2.4)          # siège
            p.rrect((60, 60, 66), toit + 1.4, y - 2.6, 2.6, 5.2, 1.2)        # appui-tête
            p.ellipse((200, 200, 210), lunette - 2.5, y - 3.2, 3, 6.4)       # arceau
        p.cercle((25, 25, 28), parebrise - 4, CY - 5.2, 2.2)                 # volant
        p.poly(verre, [(parebrise, CY - largeur_toit), (fin, CY - largeur_toit + 1.6),
                       (fin, CY + largeur_toit - 1.6), (parebrise, CY + largeur_toit)])
        return

    # vitres latérales
    for signe in (-1, 1):
        p.poly(verre, [(lunette + 1, CY + signe * (largeur_toit - 0.6)),
                       (fin - 1, CY + signe * (largeur_toit - 0.6)),
                       (fin - 2, CY + signe * (largeur_toit + 1.3)),
                       (lunette + 2, CY + signe * (largeur_toit + 1.3))])
    # lunette arrière
    p.poly(verre, [(lunette, CY - largeur_toit + 1.8), (toit, CY - largeur_toit),
                   (toit, CY + largeur_toit), (lunette, CY + largeur_toit - 1.8)])
    # toit (un peu plus clair, effet bombé)
    peinture = design["peinture"]
    p.rrect(_teinte(peinture, 18), toit, CY - largeur_toit, parebrise - toit, 2 * largeur_toit, 2.5)
    p.rrect(_teinte(peinture, 38), toit + 2, CY - largeur_toit * 0.45, parebrise - toit - 4,
            largeur_toit * 0.9, 2)
    # pare-brise
    p.poly(verre, [(parebrise, CY - largeur_toit), (fin, CY - largeur_toit + 2),
                   (fin, CY + largeur_toit - 2), (parebrise, CY + largeur_toit)])
    calque = p.calque()
    p.poly(reflet, [(parebrise + 1.5, CY - largeur_toit + 1), (parebrise + 3.2, CY - largeur_toit + 1),
                    (fin - 1.5, CY + 2), (fin - 3, CY + 2)], cible=calque)
    p.surface.blit(calque, (0, 0))


def _capot(p, design):
    type_capot = design["capot"]
    sombre = (20, 20, 24)
    if type_capot == "prises":
        for signe in (-1, 1):
            p.poly(sombre, [(42, CY + signe * 4), (48, CY + signe * 3), (48, CY + signe * 5.4),
                            (42, CY + signe * 6.2)])
    elif type_capot == "ecope":
        p.rrect(_teinte(design["peinture"], -50), 40, CY - 3, 8, 6, 1.5)
        p.rrect(sombre, 45.5, CY - 2.2, 2.2, 4.4, 0.8)
    elif type_capot == "compresseur":
        chrome, chrome_clair = (175, 178, 188), (235, 236, 242)
        p.rrect(chrome, 36, CY - 5.6, 10, 11.2, 1.6)                 # corps du compresseur
        for k in range(5):
            p.rrect(chrome_clair, 36.8 + k * 1.9, CY - 5.2, 0.8, 10.4, 0.3)
        p.rrect(sombre, 39, CY - 4.0, 5.5, 8.0, 1.0)                  # prise d'air (papillons)
        for k in range(3):
            p.ligne(chrome, (39.4, CY - 2.6 + k * 2.6), (44.1, CY - 2.6 + k * 2.6), 0.5)


def _feux(p, design, profil):
    largeur_nez = _demi_largeur(profil, 54.5)
    for signe in (-1, 1):
        y = CY + signe * (largeur_nez - 3.0)
        p.ellipse((255, 250, 215), 53.2, y - 1.6, 3.6, 3.2)
        p.ellipse((255, 255, 255), 54.6, y - 0.8, 1.6, 1.6)
    rouge, rouge_clair = (200, 20, 30), (255, 90, 90)
    if design["carrosserie"] == "muscle":
        p.rrect(rouge, 0.4, CY - 12, 1.8, 24, 0.6)                    # bandeau de feux
        p.rrect(rouge_clair, 0.6, CY - 10, 0.9, 20, 0.4)
    else:
        largeur_arriere = _demi_largeur(profil, 1.5)
        for signe in (-1, 1):
            y = CY + signe * (largeur_arriere - 3.2)
            p.rrect(rouge, 0.5, y - 2.0, 2.4, 4.0, 0.8)
            p.rrect(rouge_clair, 0.9, y - 1.0, 1.0, 2.0, 0.4)


def _retroviseurs(p, design, profil):
    _, toit, parebrise, _ = HABITACLES[design["carrosserie"]]
    x = parebrise + 1
    largeur = _demi_largeur(profil, x)
    for signe in (-1, 1):
        y = CY + signe * (largeur + 0.6)
        p.ellipse(_teinte(design["peinture"], -30), x - 1.4, y - 1.2, 3.2, 2.4)


def _echappements(p, design):
    chrome = (190, 190, 200)
    if design["carrosserie"] == "compacte":
        p.cercle(chrome, 0.2, CY + 6, 1.6)
        p.cercle((20, 20, 20), 0.2, CY + 6, 0.9)
    else:
        for dy in (-5, 5) if design["carrosserie"] != "muscle" else (-6, -3.6, 3.6, 6):
            p.cercle(chrome, 0.3, CY + dy, 1.1)
            p.cercle((20, 20, 20), 0.3, CY + dy, 0.55)


def _aileron(p, design):
    type_aileron = design["aileron"]
    carbone = (34, 34, 38)
    couleur = design["accent"] if type_aileron == "geant" else carbone
    if type_aileron == "gt":
        for signe in (-1, 1):
            p.rrect(carbone, 3, CY + signe * 8 - 0.8, 4, 1.6, 0.4)           # pieds
        p.rrect(couleur, 0.4, CY - 16.4, 4.2, 32.8, 1.2)                       # lame
        p.rrect(_teinte(couleur, 45), 0.9, CY - 15.6, 1.0, 31.2, 0.5)
        for signe in (-1, 1):
            p.rrect(carbone, -0.4, CY + signe * 16.2 - 1.1, 5.6, 2.2, 0.6)    # dérives
    elif type_aileron == "geant":
        for signe in (-1, 1):
            p.rrect(carbone, 3.6, CY + signe * 9 - 1, 4.6, 2, 0.5)
        p.rrect(couleur, -0.6, CY - 17.6, 5.4, 35.2, 1.4)
        p.rrect(_teinte(couleur, 60), 0.0, CY - 16.8, 1.2, 33.6, 0.6)
        for signe in (-1, 1):
            p.rrect(carbone, -1.4, CY + signe * 17.4 - 1.4, 7.2, 2.8, 0.8)
    elif type_aileron == "becquet":
        p.rrect(carbone, 1.4, CY - 13.4, 2.0, 26.8, 0.9)


def _dessiner(design, echelle):
    p = _Pinceau(echelle)
    profil = PROFILS[design["carrosserie"]]
    peinture = design["peinture"]
    silhouette = _silhouette(profil)

    if design.get("neon"):
        _neon(p, _silhouette(profil, 3.2), design["neon"])

    ombre = p.calque()
    p.poly((0, 0, 0, 90), [(x + 1.2, y + 1.6) for x, y in silhouette], cible=ombre)
    p.surface.blit(ombre, (0, 0))

    _roues(p, design["jantes"])

    # carrosserie + volume (bords plus sombres, arête centrale plus claire)
    p.poly(_teinte(peinture, -45), silhouette)
    p.poly(peinture, _silhouette([(x, h - 1.2) for x, h in profil]))
    p.poly(_teinte(peinture, 22), _silhouette([(x, h * 0.42) for x, h in profil]))

    # décor (vinyles), limité à la carrosserie grâce à un masque
    decor = DECORS.get(design.get("decor"))
    if decor:
        calque = p.calque()
        decor(p, calque, design["accent"], profil)
        masque = p.calque()
        p.poly((255, 255, 255, 255), silhouette, cible=masque)
        calque.blit(masque, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        p.surface.blit(calque, (0, 0))

    _capot(p, design)
    _vitres(p, design, profil)
    _retroviseurs(p, design, profil)
    _feux(p, design, profil)
    _echappements(p, design)
    _aileron(p, design)
    p.poly(_teinte(peinture, -80), silhouette, epaisseur=0.5)
    return p.surface


def car_sprite(spec: dict, zoom: int = 1) -> pygame.Surface:
    """Image de la voiture (nez vers la droite), agrandie `zoom` fois.

    L'image fait (CAR_WIDTH + 2*MARGE) x (CAR_HEIGHT + 2*MARGE) pixels à
    zoom 1 ; son centre correspond au centre de la voiture.
    """
    cle = (spec["name"], zoom)
    if cle not in _cache:
        grande = _dessiner(spec["design"], zoom * SURECHANTILLON)
        taille = (int((CAR_WIDTH + 2 * MARGE) * zoom), int((CAR_HEIGHT + 2 * MARGE) * zoom))
        _cache[cle] = pygame.transform.smoothscale(grande, taille)
    return _cache[cle]

