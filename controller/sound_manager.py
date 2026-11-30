import os
import pygame  # type: ignore[reportMissingImports]

from constants import GameState, MUSIC_DIR, MUSIC_VOLUME


class SoundManager:
    """Gère la musique d'ambiance selon l'état du jeu.

    Une musique pour les menus, une autre pour la course.
    Si le son n'est pas disponible, le jeu continue sans musique.
    """

    MENU_STATES = (GameState.MENU, GameState.MODE_SELECT,
                   GameState.CAR_SELECT, GameState.CIRCUIT_SELECT)
    RACE_STATES = (GameState.RACING, GameState.FINISHED)

    def __init__(self):
        self.enabled = True
        self.muted = False
        self.current_track = None
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            pygame.mixer.music.set_volume(MUSIC_VOLUME)
        except pygame.error:
            self.enabled = False

    def update(self, state: str) -> None:
        """Change de musique si l'état du jeu l'exige."""
        if state in self.MENU_STATES:
            self.play("menu.wav")
        elif state in self.RACE_STATES:
            self.play("race.wav")

    def play(self, filename: str) -> None:
        """Joue une musique en boucle (sans la relancer si elle tourne déjà)."""
        if not self.enabled or filename == self.current_track:
            return
        path = os.path.join(MUSIC_DIR, filename)
        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.play(loops=-1, fade_ms=500)
            self.current_track = filename
        except pygame.error:
            self.current_track = None

    def toggle_mute(self) -> None:
        """Coupe ou remet la musique."""
        if not self.enabled:
            return
        self.muted = not self.muted
        pygame.mixer.music.set_volume(0 if self.muted else MUSIC_VOLUME)
