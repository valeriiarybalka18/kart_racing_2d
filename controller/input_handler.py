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


class InputHandler:
    """Lit l'état du clavier et le convertit en actions du jeu.

    Le lien touche → action de chaque joueur est défini dans MAPPINGS.
    """
    def __init__(self):
        self.mappings = MAPPINGS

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