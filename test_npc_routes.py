from world import World


def main():
    world = World()

    for npc in world.npcs:
        start = (npc.stage_id, npc.tile_id)
        moves = len(npc.tiles)
        if npc.loop_mode == "R":
            moves = 2 * (moves - 1)

        positions = {npc.tile_id}
        for _ in range(moves):
            world.advance_npc(npc)
            positions.add(npc.tile_id)

        assert positions == set(npc.tiles), npc.name
        assert (npc.stage_id, npc.tile_id) == start, npc.name

    print(f"All {len(world.npcs)} NPC patrol checks passed.")


if __name__ == "__main__":
    main()
