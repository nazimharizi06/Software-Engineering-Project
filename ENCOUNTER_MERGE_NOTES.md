# Encounter integration — review checklist
Base: supplied post-merge Campus_Capers_Final.zip (upstream main 368313e per terminal transcript).
Apply only the included files. The server remains authoritative; the encounter screen is part of live gameplay.

- Cardinal adjacency on the same stage, using legal board connections; no same-tile contact.
- Persuasion 50%, theft 40%; existing Success cards apply to theft.
- Server validates revision, seat, card, cooldown and duplicate rewards.
- Stale queued contacts are ignored. Full-screen card-table encounter replaces the board during interaction. Remove encounter_preview.py with git rm.

Validation: 19 encounter/match tests passed; 8 NPC patrol checks passed; changed Python modules compile. Six legacy movement tests fail on both the unmodified supplied base and this patch (old tile IDs and NPC names); two pass. These unrelated tests are not modified. Pygame and live multiplayer were not tested in this environment.

Run locally:
    python test_encounter.py
    python -m unittest discover -s tests -v
    python test_npc_routes.py
Then run the local server (python -m Multiplayer.server) and game (CAMPUS_SERVER_URL=ws://127.0.0.1:8765 python main.py). Verify both players, card selection, successful/failed attempts, return to map and next turn. Do not merge until team approves baseline test failures and live smoke test passes. Hosted server/browser builds require redeployment by maintainer.
