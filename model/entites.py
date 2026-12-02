import pygame
from constants import (
    CAR_HEIGHT, DELAI_IMMUNITE_PROPRIETAIRE,
    BANANE_RAYON, BANANE_DUREE_TOUR,
    HUILE_RAYON, HUILE_DUREE_VIE, HUILE_DUREE_GLISSE,
    BOMBE_RAYON, BOMBE_DELAI, BOMBE_RAYON_EXPLOSION, BOMBE_DUREE_TOUR,
    CARAPACE_RAYON, CARAPACE_VITESSE, CARAPACE_VIE, CARAPACE_REBONDS_MAX,
    CARAPACE_DUREE_TOUR,
    CARAPACE_BLEUE_VITESSE, CARAPACE_BLEUE_VIE, CARAPACE_BLEUE_DUREE_TOUR,
    EXPLOSION_DUREE,
)

Vecteur = pygame.math.Vector2


class Entite:
    """Quelque chose posé ou lancé sur la piste (piège, projectile).

    Attributes:
        position: Centre, en pixels.
        proprietaire: Voiture qui l'a posé ou lancé.
        age: Secondes écoulées depuis la création.
        active: Passe à False quand il faut la supprimer du jeu.
    """
    rayon = 10.0  # chaque sous-classe met son propre rayon

    def __init__(self, position, proprietaire):
        self.position = Vecteur(position)
        self.proprietaire = proprietaire
        self.age = 0.0
        self.active = True

    def update(self, dt, modele):
        """Fait vieillir l'entité. Les sous-classes ajoutent leur logique."""
        self.age += dt

    def voitures_touchees(self, modele):
        """Renvoie la liste des voitures qui touchent l'entité."""
        touchees = []
        for voiture in modele.voitures:
            # le propriétaire est épargné juste après la création
            if voiture is self.proprietaire and self.age < DELAI_IMMUNITE_PROPRIETAIRE:
                continue
            if self.position.distance_to(voiture.position) < self.rayon + CAR_HEIGHT / 2:
                touchees.append(voiture)
        return touchees


class BananePosee(Entite):
    """Piège : la première voiture qui la touche fait un tête-à-queue."""
    rayon = BANANE_RAYON

    def update(self, dt, modele):
        super().update(dt, modele)
        touchees = self.voitures_touchees(modele)
        for voiture in touchees:
            voiture.spin_out(BANANE_DUREE_TOUR)
        if touchees:
            self.active = False


class HuilePosee(Entite):
    """Flaque : les voitures qui la traversent glissent."""
    rayon = HUILE_RAYON

    def update(self, dt, modele):
        super().update(dt, modele)
        if self.age >= HUILE_DUREE_VIE:
            self.active = False
        for voiture in self.voitures_touchees(modele):
            voiture.slip(HUILE_DUREE_GLISSE)


class BombePosee(Entite):
    """Explose au contact ou après un délai, et fait tourner les voitures proches."""
    rayon = BOMBE_RAYON

    def update(self, dt, modele):
        super().update(dt, modele)
        if self.age >= BOMBE_DELAI or self.voitures_touchees(modele):
            for voiture in modele.voitures:
                if self.position.distance_to(voiture.position) <= BOMBE_RAYON_EXPLOSION:
                    voiture.spin_out(BOMBE_DUREE_TOUR)
            modele.ajouter_entite(ExplosionEffet(self.position, self.proprietaire))
            self.active = False


class ExplosionEffet(Entite):
    """Souffle de la bombe : purement visuel, disparaît après EXPLOSION_DUREE."""
    rayon = BOMBE_RAYON_EXPLOSION

    def update(self, dt, modele):
        super().update(dt, modele)
        if self.age >= EXPLOSION_DUREE:
            self.active = False


class CarapaceVerteLancee(Entite):
    """Projectile droit devant, qui rebondit sur les murs."""
    rayon = CARAPACE_RAYON

    def __init__(self, position, direction, proprietaire):
        super().__init__(position, proprietaire)
        self.velocity = Vecteur(direction) * CARAPACE_VITESSE
        self.rebonds = 0

    def update(self, dt, modele):
        super().update(dt, modele)
        if self.age >= CARAPACE_VIE:
            self.active = False
            return

        nouvelle = self.position + self.velocity * dt
        tile = modele.circuit.get_tile_at_pixel(nouvelle.x, nouvelle.y)
        if tile is None or tile.terrain.is_wall:
            # mur : on repart dans l'autre sens
            self.velocity = -self.velocity
            self.rebonds += 1
            if self.rebonds > CARAPACE_REBONDS_MAX:
                self.active = False
        else:
            self.position = nouvelle

        touchees = self.voitures_touchees(modele)
        for voiture in touchees:
            voiture.spin_out(CARAPACE_DUREE_TOUR)
        if touchees:
            self.active = False


class CarapaceBleueLancee(Entite):
    """Projectile qui poursuit la voiture en tête (ou l'adversaire le plus proche)."""
    rayon = CARAPACE_RAYON

    def trouver_cible(self, modele):
        """Renvoie la voiture visée, ou None s'il n'y en a pas."""
        if hasattr(modele, "voiture_en_tete"):
            return modele.voiture_en_tete(exclure=self.proprietaire)
        autres = [v for v in modele.voitures if v is not self.proprietaire]
        if len(autres) == 0:
            return None
        return min(autres, key=lambda v: v.position.distance_to(self.position))

    def update(self, dt, modele):
        super().update(dt, modele)
        cible = self.trouver_cible(modele)
        if cible is None or self.age >= CARAPACE_BLEUE_VIE:
            self.active = False
            return

        direction = cible.position - self.position
        if direction.length() > 0:
            self.position += direction.normalize() * CARAPACE_BLEUE_VITESSE * dt

        if self.position.distance_to(cible.position) < self.rayon + CAR_HEIGHT / 2:
            cible.spin_out(CARAPACE_BLEUE_DUREE_TOUR)
            self.active = False
