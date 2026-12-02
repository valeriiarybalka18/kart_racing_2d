import pygame
import math
from constants import (
    CAR_ACCELERATION, CAR_WIDTH, CAR_HEIGHT, TILE_SIZE, CAR_WHEELBASE, CAR_MAX_REVERSE, CAR_AIR_DRAG, CAR_STOP_THRESHOLD,
    CAR_BRAKE_FORCE, CAR_REVERSE_ACCELERATION, CAR_MAX_STEERING_ANGLE, CAR_STEERING_RATE, CAR_STEERING_RECENTER_RATE, A_LAT_MAX, DRIFT_FRICTION_SCALE,
    CAR_DRAG_FACTOR, DRIFT_EXIT_LATERAL_SPEED,WALL_RESTITUTION,
    BOOST_ACCELERATION, BOOST_SPEED_FACTOR, SPIN_RATE, SPIN_BRAKING, SLIP_GRIP_FACTOR, SLIP_WOBBLE, ROULETTE_DUREE
)
from model.car_sprites import car_sprite


class Car:
    """Voiture : état physique, commandes et image.

    Les commandes (accelerate, brake, steer_left, steer_right) posent des
    intentions ; update(dt, terrain) les consomme puis les remet à zéro.
    Angles en degrés (0° = vers la droite, positif = vers la gauche),
    vitesses en px/s, accélérations en px/s².

    Attributes:
        position: Centre de la voiture, en pixels.
        velocity: Vecteur vitesse, en px/s.
        orientation: Direction du nez, en degrés.
        steering_angle: Angle des roues avant, en degrés.
        is_drifting: True pendant un dérapage.
        acceleration: Intention d'accélération de la frame, en px/s².
        steering_input: Intention de direction (-1 droite, 0 rien, +1 gauche).
        start_position: Point de départ, utilisé pour les retours.
        start_orientation: Orientation de départ, en degrés.
        sprite: Image de base, avant rotation.
    """
    def __init__(self, start_col: int, start_row: int,
                    orientation: float, color: tuple = (255, 0, 0), spec: dict | None = None):
        """Place la voiture au centre de la case de départ, à l'arrêt.

        Args:
            start_col: Colonne de la case de départ.
            start_row: Ligne de la case de départ.
            orientation: Orientation de départ, en degrés.
            color: Couleur de la voiture (RGB).
            spec: Modèle de voiture (un élément de CARS), ou None pour la voiture de base.
            """
        start_x = start_col * TILE_SIZE + TILE_SIZE // 2
        start_y = start_row * TILE_SIZE + TILE_SIZE // 2
        self.color = color
        self.spec = spec
        self._init_caracteristiques()
        self.sprite = self.build_sprite()
        self.position = pygame.math.Vector2(start_x, start_y)
        self.velocity = pygame.math.Vector2() #px/s
        self.orientation:float = orientation
        self.steering_angle:float = 0.0
        self.is_drifting:bool = False
        self.acceleration:float = 0.0 #px/s^2
        self.steering_input:int = 0 #-1:droite, 0:rien, +1:gauche
        self.start_postion=pygame.math.Vector2(start_x, start_y)
        self.start_orientation=orientation
        self.laps_done = 0           # tours terminés
        self.next_checkpoint = 0     # prochain checkpoint à atteindre
        self.lap_started = False     # a déjà franchi la ligne une première fois ?
        self._init_effets()

    def accelerate(self) -> None:
        """Demande d'accélérer pour la frame courante (intention)."""

        self.acceleration = self.engine_acceleration

    @property
    def forward(self) -> pygame.math.Vector2 :
        """Vecteur unitaire qui pointe vers l'avant de la voiture."""
        return pygame.math.Vector2(1,0).rotate(-self.orientation)

    @property
    def longitudinal_speed(self) -> float:
        """Vitesse projetée sur l'avant, en px/s (négative en marche arrière)."""

        return self.velocity.dot(self.forward)

    @property
    def lateral(self) -> pygame.math.Vector2:
        """Vecteur unitaire qui pointe vers la gauche de la voiture."""
        return pygame.math.Vector2(1,0).rotate(-self.orientation-90)

    @property
    def lateral_speed(self) -> float:
        """Vitesse de glissade projetée sur la gauche, en px/s.

        Positive si la voiture glisse vers sa gauche, négative vers sa droite.
        """
        return self.velocity.dot(self.lateral)

    def _update_drift_state(self, grip_threshold) :
        """Décide si la voiture dérape.

        Calcule la sollicitation latérale demandée par le virage, puis la
        compare au seuil d'adhérence du terrain. Le dérapage commence quand
        elle le dépasse et ne s'arrête que lorsqu'elle repasse sous le seuil
        et que la glissade est devenue faible.

        Args:
            grip_threshold: Seuil d'adhérence du terrain sous la voiture.
        """
        s = self.longitudinal_speed*self.longitudinal_speed*abs(math.tan(math.radians(self.steering_angle)))/(CAR_WHEELBASE*A_LAT_MAX)
        was_drifting=self.is_drifting
        if self.is_drifting:
            if s<grip_threshold and abs(self.lateral_speed)<DRIFT_EXIT_LATERAL_SPEED:
                self.is_drifting=False
        else:
            self.is_drifting=(s>grip_threshold)
        

    def brake(self) -> None:
        """Freine si la voiture avance, sinon enclenche la marche arrière.

        Ne modifie que l'intention d'accélération ; la vitesse en marche
        arrière est bornée plus tard par CAR_MAX_REVERSE.
        """
        if self.longitudinal_speed > 0:
            self.acceleration = -CAR_BRAKE_FORCE
        else:
            self.acceleration = -CAR_REVERSE_ACCELERATION

    def _update_steering(self, dt:float) ->None:
        """Met à jour l'angle de braquage, ou le recentre vers 0 sans commande.

        Args:
            dt: Pas de temps, en secondes.
        """
        if self.steering_input != 0:
            self.steering_angle = max(-CAR_MAX_STEERING_ANGLE*self.handling, min(self.steering_angle+self.steering_input*CAR_STEERING_RATE*self.handling*dt,CAR_MAX_STEERING_ANGLE*self.handling))
        else:
            step = CAR_STEERING_RECENTER_RATE*self.handling*dt
            if abs(self.steering_angle)<=step:
                self.steering_angle = 0
            elif self.steering_angle >0:
                self.steering_angle -= step
            elif self.steering_angle < 0:
                self.steering_angle += step

    def _update_orientation(self, dt:float) -> None:
        """Fait pivoter la voiture selon le modèle bicyclette.

        La rotation dépend de la vitesse avant, de l'empattement et de
        l'angle de braquage.

        Args:
            dt: Pas de temps, en secondes.
        """
        self.orientation += math.degrees((self.longitudinal_speed / CAR_WHEELBASE)*math.tan(math.radians(self.steering_angle)))*dt

    def _apply_forces(self, dt:float, traction : float, drag_factor : float) ->None:
        """Applique la poussée du moteur, la traînée et le seuil d'arrêt.

        Args:
            dt: Pas de temps, en secondes.
            traction: Part de la poussée transmise au sol par le terrain.
            drag_factor: Multiplicateur de traînée propre au terrain.
        """
        self.velocity += self.forward*self.acceleration*dt*traction #ajout d'acceleration en fonction du terrain
        self.velocity -= (self.air_drag()*drag_factor)*self.velocity*dt #frottement de l'air
        if self.acceleration==0 and self.velocity.length()<CAR_STOP_THRESHOLD:
            self.velocity=pygame.math.Vector2()

    def _apply_grip(self, dt:float, drift_friction) -> None:
        """Gère l'adhérence : supprime ou amortit la vitesse latérale.

        Sans dérapage, la vitesse est alignée sur l'avant (marche arrière
        bornée). En dérapage, la vitesse latérale est conservée et décroît
        selon le frottement de dérapage du terrain.

        Args:
            dt: Pas de temps, en secondes.
            drift_friction: Frottement de dérapage du terrain.
        """
        if not self.is_drifting :
            self.velocity = self.forward*max(-CAR_MAX_REVERSE,self.longitudinal_speed)
            return
        avant = max(-CAR_MAX_REVERSE, self.longitudinal_speed)
        cote = self.lateral_speed
        cote -= drift_friction*DRIFT_FRICTION_SCALE*cote*dt
        self.velocity = self.forward*avant+self.lateral*cote

    def _reset_inputs(self) -> None:
        """Réinitialise les intentions de commande pour la frame suivante."""
        self.acceleration = 0
        self.steering_input = 0

    def update(self, dt:float, terrain) -> None:
        """Fait avancer la physique de la voiture d'un pas de temps.

    Enchaîne braquage, rotation, état de dérapage, forces, adhérence et
    déplacement, puis réinitialise les commandes. Sur un terrain vide, la
    voiture n'est pas mise à jour.

    Args:
        dt: Pas de temps, en secondes.
        terrain: Terrain sous la voiture (traction, grip_threshold,
            drift_friction, is_void, sol), ou None pour un terrain neutre.
    """
        self._update_timers(dt)
        if terrain is None:
            traction = 1.0
            drag_factor = 1.0
            grip_threshold = 1.0
            drift_friction = 1.4
            is_void = False
        else :
            traction = terrain.traction
            drag_factor = CAR_DRAG_FACTOR.get(terrain.sol,1.0)
            grip_threshold=terrain.grip_threshold
            drift_friction = terrain.drift_friction
            is_void = terrain.is_void
        if is_void :
            self._reset_inputs()
            return
        if self.spin_timer > 0:
            self._update_spin(dt)
            return
        traction, grip_threshold, drift_friction = self._terrain_grip(traction, grip_threshold, drift_friction)
        self._update_steering(dt)
        self._update_orientation(dt)
        if self.slip_timer > 0:
            self.orientation += SLIP_WOBBLE*math.sin(self.effect_time*14)*dt
        self._update_drift_state(grip_threshold)
        self._apply_boost(dt, traction)
        self._apply_forces(dt, traction, drag_factor)
        self._apply_grip(dt, drift_friction) 
        self.position += self.velocity*dt
        self._reset_inputs()

    def build_sprite(self) -> pygame.Surface:
        if self.spec is not None:
            return car_sprite(self.spec)
        w, h = CAR_WIDTH, CAR_HEIGHT
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        cy = h // 2

        # teinte plus sombre de la couleur choisie (contours, ailerons)
        dark = tuple(int(c * 0.55) for c in self.color)
        tire = (20, 20, 20)
        hub = (140, 140, 150)

        # --- roues arrière : larges (vers la gauche du sprite) ---
        for y in (0, h - 8):
            pygame.draw.rect(surf, tire, (5, y, 16, 8), border_radius=3)
            pygame.draw.rect(surf, hub, (11, y + 2, 4, 4), border_radius=2)

        # --- roues avant : plus fines (vers la droite) ---
        for y in (1, h - 8):
            pygame.draw.rect(surf, tire, (38, y, 12, 7), border_radius=3)
            pygame.draw.rect(surf, hub, (42, y + 2, 4, 3), border_radius=1)

        # --- carrosserie : large derrière, effilée devant ---
        body = [(3, 8), (34, 6), (w - 3, 13), (w - 3, h - 13), (34, h - 6), (3, h - 8)]
        pygame.draw.polygon(surf, self.color, body)
        pygame.draw.polygon(surf, dark, body, 2)

        # --- aileron arrière (côté gauche) ---
        pygame.draw.rect(surf, dark, (0, 5, 5, h - 10), border_radius=2)

        # --- aileron avant (côté droit) ---
        pygame.draw.rect(surf, dark, (w - 5, 8, 4, h - 16), border_radius=2)

        # --- bande blanche sur le capot ---
        pygame.draw.rect(surf, (255, 255, 255), (38, cy - 1, 13, 2))

        # --- phares avant ---
        for y in (11, h - 15):
            pygame.draw.rect(surf, (255, 240, 150), (w - 7, y, 3, 4), border_radius=1)

        # --- cockpit et casque du pilote ---
        pygame.draw.ellipse(surf, (30, 30, 40), (19, 10, 17, h - 20))
        pygame.draw.circle(surf, (235, 235, 235), (27, cy), 4)

        return surf

    def get_rotated_sprite(self) -> tuple[pygame.Surface, pygame.Rect]:
        """Renvoie l'image tournée selon l'orientation, avec son rectangle.

    Returns:
        Le couple (image tournée, rectangle centré sur la position).
    """
        rotated = pygame.transform.rotate(self.sprite, self.orientation)
        rect = rotated.get_rect(center=(int(self.position.x), int(self.position.y)))
        return rotated, rect

    def steer_right(self) -> None:
        """Demande de tourner à droite pour la frame courante (intention)."""
        self.steering_input = -1
        
    def steer_left(self) -> None:
        """Demande de tourner à gauche pour la frame courante (intention)."""
        self.steering_input = 1
        
    def teleport(self, pos : pygame.math.Vector2, orientation : float | None =None) -> None:
        """Replace la voiture et arrête tout mouvement.

    Remet à zéro la vitesse, l'accélération, la direction et le dérapage.

    Args:
        pos: Nouvelle position, en pixels.
        orientation: Nouvelle orientation en degrés, ou None pour la garder.
    """

        self.position = pygame.math.Vector2(pos)
        self.velocity = pygame.math.Vector2()
        self.acceleration = 0.0
        self.steering_input = 0
        self.steering_angle = 0.0
        self.is_drifting = False
        self.boost_timer = 0.0
        self.spin_timer = 0.0
        self.slip_timer = 0.0
        if orientation is not None:
            self.orientation = orientation

    def apply_boost(self, amount : float) -> None:
        """Ajoute une impulsion de vitesse dans le sens du nez.

    Args:
        amount: Vitesse ajoutée, en px/s.
    """
        self.velocity += self.forward*amount
    def coins(self):
        demi_longueur = CAR_WIDTH / 2
        demi_largeur = CAR_HEIGHT / 2
        avant_gauche = self.position + self.forward * demi_longueur + self.lateral * demi_largeur
        avant_droit = self.position + self.forward * demi_longueur - self.lateral * demi_largeur    
        arriere_gauche = self.position - self.forward * demi_longueur + self.lateral * demi_largeur
        arriere_droit = self.position - self.forward * demi_longueur - self.lateral * demi_largeur
        return [avant_gauche, avant_droit, arriere_droit, arriere_gauche]
    
    def bounce(self):
        return self.velocity*(-WALL_RESTITUTION)

    def points_de_controle(self):
        """Points testés contre les murs : les 4 coins + 5 points sur l'axe de la voiture.

        Les coins seuls ne suffisent pas : un petit obstacle (pilier de 2 cases)
        peut passer entre deux coins et la voiture reste à cheval dessus.
        Les points de l'axe sont espacés de moins d'une case (15 px).
        """
        points = self.coins()
        for i in range(5):
            points.append(self.position + self.forward * ((i / 4 - 0.5) * CAR_WIDTH))
        return points

    # --- Caractéristiques du modèle de voiture ---
    def _init_caracteristiques(self) -> None:
        """Lit les stats du modèle choisi (voir CARS).

        Sans modèle, la voiture garde les valeurs de base : CAR_ACCELERATION et
        une vitesse max telle que la traînée vaut CAR_AIR_DRAG.
        """
        if self.spec is None:
            self.engine_acceleration = CAR_ACCELERATION
            self.max_speed = CAR_ACCELERATION / CAR_AIR_DRAG
            self.handling = 1.0
            self.grip = 1.0
            self.mass = 1.0
        else:
            stats = self.spec["stats"]
            self.engine_acceleration = stats["acceleration"]
            self.max_speed = stats["vitesse_max"]
            self.handling = stats["maniabilite"]
            self.grip = stats["adherence"]
            self.mass = stats["masse"]

    def air_drag(self) -> float:
        """Coefficient de frottement de l'air : la voiture plafonne à sa vitesse max.

        Pendant un boost, la poussée et la vitesse max sont augmentées.
        """
        if self.boost_timer > 0:
            return (self.engine_acceleration + BOOST_ACCELERATION) / (self.max_speed * BOOST_SPEED_FACTOR)
        return self.engine_acceleration / self.max_speed

    def _terrain_grip(self, traction, grip_threshold, drift_friction):
        """Adapte les valeurs du terrain à l'adhérence de la voiture (et à l'huile)."""
        if traction < 1:
            traction = traction ** (1 / self.grip)
        grip_threshold = grip_threshold * self.grip
        drift_friction = drift_friction * self.grip
        if self.slip_timer > 0:
            grip_threshold = grip_threshold * SLIP_GRIP_FACTOR
            drift_friction = drift_friction * SLIP_GRIP_FACTOR
        return traction, grip_threshold, drift_friction

    # --- Effets (boost, objets) ---
    def _init_effets(self) -> None:
        self.boost_timer = 0.0       # secondes de boost restantes
        self.spin_timer = 0.0        # tête-à-queue
        self.slip_timer = 0.0        # glissade (huile)
        self.star_timer = 0.0        # étoile (invincible)
        self.effect_time = 0.0
        self.objet = None            # objet en réserve
        self.roulette = 0.0          # tirage animé de la boîte
        # point de retour après une chute dans l'eau (dernier checkpoint franchi)
        self.reprise_position = pygame.math.Vector2(self.start_postion)
        self.reprise_orientation = self.start_orientation

    def _update_timers(self, dt: float) -> None:
        self.effect_time += dt
        self.boost_timer = max(0.0, self.boost_timer - dt)
        self.spin_timer = max(0.0, self.spin_timer - dt)
        self.slip_timer = max(0.0, self.slip_timer - dt)
        self.star_timer = max(0.0, self.star_timer - dt)
        self.roulette = max(0.0, self.roulette - dt)

    def _apply_boost(self, dt: float, traction: float) -> None:
        """Poussée du boost ; elle pousse même si le joueur n'accélère pas."""
        if self.boost_timer <= 0:
            return
        poussee = BOOST_ACCELERATION
        if self.acceleration == 0:
            poussee += self.engine_acceleration
        self.velocity += self.forward*poussee*dt*traction

    def _update_spin(self, dt: float) -> None:
        """Tête-à-queue : la voiture tourne sur elle-même et freine."""
        self.orientation += SPIN_RATE*dt
        self.velocity -= self.velocity*min(1.0, SPIN_BRAKING*dt)
        self.steering_angle = 0.0
        self.is_drifting = False
        self.position += self.velocity*dt
        self._reset_inputs()

    def start_boost(self, duration: float, impulse: float = 0.0) -> None:
        """Démarre ou prolonge un boost ; l'impulsion n'est donnée qu'au début."""
        if self.boost_timer <= 0 and impulse:
            self.apply_boost(impulse)
        self.boost_timer = max(self.boost_timer, duration)

    def spin_out(self, duration: float) -> None:
        """Tête-à-queue (banane, carapace, bombe), sauf sous étoile."""
        if self.star_timer > 0:
            return
        self.spin_timer = max(self.spin_timer, duration)
        self.boost_timer = 0.0

    def slip(self, duration: float) -> None:
        """Glissade (huile), sauf sous étoile."""
        if self.star_timer > 0:
            return
        self.slip_timer = max(self.slip_timer, duration)

    def activate_star(self, duration: float) -> None:
        """Étoile : invincible et boostée."""
        self.star_timer = duration
        self.spin_timer = 0.0
        self.slip_timer = 0.0
        self.start_boost(duration)

    def receive_item(self, objet) -> bool:
        """Prend un objet si la réserve est vide."""
        if self.objet is not None:
            return False
        self.objet = objet
        self.roulette = ROULETTE_DUREE
        return True

    def can_use_item(self) -> bool:
        return self.objet is not None and self.roulette <= 0 and self.spin_timer <= 0

    @property
    def is_boosting(self) -> bool:
        return self.boost_timer > 0

    @property
    def is_spinning(self) -> bool:
        return self.spin_timer > 0

    @property
    def is_invincible(self) -> bool:
        return self.star_timer > 0

    def set_reprise(self, position, orientation: float) -> None:
        """Mémorise le point où la voiture repart si elle tombe dans l'eau."""
        self.reprise_position = pygame.math.Vector2(position)
        self.reprise_orientation = orientation
