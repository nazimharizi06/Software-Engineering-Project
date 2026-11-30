import unittest

from match import Match


class MatchTests(unittest.TestCase):
    def setUp(self):
        self.match = Match(["Host", "Guest"])
        self.npc = self.match.npcs[0]
        self.match.npcs = [self.npc]
        self.player = self.match.players[0]
        self.target, self.destination = next(
            iter(self.match.legal_moves(self.player).items())
        )
        self.match.contacts = self.match.current_contacts()

    def move(self):
        self.match.apply(0, {
            "type": "move",
            "tile": self.target,
            "revision": self.match.revision,
        })

    def resolve(self, seat):
        self.match.apply(seat, {
            "type": "encounter_action",
            "action": "persuasion",
            "revision": self.match.revision,
        })

    def test_illegal_move_does_not_spend_turn_or_draw(self):
        with self.assertRaises(ValueError):
            self.match.apply(0, {"type": "move", "tile": "missing", "revision": 0})
        self.assertEqual(self.match.turn_number, 0)
        self.assertEqual(self.match.hands, [[], []])

    def test_player_landing_opens_encounter_before_patrol(self):
        self.npc.stage_id, self.npc.tile_id = self.destination
        self.match.contacts = self.match.current_contacts()
        self.match.advance_npc = lambda npc: None

        self.move()
        self.assertEqual(self.match.pending["seat"], 0)
        self.assertEqual(self.match.hands, [[], []])

        self.resolve(0)
        self.assertIsNone(self.match.pending)
        self.assertEqual([len(hand) for hand in self.match.hands], [1, 0])
        self.assertEqual(self.match.active_player_index, 1)
        self.assertEqual(self.match.turn_number, 1)

    def test_npc_arrival_can_prompt_the_other_player(self):
        guest = self.match.players[1]

        def patrol(npc):
            npc.stage_id, npc.tile_id = guest.stage_id, guest.tile_id

        self.match.advance_npc = patrol
        self.move()
        self.assertEqual(self.match.pending["seat"], 1)
        self.resolve(1)
        self.assertEqual([len(hand) for hand in self.match.hands], [1, 0])
        self.assertEqual(self.match.turn_number, 1)

    def test_replayed_move_cannot_draw_twice(self):
        self.match.npcs = []
        self.move()
        with self.assertRaises(ValueError):
            self.match.apply(0, {"type": "move", "tile": self.target, "revision": 0})
        self.assertEqual(self.match.turn_number, 1)
        self.assertEqual([len(hand) for hand in self.match.hands], [1, 0])


if __name__ == "__main__":
    unittest.main()