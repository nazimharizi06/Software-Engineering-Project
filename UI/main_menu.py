from pathlib import Path
import pygame

from UI.theme import Theme, MIDNIGHT, GOLD, IVORY, MUTED


class MainMenu:
    def __init__(self, display, gameStateManager):
        self.display = display
        self.gameStateManager = gameStateManager
        self.width, self.height = display.get_size()
        self.theme = Theme(display)

        self.buttons = {
            "play": pygame.Rect(80, 350, 410, 58),
            "rules": pygame.Rect(80, 420, 410, 58),
            "quit": pygame.Rect(80, 490, 410, 58)
        }

        self.labels = {
            "play": "MULTIPLAYER",
            "rules": "HOW TO PLAY",
            "quit": "EXIT GAME"
        }

        self.animations = {
            name: 0.0 for name in self.buttons
        }

        self.message = ""

        self.artwork = None
        path = (
            Path(__file__).resolve().parent.parent
            / "assets"
            / "cinematic_campus.png"
        )

        if path.exists():
            image = pygame.image.load(str(path)).convert()
            self.artwork = pygame.transform.smoothscale(
                image, (self.width, self.height)
            )

        self.overlay = pygame.Surface(
            (self.width, self.height), pygame.SRCALPHA
        )

        for x in range(self.width):
            opacity = int(245 * max(0, 1 - x / 1050))
            pygame.draw.line(
                self.overlay,
                (*MIDNIGHT, opacity),
                (x, 0), (x, self.height)
            )

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for name, rect in self.buttons.items():
                if rect.collidepoint(event.pos):
                    return self.button_clicked(name)

        return True

    def button_clicked(self, name):
        self.message = ""

        if name == "play":
            self.gameStateManager.set_state("multiplayer_menu")

        elif name == "rules":
            self.message = "How to Play guide coming soon."

        elif name == "quit":
            return False

        return True

    def run(self):
        theme = self.theme

        theme.draw_background()

        if self.artwork:
            self.display.blit(self.artwork, (0, 0))
            self.display.blit(self.overlay, (0, 0))

        theme.text(
            "A   C A M P U S   A D V E N T U R E",
            (80, 75), theme.label, GOLD
        )

        pygame.draw.rect(
            self.display, GOLD, (80, 112, 60, 3)
        )

        theme.text("CAMPUS", (74, 130), theme.title, IVORY)
        theme.text("CAPERS", (74, 220), theme.title, IVORY)

        mouse = pygame.mouse.get_pos()

        for name, rect in self.buttons.items():
            target = 1.0 if rect.collidepoint(mouse) else 0.0

            self.animations[name] += (
                target - self.animations[name]
            ) * 0.16

            theme.nav_button(
                rect,
                self.labels[name],
                self.animations[name]
            )

        if self.message:
            theme.text(
                self.message, (80, 580),
                theme.small, GOLD
            )

        theme.footer(
            "EXPLORE  /  STRATEGIZE  /  SURVIVE",
            "ONLINE MULTIPLAYER"
        )
