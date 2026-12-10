import pygame
import sys
from pathlib import Path

MUSIC_DIR = Path(__file__).parent / "audio" / "music"

TRACKS = {
    "campus": MUSIC_DIR / "upbeat.ogg",
    "kunsela": MUSIC_DIR / "scifi.ogg",
    "menu": MUSIC_DIR / "suspense.ogg",
}


class BackgroundAudio:
    def __init__(self):
        self.current_track = None
        self.unlocked = sys.platform != "emscripten"
        self.retry_at = 0

    def unlock(self):
        self.unlocked = True

    def play_for(self, stage):
        if not self.unlocked:
            return

        track = TRACKS.get(stage, MUSIC_DIR / "scifi.ogg")

        if track == self.current_track:
            return

        now = pygame.time.get_ticks()

        if now < self.retry_at:
            return

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()

            pygame.mixer.music.load(str(track))
            pygame.mixer.music.set_volume(0.5)
            pygame.mixer.music.play(-1)

            self.current_track = track
            print(f"Audio playing: {track.name}")

        except Exception as error:
            self.retry_at = now + 3000
            print(f"Audio unavailable: {error}")
