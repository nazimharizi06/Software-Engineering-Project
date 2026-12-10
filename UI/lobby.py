import asyncio
import pygame
from UI.cinematic import Cinematic

from UI.theme import Theme, GOLD, IVORY, MUTED, MIDNIGHT, BORDER


class Lobby:
    def __init__(self, display, gameStateManager):
        self.display = display
        self.gameStateManager = gameStateManager
        self.theme = Theme(display)
        self.cinematic = Cinematic(display)
        self.client = None

        self.party_code = "------"
        self.players = []
        self.is_host = False

        self.start_button = pygame.Rect(850, 590, 350, 60)
        self.leave_button = pygame.Rect(80, 590, 300, 60)

    def update_lobby(self, party_code, players, is_host):
        self.party_code = party_code
        self.players = players
        self.is_host = is_host

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:

            if self.leave_button.collidepoint(event.pos):
                if self.client is not None:
                    asyncio.create_task(self.client.leave_party())

                self.update_lobby("------", [], False)
                self.gameStateManager.set_state("multiplayer_menu")

            elif self.start_button.collidepoint(event.pos):
                if self.is_host and self.client is not None:
                    asyncio.create_task(self.client.start_game())

        return True

    def run(self):
        t = self.theme
        t.draw_background()
        self.cinematic.draw_particles()

        t.text("CAMPUS CAPERS  /  ONLINE OPERATIONS",
               (80, 55), t.label, GOLD)

        self.cinematic.metallic_text("MISSION BRIEFING", (74, 65))

        t.text("Assemble your crew before entering campus.",
               (80, 180), t.small, MUTED)

        t.panel(pygame.Rect(80, 205, 480, 350))
        t.panel(pygame.Rect(590, 205, 610, 350))

        t.text("PARTY ACCESS CODE", (110, 235), t.label, GOLD)

        t.text(
            self.party_code,
            (105, 275), t.heading, IVORY
        )

        t.text("Share this code with your crew.",
               (110, 345), t.small, MUTED)

        pygame.draw.line(
            self.display, BORDER,
            (110, 390), (530, 390)
        )

        t.text("SESSION STATUS", (110, 415), t.label, GOLD)

        status = (
            "Connecting to server..."
            if self.party_code == "------"
            else "Party connected"
        )

        t.text(status, (110, 450), t.body, IVORY)

        t.text(
            f"{len(self.players)} / 6 players connected",
            (110, 500), t.small, MUTED
        )

        t.text("CREW ROSTER", (620, 230), t.label, GOLD)

        for i in range(6):
            rect = pygame.Rect(620, 265 + i * 44, 550, 38)

            pygame.draw.rect(
                self.display, MIDNIGHT, rect, border_radius=3
            )

            occupied = i < len(self.players)

            color = GOLD if occupied else BORDER

            pygame.draw.circle(
                self.display, color,
                (rect.x + 20, rect.centery), 5
            )

            name = self.players[i] if occupied else "Open slot"

            t.text(
                f"{i + 1:02d}    {name}",
                (rect.x + 40, rect.y + 9),
                t.small,
                IVORY if occupied else MUTED
            )

            if occupied:
                t.text(
                    "CONNECTED",
                    (rect.right - 120, rect.y + 11),
                    t.label, GOLD
                )

        t.button(self.leave_button, "LEAVE PARTY")

        t.button(
            self.start_button,
            "START GAME" if self.is_host else "WAITING FOR HOST",
            primary=True,
            enabled=self.is_host
        )

        t.footer("CAMPUS CAPERS", "PRIVATE MULTIPLAYER SESSION")


