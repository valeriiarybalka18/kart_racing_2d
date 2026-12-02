from constants import (GameState, GRID_ROWS, GRID_COLS, CIRCUITS, CARS,
                       FLOOR_TYPE, TOTAL_LAPS, COUNTDOWN_SECONDS,
                       TILE_SIZE, CHECKPOINT_ROAD, CHECKPOINT_MARGIN,
                       START_LANE_SPACING, CAR_COLLISION_RESTITUTION,
                       BOOST_PAD_DURATION, BOOST_PAD_IMPULSE, BANANE_DUREE_TOUR)

from model.car import Car
from model.circuit import Circuit
from model.road_tile import RoadTile
from model.terrain import Terrain
from model.boite_objet import BoiteObjet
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
        self.boites: list[BoiteObjet] = []   # boîtes à objets du circuit
        self.entites: list = []              # pièges et projectiles en jeu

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
            self.checkpoints = [self._build_checkpoint(info["layout"], *cp,
                                                       info.get("route", CHECKPOINT_ROAD),
                                                       info.get("marge_max", CHECKPOINT_MARGIN))
                                for cp in info["checkpoints"]]
            color = CARS[self.player_cars[0]]["color"]
            self.cars = []
            for player in range(self.nb_players):
                color = CARS[self.player_cars[player]]["color"]
                self.spawn_car(info["start_col"], info["start_row"],
                            info["start_orientation"], color, CARS[self.player_cars[player]])
            self._placer_cote_a_cote(info)
            self.countdown = COUNTDOWN_SECONDS
            self.winner = None
            self.race_time = 0.0
            self.boites = [BoiteObjet(p) for p in self._item_box_positions(info)]
            self.entites = []

    @staticmethod
    def _build_checkpoint(layout, col: int, row: int, axis: str,
                          route: str = CHECKPOINT_ROAD, marge_max: int = CHECKPOINT_MARGIN):
        """Construit un checkpoint (p1, p2) en pixels, ajusté à la largeur de la route.

        Part de la case (col, row) et s'étend tant que les cases voisines sont
        de la route, puis ajoute CHECKPOINT_MARGIN cases de chaque côté.
        """
        def is_road(c, r):
            return (0 <= r < len(layout) and 0 <= c < len(layout[0])
                    and layout[r][c] in route)

        dc, dr = (0, 1) if axis == "v" else (1, 0)
        start = 0
        while is_road(col + (start - 1) * dc, row + (start - 1) * dr):
            start -= 1
        end = 0
        while is_road(col + (end + 1) * dc, row + (end + 1) * dr):
            end += 1
        start -= max(CHECKPOINT_MARGIN, GameModel._bas_cote(layout, col + start * dc, row + start * dr,
                                                            -dc, -dr, route, marge_max))
        end += 1 + max(CHECKPOINT_MARGIN, GameModel._bas_cote(layout, col + end * dc, row + end * dr,
                                                              dc, dr, route, marge_max))
        center = pygame.math.Vector2(col + 0.5, row + 0.5)
        if axis == "v":
            p1 = pygame.math.Vector2(center.x, row + start)
            p2 = pygame.math.Vector2(center.x, row + end)
        else:
            p1 = pygame.math.Vector2(col + start, center.y)
            p2 = pygame.math.Vector2(col + end, center.y)
        return p1 * TILE_SIZE, p2 * TILE_SIZE

    def spawn_car(self, start_col, start_row, orientation, color, spec=None) -> None:
        self.cars.append(Car(start_col, start_row, orientation, color, spec))
        


    def _toucher_mur(self, car: Car) -> bool:
        for coin in car.points_de_controle():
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
        self._resoudre_collisions()
        self._update_objets(dt)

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
        self._memoriser_reprise(car, car.position - old_pos)
        car.next_checkpoint = (car.next_checkpoint + 1) % len(self.checkpoints)

    def _update_car(self, car: Car, dt: float) -> bool:
        """Fait avancer la voiture. Renvoie False si elle a été téléportée."""
        tile = self.circuit.get_tile_at_pixel(car.position.x, car.position.y)
        if tile is None or tile.terrain.is_void:
            car.teleport(car.reprise_position, car.reprise_orientation)
            return False  # téléportée : pas de franchissement à vérifier
        if tile.terrain.is_boost:
            car.start_boost(BOOST_PAD_DURATION, BOOST_PAD_IMPULSE)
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
        self.boites = []
        self.entites = []

    @property
    def voitures(self) -> list[Car]:
        """Alias utilisé par les objets et entités (entites.py, boite_objet.py)."""
        return self.cars

    # --- Construction du circuit (ajouts) ---
    @staticmethod
    def _bas_cote(layout, col: int, row: int, dc: int, dr: int,
                  route: str, marge_max: int) -> int:
        """Cases de bas-côté praticable ajoutées au bout d'un checkpoint.

        Avance hors de la route dans la direction (dc, dr), au plus marge_max
        cases : s'arrête devant un mur ou le vide, et garde 3 cases d'écart avec
        une autre portion de route. Avec marge_max = CHECKPOINT_MARGIN (circuits
        1 et 2), le checkpoint reste exactement comme avant.
        """
        for k in range(1, marge_max + 1):
            c, r = col + k * dc, row + k * dr
            if not (0 <= r < len(layout) and 0 <= c < len(layout[0])):
                return k - 1
            lettre = layout[r][c]
            if lettre in route:
                return max(0, k - 3)
            if FLOOR_TYPE[lettre] in ("Mur", "Vide"):
                return k - 1
        return marge_max

    @staticmethod
    def _road_span(layout, col: int, row: int, axis: str, route: str = CHECKPOINT_ROAD):
        """Étendue de la route autour de la case (col, row) : (debut, fin) en cases."""
        def is_road(c, r):
            return (0 <= r < len(layout) and 0 <= c < len(layout[0])
                    and layout[r][c] in route)

        dc, dr = (0, 1) if axis == "v" else (1, 0)
        start = 0
        while is_road(col + (start - 1) * dc, row + (start - 1) * dr):
            start -= 1
        end = 0
        while is_road(col + (end + 1) * dc, row + (end + 1) * dr):
            end += 1
        return start, end

    def _placer_cote_a_cote(self, info) -> None:
        """Place les voitures côte à côte sur la grille de départ (joueur 1 à droite)."""
        droite = pygame.math.Vector2(1, 0).rotate(-info["start_orientation"] + 90)
        nb = len(self.cars)
        for i, car in enumerate(self.cars):
            car.position += droite * (START_LANE_SPACING * ((nb - 1) / 2 - i))
            car.start_postion = pygame.math.Vector2(car.position)
            car.reprise_position = pygame.math.Vector2(car.position)

    @staticmethod
    def _item_box_positions(info) -> list[pygame.math.Vector2]:
        """Répartit 2 à 4 boîtes sur la largeur de la route pour chaque ligne de item_lines."""
        positions = []
        for col, row, axis in info.get("item_lines", []):
            start, end = GameModel._road_span(info["layout"], col, row, axis,
                                              info.get("route", CHECKPOINT_ROAD))
            width = end - start + 1
            count = max(2, min(4, width // 3))
            for k in range(count):
                offset = start + (k + 0.5) * width / count
                if axis == "v":
                    tile = pygame.math.Vector2(col + 0.5, row + offset)
                else:
                    tile = pygame.math.Vector2(col + offset, row + 0.5)
                positions.append(tile * TILE_SIZE)
        return positions

    # --- Collisions entre voitures ---
    @staticmethod
    def _chevauchement(a: Car, b: Car):
        """Test des axes séparateurs entre les rectangles des deux voitures.

        Renvoie (normale, profondeur) si elles se chevauchent (normale de a
        vers b), sinon None.
        """
        coins_a, coins_b = a.coins(), b.coins()
        meilleur = None
        for axe in (a.forward, a.lateral, b.forward, b.lateral):
            proj_a = [p.dot(axe) for p in coins_a]
            proj_b = [p.dot(axe) for p in coins_b]
            recouvrement = min(max(proj_a), max(proj_b)) - max(min(proj_a), min(proj_b))
            if recouvrement <= 0:
                return None
            if meilleur is None or recouvrement < meilleur[1]:
                meilleur = (axe, recouvrement)
        normale, profondeur = meilleur
        if (b.position - a.position).dot(normale) < 0:
            normale = -normale
        return normale, profondeur

    def _resoudre_collisions(self) -> None:
        for i in range(len(self.cars)):
            for j in range(i + 1, len(self.cars)):
                self._resoudre_collision(self.cars[i], self.cars[j])

    def _resoudre_collision(self, a: Car, b: Car) -> None:
        """Sépare deux voitures qui se touchent et les fait rebondir selon leur masse."""
        contact = self._chevauchement(a, b)
        if contact is None:
            return
        normale, profondeur = contact
        masse_totale = a.mass + b.mass
        ancienne_a, ancienne_b = pygame.math.Vector2(a.position), pygame.math.Vector2(b.position)
        a.position -= normale * profondeur * (b.mass / masse_totale)
        b.position += normale * profondeur * (a.mass / masse_totale)
        # une voiture ne doit pas être poussée dans un mur : l'autre recule à sa place
        if self._toucher_mur(a):
            a.position = ancienne_a
            b.position = ancienne_b + normale * profondeur
        if self._toucher_mur(b):
            b.position = ancienne_b
            if not self._toucher_mur(a):
                a.position = ancienne_a - normale * profondeur
                if self._toucher_mur(a):
                    a.position = ancienne_a
        vitesse_relative = (b.velocity - a.velocity).dot(normale)
        if vitesse_relative < 0:
            impulsion = -(1 + CAR_COLLISION_RESTITUTION) * vitesse_relative / (1 / a.mass + 1 / b.mass)
            a.velocity -= normale * (impulsion / a.mass)
            b.velocity += normale * (impulsion / b.mass)
            a.is_drifting = True
            b.is_drifting = True
        # une voiture sous étoile fait tourner l'autre
        if a.is_invincible and not b.is_invincible:
            b.spin_out(BANANE_DUREE_TOUR)
        elif b.is_invincible and not a.is_invincible:
            a.spin_out(BANANE_DUREE_TOUR)

    # --- Objets ---
    def ajouter_entite(self, entite) -> None:
        """Pose un piège ou lance un projectile sur la piste."""
        self.entites.append(entite)

    def utiliser_objet(self, player: int) -> None:
        """Le joueur utilise l'objet qu'il a en réserve (s'il en a un)."""
        if self.state != GameState.RACING or self.countdown > 0 or player >= len(self.cars):
            return
        car = self.cars[player]
        if not car.can_use_item():
            return
        objet = car.objet
        car.objet = None
        objet.utiliser(car, self)

    def _update_objets(self, dt: float) -> None:
        for boite in self.boites:
            boite.update(dt, self)
        for entite in list(self.entites):   # copie : une bombe peut créer une explosion
            entite.update(dt, self)
        self.entites = [e for e in self.entites if e.active]

    # --- Classement (cible de la carapace bleue) ---
    def progression(self, car: Car):
        """Avancement dans la course : checkpoints franchis, puis distance au suivant."""
        n = len(self.checkpoints)
        if not car.lap_started or n == 0:
            franchis = 0
        elif car.next_checkpoint == 0:
            franchis = (car.laps_done + 1) * n
        else:
            franchis = car.laps_done * n + car.next_checkpoint
        distance = 0.0
        if n:
            p1, p2 = self.checkpoints[car.next_checkpoint]
            distance = car.position.distance_to((p1 + p2) / 2)
        return franchis, -distance

    def voiture_en_tete(self, exclure: Car | None = None) -> Car | None:
        """Voiture la plus avancée, sans compter `exclure`."""
        autres = [car for car in self.cars if car is not exclure]
        if not autres:
            return None
        return max(autres, key=self.progression)

    # --- Reprise après une chute dans l'eau ---
    def _memoriser_reprise(self, car: Car, deplacement) -> None:
        """Le checkpoint qui vient d'être franchi devient le point de reprise.

        La voiture repartira du centre de la route à cet endroit, 1,5 case
        plus loin, dans le sens où elle roulait (arrondi au quart de tour).
        """
        if deplacement.length_squared() == 0:
            return
        info = CIRCUITS[self.selected_circuit]
        col, row, axis = info["checkpoints"][car.next_checkpoint]
        start, end = GameModel._road_span(info["layout"], col, row, axis,
                                          info.get("route", CHECKPOINT_ROAD))
        milieu = (start + end + 1) / 2
        if axis == "v":
            centre = pygame.math.Vector2(col + 0.5, row + milieu)
        else:
            centre = pygame.math.Vector2(col + milieu, row + 0.5)
        angle = round(pygame.math.Vector2(1, 0).angle_to(pygame.math.Vector2(deplacement.x, -deplacement.y)) / 90) * 90
        direction = pygame.math.Vector2(1, 0).rotate(-angle)
        car.set_reprise(centre * TILE_SIZE + direction * TILE_SIZE * 1.5, angle % 360)
