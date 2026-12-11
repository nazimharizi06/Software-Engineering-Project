from collections import deque
import random

from CardsMain.CardsMain.initializeDeck import initializeDeck
from CardsMain.CardsMain.successCards import Success
from character import Character
from encounter import (
    EncounterAction,
    EncounterSession,
    EncounterTracker,
    build_context,
    npc_in_interaction_range,
)
from world import World


class Match(World):
    def __init__(self, names):
        super().__init__()
        if not names:
            raise ValueError("A match needs at least one player.")

        spawn = self.players[0]
        self.players = [
            Character(f"{name} (P{i + 1})", spawn.stage_id, spawn.tile_id)
            for i, name in enumerate(names)
        ]

        self.deck = initializeDeck()
        random.shuffle(self.deck)
        self.discard = []
        self.hands = [[] for _ in names]

        self.stats = [
            {
                "Tiles moved": 0,
                "Cards drawn": 0,
                "Cards played": 0,
                "Encounters": 0,
                "Answers stolen": 0,
                "Answers given": 0,
            }
            for _ in names
        ]

        self.tracker = EncounterTracker()
        self.session = EncounterSession(tracker=self.tracker)
        self.tracker.begin_turn(self.active_player.name)

        self.contacts = self.current_contacts()
        self.queue = deque()
        self.pending = None
        self.results = [None for _ in names]
        self.patrol_due = False
        self.revision = 0
        self.notice = "Select your player, then select an adjacent tile."

    def current_contacts(self):
        return {
            (seat, npc_index)
            for seat, player in enumerate(self.players)
            for npc_index, npc in enumerate(self.npcs)
            if player.tile_id != npc.tile_id and npc_in_interaction_range(player, npc, self.boards)
        }

    def collect_contacts(self):
        current = self.current_contacts()
        self.queue.extend(sorted(current - self.contacts))
        self.contacts = current

    def finish_player_turn(self):
        # World.move_player calls this only after accepting a legal move.
        self.stats[self.active_player_index]["Tiles moved"] += 1
        self.notice = ""
        self.collect_contacts()
        self.patrol_due = True
        self.continue_turn()

    def continue_turn(self):
        while True:
            while self.queue:
                seat, npc_index = self.queue.popleft()
                if (seat, npc_index) not in self.current_contacts():
                    continue
                player = self.players[seat]
                npc = self.npcs[npc_index]

                # The board already uses stage-qualified tile IDs.
                context = build_context(
                    player.name,
                    player.stage_id,
                    npc.name,
                    npc.stage_id,
                    target_id=npc.name,
                )
                if self.session.start(context) is None:
                    self.pending = {"seat": seat, "npc": npc.name, "stage": npc.stage_id}
                    return

            if self.patrol_due:
                self.patrol_due = False
                for npc in self.npcs:
                    self.advance_npc(npc)
                self.collect_contacts()
                continue

            mover = self.active_player_index
            self.draw_for(mover)
            self.turn_number += 1
            self.active_player_index = (mover + 1) % len(self.players)
            self.tracker.begin_turn(self.active_player.name)
            return

    def draw_for(self, seat):
        if not self.deck and self.discard:
            self.deck, self.discard = self.discard, []
            random.shuffle(self.deck)

        if self.deck:
            self.hands[seat].append(self.deck.pop())
            self.stats[seat]["Cards drawn"] += 1
            draw_message = f"{self.players[seat].name} drew a card."
        else:
            draw_message = "Deck empty. All cards are in players' hands."

        self.notice = " ".join(filter(None, [self.notice, draw_message]))

    def attempt(self, seat, action_name, card_index):
        if self.pending is None or self.pending["seat"] != seat:
            raise ValueError("There is no encounter for this player.")

        action = EncounterAction(action_name)
        bonus = 0
        if card_index is not None:
            hand = self.hands[seat]
            if type(card_index) is not int or not 0 <= card_index < len(hand):
                raise ValueError("Choose a card from your hand.")
            kind, number = hand[card_index]
            if kind != "Success" or action != EncounterAction.THEFT:
                raise ValueError("A Success card can be used when stealing.")
            bonus = Success(number)[2]

        result = self.session.attempt(action, card_bonus=bonus)
        if card_index is not None:
            self.discard.append(self.hands[seat].pop(card_index))
            self.stats[seat]["Cards played"] += 1

        stats = self.stats[seat]
        stats["Encounters"] += 1
        if result.answers_received:
            key = "Answers stolen" if action == EncounterAction.THEFT else "Answers given"
            stats[key] += 1

        self.results[seat] = {**self.pending, "revision": self.revision + 1,
                              "action": result.action.value, "success": result.success,
                              "roll": result.roll, "chance": result.final_chance,
                              "bonus": result.card_bonus}
        self.notice = result.message
        self.session.close()
        self.pending = None
        self.continue_turn()

    def apply(self, seat, message):
        # A delayed double-click must not become a second move, even in solo play.
        if message.get("revision") != self.revision:
            raise ValueError("The board changed. Use the current turn.")

        if message["type"] == "move":
            if self.pending is not None:
                raise ValueError("Finish the encounter first.")
            target = message.get("tile")
            if not isinstance(target, str) or not self.move_player(seat, target):
                raise ValueError("That move is unavailable.")
        elif message["type"] == "encounter_action":
            self.attempt(seat, message.get("action"), message.get("card"))
        else:
            raise ValueError("Unknown match action.")

        self.revision += 1

    def snapshot(self, seat):
        def position(actor):
            return [actor.name, actor.stage_id, actor.tile_id]

        return {
            "type": "match_state",
            "revision": self.revision,
            "you": seat,
            "active": self.active_player_index,
            "turn": self.turn_number,
            "players": [position(p) for p in self.players],
            "npcs": [position(n) for n in self.npcs],
            "pending": self.pending,
            "encounter_result": self.results[seat],
            "notice": self.notice,
            "hand": self.hands[seat],
            "stats": self.stats[seat],
        }