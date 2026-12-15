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
        self.npc.stage_id, self.npc.tile_id = "campus", "campus:0,7"
        self.match.contacts = self.match.current_contacts()
        self.match.advance_npc = lambda npc: None

        self.move()
        self.assertEqual(self.match.pending["seat"], 0)
        self.assertEqual(self.match.hands, [[], []])

        self.resolve(0)
        self.assertEqual(self.match.snapshot(0)["encounter_result"]["action"], "persuasion")
        self.assertIsNone(self.match.snapshot(1)["encounter_result"])
        self.assertIsNone(self.match.pending)
        self.assertEqual([len(hand) for hand in self.match.hands], [1, 0])
        self.assertEqual(self.match.active_player_index, 1)
        self.assertEqual(self.match.turn_number, 1)

    def test_npc_arrival_can_prompt_the_other_player(self):
        guest = self.match.players[1]

        def patrol(npc):
            npc.stage_id, npc.tile_id = guest.stage_id, "campus:0,10"

        self.match.advance_npc = patrol
        self.move()
        self.assertEqual(self.match.pending["seat"], 1)
        self.resolve(1)
        self.assertEqual([len(hand) for hand in self.match.hands], [1, 0])
        self.assertEqual(self.match.turn_number, 1)

    def test_exact_cardinal_contact(self):
        self.npc.stage_id = "campus"
        for tile, expected in [("campus:0,9", False), ("campus:1,8", False), ("campus:0,8", True), ("campus:0,7", False)]:
            self.npc.tile_id = tile
            self.assertEqual((0, 0) in self.match.current_contacts(), expected)
        self.npc.stage_id = "kunsela_1"
        self.assertNotIn((0, 0), self.match.current_contacts())

    def test_success_card_and_duplicate_reward(self):
        self.npc.stage_id, self.npc.tile_id = "campus", "campus:0,7"
        self.match.advance_npc = lambda npc: None
        self.match.hands[0] = [("Success", 0)]
        self.match.session.resolver.rng.randint = lambda a, b: 1
        self.move()
        self.match.apply(0, {"type": "encounter_action", "action": "theft", "card": 0, "revision": self.match.revision})
        self.assertEqual(self.match.stats[0]["Answers stolen"], 1)
        self.assertEqual(self.match.stats[0]["Cards played"], 1)
        self.assertEqual(self.match.snapshot(0)["encounter_result"]["chance"], 41)
        self.assertTrue(self.match.tracker.already_rewarded(self.player.name, self.npc.name))

    def test_stale_contact_is_ignored(self):
        self.match.queue.append((0, 0))
        self.npc.stage_id = "kunsela_1"
        self.match.continue_turn()
        self.assertIsNone(self.match.pending)

    def test_invalid_card_does_not_consume_encounter(self):
        self.npc.stage_id, self.npc.tile_id = "campus", "campus:0,7"
        self.match.advance_npc = lambda npc: None
        self.move()
        revision = self.match.revision
        with self.assertRaises(ValueError):
            self.match.apply(0, {"type": "encounter_action", "action": "theft", "card": 99, "revision": revision})
        self.assertEqual(self.match.revision, revision)
        self.assertIsNotNone(self.match.pending)
        self.resolve(0)

    def test_replayed_move_cannot_draw_twice(self):
        self.match.npcs = []
        self.move()
        with self.assertRaises(ValueError):
            self.match.apply(0, {"type": "move", "tile": self.target, "revision": 0})
        self.assertEqual(self.match.turn_number, 1)
        self.assertEqual([len(hand) for hand in self.match.hands], [1, 0])


if __name__ == "__main__":
    unittest.main()