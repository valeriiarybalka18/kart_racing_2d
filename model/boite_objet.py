import pygame
from constants import CAR_HEIGHT, BOITE_RAYON, BOITE_DELAI_REAPPARITION
from model.objet import tirer_objet


class BoiteObjet:
    """Boîte posée sur la piste qui donne un objet à la voiture qui la touche.

    Une fois ramassée, la boîte disparaît puis réapparaît après
    BOITE_DELAI_REAPPARITION secondes.

    Attributes:
        position: Centre de la boîte, en pixels.
        active: False tant que la boîte attend de réapparaître.
        delai: Secondes restantes avant la réapparition.
    """
    rayon = BOITE_RAYON

    def __init__(self, position):
        self.position = pygame.math.Vector2(position)
        self.active = True
        self.delai = 0.0

    def update(self, dt, modele):
        """Fait réapparaître la boîte, ou la donne à une voiture qui la touche."""
        if not self.active:
            self.delai -= dt
            if self.delai <= 0:
                self.active = True
            return
        for voiture in modele.voitures:
            if self.position.distance_to(voiture.position) < self.rayon + CAR_HEIGHT / 2:
                # la boîte casse même si la réserve est pleine, comme un vrai obstacle
                voiture.receive_item(tirer_objet(len(modele.voitures)))
                self.active = False
                self.delai = BOITE_DELAI_REAPPARITION
                return
