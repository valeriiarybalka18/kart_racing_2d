import pygame


# Un dictionnaire de touches par joueur : index 0 = joueur 1, index 1 = joueur 2
MAPPINGS = [
    {   # Joueur 1 : flèches
        pygame.K_UP:    "accelerate",
        pygame.K_DOWN:  "brake",
        pygame.K_RIGHT: "steer_right",
        pygame.K_LEFT:  "steer_left",
    },
    {   # Joueur 2 : Z Q S D
        pygame.K_z: "accelerate",
        pygame.K_s: "brake",
        pygame.K_d: "steer_right",
        pygame.K_q: "steer_left",
    },
]

# Touches d'utilisation d'objet (appui ponctuel, pas maintenu)
ITEM_KEYS = [
    (pygame.K_SPACE, pygame.K_RSHIFT, pygame.K_RCTRL),   # Joueur 1
    (pygame.K_LSHIFT, pygame.K_LCTRL),                   # Joueur 2
]


class InputHandler:
    """Lit l'état du clavier et le convertit en actions du jeu.

    Le lien touche → action de chaque joueur est défini dans MAPPINGS.
    """
    def __init__(self):
        self.mappings = MAPPINGS
        self.item_keys = ITEM_KEYS

    def item_player(self, key: int) -> int | None:
        """Renvoie le joueur (0 ou 1) qui utilise un objet avec cette touche, sinon None."""
        for player, keys in enumerate(self.item_keys):
            if key in keys:
                return player
        return None

    def get_inputs(self, player: int = 0) -> dict:
        """Retourne les actions demandées par un joueur.

        Args:
            player: 0 pour le joueur 1, 1 pour le joueur 2.

        Returns:
            Dictionnaire {nom_action: bool} où True signifie que la touche
            associée est maintenue à cet instant.
        """
        mapping = self.mappings[player]
        keys = pygame.key.get_pressed()
        p = {action: False for action in mapping.values()}

        for key, action in mapping.items():
            if keys[key]:
                p[action] = True

        return p