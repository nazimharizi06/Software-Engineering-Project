import asyncio
import sys
from pathlib import Path

import pygame

from background_audio import BackgroundAudio
from character import Character
from GameStateManager import GameStateManager
from maps import BoardView
from Multiplayer.client import MultiplayerClient
from UI.join_party import JoinParty
from UI.lobby import Lobby
from UI.main_menu import MainMenu
from UI.how_to_play import HowToPlay
from UI.multiplayer_menu import MultiplayerMenu
from world import World
from encounter import npc_from_map, ProfessorTA
from encounter_ui import EncounterUI

from CardsMain.CardsMain.failureCards import Failure
from CardsMain.CardsMain.locationCards import Location
from CardsMain.CardsMain.movementCards import Movement
from CardsMain.CardsMain.successCards import Success


ROOT = Path(__file__).resolve().parent
CARD_ASSETS = ROOT / "CardsMain" / "CardsMain" / "Assets"
CARD_TYPES = {
    "Movement": ("Mortenax.jpg", Movement),
    "Location": ("Kafka.jpg", Location),
    "Success": ("Firefly.jpg", Success),
    "Failure": ("SilverWolf.jpg", Failure),
}


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((1280, 720))
        pygame.display.set_caption("Campus Caper")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 26)
        self.card_font = pygame.font.Font(str(CARD_ASSETS / "AmaticSC-Bold.ttf"), 32)
        self.audio = BackgroundAudio()

        self.manager = GameStateManager("main_menu")
        self.client = MultiplayerClient()
        self.lobby = Lobby(self.screen, self.manager)
        self.join = JoinParty(self.screen, self.manager)
        multiplayer = MultiplayerMenu(self.screen, self.manager)
        for menu in (self.lobby, self.join, multiplayer):
            menu.client = self.client

        self.states = {
            "main_menu": MainMenu(self.screen, self.manager),
            "how_to_play": HowToPlay(self.screen, self.manager),
            "multiplayer_menu": multiplayer,
            "join_party": self.join,
            "lobby": self.lobby,
        }

        self.world = World()
        self.views = {
            stage: BoardView(self.screen, board)
            for stage, board in self.world.boards.items()
        }
        self.art = {
            kind: pygame.transform.smoothscale(
                pygame.image.load(str(CARD_ASSETS / filename)).convert(), (120, 150)
            )
            for kind, (filename, _) in CARD_TYPES.items()
        }

        self.encounter_ui = EncounterUI(on_cards=self.open_encounter_cards)
        self.result_revision = -1
        self.state = None
        self.selected = False
        self.inspected = None
        self.hand_open = False
        self.selected_card = None
        self.error = ""
        self.hand_button = pygame.Rect(935, 500, 285, 42)
        self.persuade = pygame.Rect(325, 355, 180, 46)
        self.steal = pygame.Rect(530, 355, 180, 46)
        self.choose_card = pygame.Rect(735, 355, 225, 46)
        self.close_hand = pygame.Rect(925, 163, 135, 40)

    @property
    def me(self):
        return self.world.players[self.state["you"]]

    @property
    def view(self):
        return self.views[self.me.stage_id]

    def open_encounter_cards(self, ui):
        self.hand_open = True

    def sync_encounter(self):
        pending = self.state["pending"]
        result = self.state.get("encounter_result")
        data = pending if pending and pending["seat"] == self.state["you"] else None
        if self.encounter_ui.last_result is not None:
            return
        if result and result["revision"] > self.result_revision:
            data = result
        if data is not None:
            npc = next(n for n in self.world.npcs if n.name == data["npc"])
            identity = npc_from_map(npc)
            identity = ProfessorTA(identity.npc_id, identity.name, identity.role, data.get("stage", identity.location))
            self.encounter_ui.open_remote(identity, self.me.name, self.choose_action)
            if data is result:
                self.result_revision = result["revision"]
                self.encounter_ui.show_remote_result(result)
        elif not self.encounter_ui.last_result:
            self.encounter_ui.close()

    def receive_match(self, message):
        if self.state and message["revision"] <= self.state["revision"]:
            return

        self.state = message
        self.world.players = [Character(*row) for row in message["players"]]
        self.world.active_player_index = message["active"]
        self.world.turn_number = message["turn"]
        for npc, (_, stage, tile) in zip(self.world.npcs, message["npcs"]):
            npc.stage_id, npc.tile_id = stage, tile

        self.selected = False
        self.inspected = None
        self.selected_card = None
        self.hand_open = False
        self.error = ""
        self.sync_encounter()
        self.manager.set_state("level")

    def process_messages(self):
        for message in self.client.process_messages():
            kind = message["type"]
            if kind == "match_state":
                self.receive_match(message)
            elif kind == "party_update":
                self.lobby.update_lobby(
                    message["code"], message["players"], self.client.is_host
                )
            elif kind in ("party_created", "party_joined"):
                self.state = None
                self.encounter_ui.close()
                self.result_revision = -1
                self.join.waiting = False
                self.error = ""
                self.manager.set_state("lobby")
            elif kind == "match_ended":
                self.state = None
                self.encounter_ui.close()
                self.result_revision = -1
                self.error = message["message"]
                self.manager.set_state("lobby")
            elif kind in ("party_left", "disconnected"):
                self.state = None
                self.encounter_ui.close()
                self.result_revision = -1
                self.join.waiting = False
                self.lobby.update_lobby("------", [], False)
                self.manager.set_state("multiplayer_menu")
                self.error = "Disconnected from server." if kind == "disconnected" else ""
            elif kind == "error":
                self.encounter_ui.waiting = False
                self.error = message["message"]
                self.join.message = self.error
                self.join.waiting = False

    def command(self, kind, **fields):
        asyncio.create_task(self.client.send({
            "type": kind,
            "revision": self.state["revision"],
            **fields,
        }))

    def card_rects(self):
        count = len(self.state["hand"])
        spacing = min(132, 720 // max(1, count - 1))
        return [pygame.Rect(235 + i * spacing, 275, 120, 150) for i in range(count)]

    def choose_action(self, action):
        pending = self.state["pending"]
        if pending and pending["seat"] == self.state["you"]:
            card = self.selected_card if action == "theft" else None
            self.command("encounter_action", action=action, card=card)

    def level_click(self, pos):
        pending = self.state["pending"]
        if self.hand_open:
            if self.close_hand.collidepoint(pos):
                self.hand_open = False
                return
            for i, rect in reversed(list(enumerate(self.card_rects()))):
                if rect.collidepoint(pos):
                    self.selected_card = i
                    if (
                        pending
                        and pending["seat"] == self.state["you"]
                        and self.state["hand"][i][0] == "Success"
                    ):
                        self.hand_open = False
                        self.encounter_ui.set_card_bonus(Success(self.state["hand"][i][1])[2])
                    elif pending:
                        self.selected_card = None
                        self.encounter_ui.set_card_bonus(0)
                    break
            return

        if pending:
            if pending["seat"] == self.state["you"]:
                if self.persuade.collidepoint(pos):
                    self.choose_action("persuasion")
                elif self.steal.collidepoint(pos):
                    self.choose_action("theft")
                elif self.choose_card.collidepoint(pos):
                    self.selected_card = None
                    self.hand_open = True
            return

        if self.hand_button.collidepoint(pos):
            self.hand_open = True
            return

        if self.state["active"] == self.state["you"]:
            if self.view.character_hit(self.world, self.me, pos):
                self.selected = not self.selected
                self.inspected = None
                return

        tile = self.view.tile_at(pos)
        if self.selected and tile in self.world.legal_moves(self.me):
            self.selected = False
            self.command("move", tile=tile)
        else:
            self.selected = False
            self.inspected = None if tile == self.inspected else tile

    def label(self, text, x, y, color="white"):
        self.screen.blit(self.font.render(str(text), True, color), (x, y))

    def button(self, rect, text):
        pygame.draw.rect(self.screen, "#345780", rect, border_radius=6)
        image = self.font.render(text, True, "white")
        self.screen.blit(image, image.get_rect(center=rect.center))

    def draw_hand(self):
        panel = pygame.Rect(190, 145, 900, 390)
        pygame.draw.rect(self.screen, "#182436", panel, border_radius=12)
        self.label(f"{self.me.name} â€” hand", 230, 175)
        self.button(self.close_hand, "Back")

        hand = self.state["hand"]
        if not hand:
            self.label("Your first card is drawn after your first move.", 230, 280)
            return

        rects = self.card_rects()
        mouse = pygame.mouse.get_pos()
        hover = next(
            (i for i in reversed(range(len(rects))) if rects[i].collidepoint(mouse)),
            None,
        )

        for i, ((kind, number), base) in enumerate(zip(hand, rects)):
            rect = base.move(0, -18 if i == hover else 0)
            self.screen.blit(self.art[kind], rect)
            pygame.draw.rect(self.screen, "#1b2430", (rect.x, rect.bottom - 35, 120, 35))
            title = self.card_font.render(f"{kind} {number + 1}", True, "white")
            self.screen.blit(title, (rect.x + 4, rect.bottom - 35))

        index = hover if hover is not None else self.selected_card
        if index is not None:
            kind, number = hand[index]
            data = CARD_TYPES[kind][1](number)
            self.label(" | ".join(map(str, data)), 235, 455)

    def draw_level(self):
        if self.encounter_ui.is_open:
            self.encounter_ui.draw(self.screen)
            if self.hand_open:
                self.draw_hand()
            return
        view = self.view
        view.stats = self.state["stats"]
        visible = view.board.tiles_that_see(self.inspected) if self.inspected else set()
        view.draw(
            self.world,
            selected=self.selected,
            legal_moves=self.world.legal_moves(self.me) if self.selected else {},
            visible_tiles=visible,
            inspected_tile=self.inspected,
        )
        self.button(self.hand_button, f"My hand ({len(self.state['hand'])})")
        self.label(f"You are {self.me.name}", 935, 550, "#243447")

        if self.state["notice"]:
            pygame.draw.rect(self.screen, "#182436", (10, 673, 1260, 37))
            self.label(self.state["notice"], 22, 681)

        pending = self.state["pending"]
        if pending:
            pygame.draw.rect(self.screen, "#182436", (285, 225, 710, 210), border_radius=12)
            self.label(f"{self.world.players[pending['seat']].name} encountered {pending['npc'].rstrip('0123456789').rstrip()}.", 325, 260)
            self.label("Waiting for their choice...", 325, 325)

        if self.hand_open:
            self.draw_hand()

    async def run(self):
        try:
            while True:
                self.process_messages()
                for event in pygame.event.get():
                    if event.type in (
                        pygame.MOUSEBUTTONDOWN,
                        pygame.KEYDOWN,
                        pygame.FINGERDOWN,
                    ):
                        self.audio.unlock()

                    if event.type == pygame.QUIT:
                        return

                    state = self.manager.get_state()
                    if state != "level":
                        if self.states[state].handle_event(event) is False:
                            return
                    elif self.encounter_ui.is_open and not self.hand_open:
                        self.encounter_ui.handle_event(event)
                        if not self.encounter_ui.is_open:
                            self.sync_encounter()
                    elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        self.level_click(event.pos)
                    elif event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_ESCAPE:
                            self.hand_open = False
                        elif not self.hand_open and event.key in (pygame.K_1, pygame.K_2):
                            self.choose_action(
                                "persuasion" if event.key == pygame.K_1 else "theft"
                            )

                state = self.manager.get_state()
                if state == "level":
                    self.draw_level()
                else:
                    self.states[state].run()

                if self.audio:
                    self.audio.play_for(self.me.stage_id if state == "level" else "menu")
                if self.error:
                    pygame.draw.rect(self.screen, "#702c32", (0, 0, 1280, 35))
                    self.label(self.error, 12, 7)

                pygame.display.flip()
                self.clock.tick(30 if sys.platform == 'emscripten' else 60)
                await asyncio.sleep(0)
        finally:
            pygame.quit()
