import asyncio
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
from UI.multiplayer_menu import MultiplayerMenu
from world import World

from CardsMain.CardsMain.failureCards import Failure
from CardsMain.CardsMain.locationCards import Location
from CardsMain.CardsMain.movementCards import Movement
from CardsMain.CardsMain.successCards import Success


ROOT = Path(__file__).resolve().parent
CARD_ASSETS = ROOT / "CardsMain" / "CardsMain" / "Assets"
CARD_TYPES = {
    "Movement": ("MovementCard.png", Movement),
    "Location": ("RoomCard.png", Location),
    "Success": ("SuccessCard.png", Success),
    "Failure": ("FailureCard.png", Failure),
}


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((1280, 720))
        pygame.display.set_caption("Campus Caper")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 26)
        self.card_font = pygame.font.Font(str(CARD_ASSETS / "AmaticSC-Bold.ttf"), 32)
        self.audio = BackgroundAudio() if pygame.mixer.get_init() else None

        self.manager = GameStateManager("main_menu")
        self.client = MultiplayerClient()
        self.lobby = Lobby(self.screen, self.manager)
        self.join = JoinParty(self.screen, self.manager)
        multiplayer = MultiplayerMenu(self.screen, self.manager)
        for menu in (self.lobby, self.join, multiplayer):
            menu.client = self.client

        self.states = {
            "main_menu": MainMenu(self.screen, self.manager),
            "multiplayer_menu": multiplayer,
            "join_party": self.join,
            "lobby": self.lobby,
        }

        self.world = World()
        self.views = {
            stage: BoardView(self.screen, board)
            for stage, board in self.world.boards.items()
        }
        #load card art
        self.art = {
            kind: pygame.transform.smoothscale(
                pygame.image.load(str(CARD_ASSETS / filename)).convert_alpha(), (120, 150)
            )
            for kind, (filename, _) in CARD_TYPES.items()
        }
        self.cardHover={}
        self.hoveredCard=None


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
                self.join.waiting = False
                self.error = ""
                self.manager.set_state("lobby")
            elif kind == "match_ended":
                self.state = None
                self.error = message["message"]
                self.manager.set_state("lobby")
            elif kind in ("party_left", "disconnected"):
                self.state = None
                self.join.waiting = False
                self.lobby.update_lobby("------", [], False)
                self.manager.set_state("multiplayer_menu")
                self.error = "Disconnected from server." if kind == "disconnected" else ""
            elif kind == "error":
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
        cWidth = 120
        cHeight = 150
        startX = 235
        endX = 1040
        y = 275

        #Card spacing
        if count > 1:
            spacing = min(132,(endX - startX - cWidth) / (count - 1))
        else:
            spacing = 132

        mousePos = pygame.mouse.get_pos()

        #Check current hovered card
        hoveredCard = None

        for i in range(count - 1, -1, -1):
            rect = pygame.Rect(startX + i * spacing,y,cWidth,cHeight)

            if rect.collidepoint(mousePos):
                hoveredCard = i
                break

        self.hoveredCard = hoveredCard

        cardRects = []

        #Calculate hover
        for i in range(count):

            if i not in self.cardHover:
                self.cardHover[i] = y

            hoverAmt = y

            if i == hoveredCard:
                hoverAmt = y - 60

            #Animate card movement
            self.cardHover[i] += (
                hoverAmt - self.cardHover[i]
            ) * 0.2

            rect = pygame.Rect(
                startX + i * spacing,
                int(self.cardHover[i]),
                cWidth,
                cHeight
            )
            cardRects.append(rect)

        return cardRects

    def playCard(self, index):
        hand = self.state["hand"]

        if index < 0 or index >= len(hand):
            return

        kind = hand[index][0]
        pending = self.state["pending"]

        #Handle card playing during encounters
        if pending:
            #Checks if player is playing success card during encounter
            if pending["seat"] == self.state["you"]:
                if kind != "Success":
                    self.error = "Only Success cards can be selected here."
                    return

                self.selected_card = index
                self.hand_open = False
                return

            #Checks if everyone else is playing a failure card during encounter
            else:
                if kind != "Failure":
                    self.error = "Only Failure cards can be played during an encounter."
                    return

                self.command("play_card", card=index)
                self.hand_open = False
                return

        #Return error if playing card out of turn
        if self.state["active"] != self.state["you"]:
            self.error = "It is not your turn."
            return

        #Return error if playing encounter cards out of encounter
        if kind in ("Success", "Failure"):
            self.error = "That card can only be used during an encounter."
            return

        self.command("play_card", card=index)
        self.selected_card = None
        self.hand_open = False
    
    def choose_action(self, action):
        pending = self.state["pending"]
        if pending and pending["seat"] == self.state["you"]:
            card = self.selected_card
            self.command("encounter_action", action=action, card=card)
    
    def level_click(self, pos):
        pending = self.state["pending"]
        if self.hand_open:
            if self.close_hand.collidepoint(pos):
                self.hand_open = False
                return
            #Handle card playing
            for i, rect in reversed(list(enumerate(self.card_rects()))):
                if rect.collidepoint(pos):
                    self.playCard(i)
                    break
            return
        #Handle encounters menu
        if pending:
            if pending["seat"] == self.state["you"]:
                if self.persuade.collidepoint(pos):
                    self.choose_action("persuasion")
                elif self.steal.collidepoint(pos):
                    self.choose_action("theft")
                elif self.choose_card.collidepoint(pos):
                    self.selected_card = None
                    self.hand_open = True
            else:
                if self.hand_button.collidepoint(pos):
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
        self.label(f"{self.me.name} — hand", 230, 175)
        self.button(self.close_hand, "Back")
       

        hand = self.state["hand"]
        if not hand:
            self.label("Your first card is drawn after your first move.", 230, 280)
            return

        rects = self.card_rects()
        cardDesc = "No card selected"

        for i, card in enumerate(hand):

            kind = card[0]
            number = card[1]

            rect = rects[i]

            #Get card info
            data = CARD_TYPES[kind][1](number)

            #Display card image
            self.screen.blit(self.art[kind], rect)

            #Get card description
            if i == self.hoveredCard:
                if kind == "Movement":
                    cardDesc = "Allows the player to move " + str(data[1]) + " additonal space(s) in a single turn"

                elif kind == "Location":
                    cardDesc = "Brings the player to " + str(data[0]) + " and ends their turn."

                elif kind == "Success":
                    cardDesc = "Increase current encounter success rate by " + str(data[2]) + "%"

                elif kind == "Failure":
                    cardDesc = "Decreases current encounter success rate by " + str(data[2]) + "%"

        
        cardDescBox = pygame.Rect(230, 455, 350, 60)

        pygame.draw.rect(self.screen,"white",cardDescBox)

        pygame.draw.rect(self.screen,"black",cardDescBox,2)

        #Display description text
        words = cardDesc.split()
        line = ""
        textY = cardDescBox.y + 10

        for word in words:
            fullLine = line + word + " "

            if self.font.size(fullLine)[0] > cardDescBox.width - 20:
                text = self.font.render(line,True,"black")

                self.screen.blit(text,(cardDescBox.x + 10, textY))

                line = word + " "
                textY += 25

            else:
                line = fullLine

        #Display remaining text
        if line:
            text = self.font.render(line,True,"black")

            self.screen.blit(text,(cardDescBox.x + 10, textY))

    def draw_level(self):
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
            pygame.draw.rect(
                self.screen, "#182436", (285, 225, 710, 210), border_radius=12
            )
            actor = self.world.players[pending["seat"]].name
            self.label(f"{actor} encountered {pending['npc']}.", 325, 260)
            if pending["seat"] == self.state["you"]:
                index = self.selected_card
                if index is not None and self.state["hand"][index][0] != "Success":
                    self.selected_card = None
                hint = "Success card selected." if self.selected_card is not None else ""
                self.label(hint or "Choose how to obtain the answers.", 325, 307)
                self.button(self.persuade, "1  Persuade")
                self.button(self.steal, "2  Steal")
                self.button(self.choose_card, "Choose Success card")
            else:
                self.label("Waiting for their choice. Play a failure card to stop them", 325, 325)

        if self.hand_open:
            self.draw_hand()

    async def run(self):
        try:
            while True:
                self.process_messages()
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        return

                    state = self.manager.get_state()
                    if state != "level":
                        if self.states[state].handle_event(event) is False:
                            return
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
                self.clock.tick(60)
                await asyncio.sleep(0)
        finally:
            pygame.quit()