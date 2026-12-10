import asyncio
import pygame
from UI.cinematic import Cinematic

from UI.theme import Theme, GOLD, IVORY, MUTED


class MultiplayerMenu:
    def __init__(self, display, gameStateManager):
        self.display = display
        self.gameStateManager = gameStateManager
        self.theme = Theme(display)
        self.cinematic = Cinematic(display)
        self.client = None
        self.message = ""

        self.buttons = {
            "create": pygame.Rect(80, 290, 500, 65),
            "join": pygame.Rect(80, 410, 500, 65),
            "back": pygame.Rect(80, 550, 300, 58)
        }

        self.labels = {
            "create": "CREATE PARTY",
            "join": "JOIN PARTY",
            "back": "<  BACK"
        }

        self.animations = {
            name: 0.0 for name in self.buttons
        }

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.button_clicked("back")

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for name, rect in self.buttons.items():
                if rect.collidepoint(event.pos):
                    self.button_clicked(name)
                    break

        return True

    def button_clicked(self, name):
        if name == "create":
            if self.client is not None:
                asyncio.create_task(self.client.create_party("Host"))
                self.gameStateManager.set_state("lobby")

        elif name == "join":
            self.gameStateManager.set_state("join_party")

        elif name == "back":
            self.message = ""
            self.gameStateManager.set_state("main_menu")

    def run(self):
        t = self.theme
        t.draw_background()
        self.cinematic.draw_particles()

        t.text("CAMPUS CAPERS  /  ONLINE", (80, 75), t.label, GOLD)
        self.cinematic.ornament(80, 110, 500)

        self.cinematic.metallic_text("MULTIPLAYER", (74, 115))
        t.text("Assemble your crew. Plan your next move.",
               (80, 230), t.body, MUTED)

        mouse = pygame.mouse.get_pos()

        for name, rect in self.buttons.items():
            target = float(rect.collidepoint(mouse))
            self.animations[name] += (
                target - self.animations[name]
            ) * 0.16

            self.cinematic.button(rect, self.labels[name], {"create": "play", "join": "play", "back": "quit"}[name],
                         self.animations[name])

        t.text("Host a new session and invite your friends.",
               (98, 355), t.small, MUTED)

        t.text("Enter an access code to join an existing session.",
               (98, 475), t.small, MUTED)

        t.panel(pygame.Rect(780, 290, 420, 300))

        t.text("ONLINE OPERATIONS", (810, 320), t.label, GOLD)
        t.text("YOUR CREW", (810, 365), t.heading, IVORY)
        t.text("Up to 6 players", (810, 435), t.body, IVORY)
        t.text("Cross-network multiplayer", (810, 475), t.small, MUTED)
        t.text("Private party access codes", (810, 510), t.small, MUTED)

        t.footer("CAMPUS CAPERS", "MULTIPLAYER")


