from pathlib import Path
import pygame

from UI.theme import Theme, GOLD, IVORY, MUTED
from UI.cinematic import Cinematic


class MainMenu:
    def __init__(self, display, gameStateManager):
        self.display = display
        self.gameStateManager = gameStateManager
        self.width, self.height = display.get_size()

        self.theme = Theme(display)
        self.cinematic = Cinematic(display)

        self.buttons = {
            "play": pygame.Rect(80, 350, 440, 62),
            "rules": pygame.Rect(80, 430, 440, 62),
            "quit": pygame.Rect(80, 510, 440, 62)
        }

        self.labels = {
            "play": "MULTIPLAYER",
            "rules": "HOW TO PLAY",
            "quit": "EXIT GAME"
        }

        self.order = list(self.buttons)
        self.selected = 0
        self.keyboard_mode = True

        self.animations = {
            name: 0.0 for name in self.buttons
        }

        self.message = ""

        path = (
            Path(__file__).resolve().parent.parent
            / "assets"
            / "cinematic_campus.png"
        )

        self.artwork = None

        if path.exists():
            image = pygame.image.load(str(path)).convert()

            self.artwork = pygame.transform.smoothscale(
                image, (self.width, self.height)
            )

        self.cached_background = (
            self.artwork if self.artwork is not None
            else self.cinematic.background
        ).copy().convert()

        self.cached_background.blit(
            self.cinematic.shade, (0, 0)
        )

        self.fade = pygame.Surface(display.get_size())
        self.fade.fill((0, 0, 0))
        self.started = None

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.keyboard_mode = False

        elif event.type == pygame.KEYDOWN:
            self.keyboard_mode = True

            if event.key in (pygame.K_UP, pygame.K_w):
                self.selected = (
                    self.selected - 1
                ) % len(self.order)

            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected = (
                    self.selected + 1
                ) % len(self.order)

            elif event.key in (
                pygame.K_RETURN, pygame.K_SPACE
            ):
                return self.button_clicked(
                    self.order[self.selected]
                )

        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                for name, rect in self.buttons.items():
                    if rect.collidepoint(event.pos):
                        return self.button_clicked(name)

        return True

    def button_clicked(self, name):
        self.message = ""

        if name == "play":
            self.gameStateManager.set_state(
                "multiplayer_menu"
            )

        elif name == "rules":
            self.message = "How to Play guide coming soon."

        elif name == "quit":
            return False

        return True

    def run(self):
        t = self.theme
        c = self.cinematic

        if self.started is None:
            self.started = pygame.time.get_ticks()

        self.display.blit(self.cached_background, (0, 0))

        c.draw_particles()

        t.text(
            "A   C A M P U S   A D V E N T U R E",
            (115, 60), t.label, GOLD
        )

        c.ornament(85, 105, 425)

        c.metallic_text("CAMPUS", (76, 120))
        c.metallic_text("CAPERS", (76, 215))

        c.ornament(85, 320, 425)

        mouse = pygame.mouse.get_pos()

        for index, name in enumerate(self.order):
            rect = self.buttons[name]

            active = (
                index == self.selected
                if self.keyboard_mode
                else rect.collidepoint(mouse)
            )

            target = float(active)

            self.animations[name] += (
                target - self.animations[name]
            ) * 0.14

            c.button(
                rect,
                self.labels[name],
                name,
                self.animations[name]
            )

        if self.message:
            t.text(
                self.message, (80, 600),
                t.small, GOLD
            )

        c.ornament(65, 670, 1150)

        t.text(
            "EXPLORE  /  STRATEGIZE  /  SURVIVE",
            (65, 688), t.label, MUTED
        )

        t.text(
            "ONLINE MULTIPLAYER",
            (1010, 688), t.label, IVORY
        )

        elapsed = (
            pygame.time.get_ticks() - self.started
        )

        if elapsed < 1200:
            self.fade.set_alpha(
                int(255 * (1 - elapsed / 1200))
            )

            self.display.blit(self.fade, (0, 0))
