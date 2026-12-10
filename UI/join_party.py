import asyncio
import pygame
from UI.cinematic import Cinematic

from UI.theme import Theme, GOLD, IVORY, MUTED, PANEL, BORDER


class JoinParty:
    def __init__(self, display, gameStateManager):
        self.display = display
        self.gameStateManager = gameStateManager
        self.theme = Theme(display)
        self.cinematic = Cinematic(display)
        self.client = None

        self.code = ""
        self.message = ""
        self.waiting = False

        self.join_button = pygame.Rect(390, 460, 500, 60)
        self.back_button = pygame.Rect(390, 540, 500, 55)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.go_back()

            elif not self.waiting:
                if event.key == pygame.K_BACKSPACE:
                    self.code = self.code[:-1]

                elif event.key == pygame.K_RETURN:
                    self.try_join()

                elif len(self.code) < 6:
                    character = event.unicode.upper()

                    if len(character) == 1 and character in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789":
                        self.code += character

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.join_button.collidepoint(event.pos):
                self.try_join()

            elif self.back_button.collidepoint(event.pos):
                self.go_back()

        return True

    def try_join(self):
        if self.waiting:
            return

        if len(self.code) != 6:
            self.message = "Enter a six-character party code."
            return

        if self.client is None:
            self.message = "Multiplayer client unavailable."
            return

        self.waiting = True
        self.message = "Connecting to party..."

        asyncio.create_task(
            self.client.join_party(self.code, "Player")
        )

    def go_back(self):
        self.waiting = False
        self.message = ""
        self.gameStateManager.set_state("multiplayer_menu")

    def run(self):
        t = self.theme
        t.draw_background()
        self.cinematic.draw_particles()

        t.text("CAMPUS CAPERS  /  MULTIPLAYER",
               (80, 75), t.label, GOLD)

        self.cinematic.metallic_text("JOIN PARTY", ((1280 - self.cinematic.title_font.size("JOIN PARTY")[0]) // 2, 95))

        t.centered(
            "Enter your crew's six-character access code.",
            (640, 220), t.body, MUTED
        )

        t.panel(pygame.Rect(310, 265, 660, 355))

        for i in range(6):
            rect = pygame.Rect(375 + i * 90, 315, 80, 100)

            pygame.draw.rect(self.display, PANEL, rect, border_radius=4)

            active = i == len(self.code) and not self.waiting
            color = GOLD if active else BORDER

            pygame.draw.rect(
                self.display, color, rect, 2, border_radius=4
            )

            character = self.code[i] if i < len(self.code) else "_"

            t.centered(
                character, rect.center, t.heading,
                GOLD if i < len(self.code) else MUTED
            )

        t.button(
            self.join_button,
            "CONNECTING..." if self.waiting else "JOIN SESSION",
            primary=True,
            enabled=not self.waiting and len(self.code) == 6
        )

        t.button(self.back_button, "BACK TO MULTIPLAYER")

        if self.message:
            t.centered(self.message, (640, 645), t.small, GOLD)

        t.footer("CAMPUS CAPERS", "PRIVATE SESSION ACCESS")


