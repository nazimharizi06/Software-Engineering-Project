import pygame
from board import BUILDING_NAMES, ENTRANCES, EXITS, STAIRS

# These NPCs use player-style markers for the presentation.
PRESENTATION_NPC_MARKERS = {
    "Professor 1": "#234c9e",
    "TA 2": "#a12642",
    "Professor 4": "#653b91",
}

SAMPLE_GAME_STATS = (
    ("Tiles moved", "48"),
    ("Buildings visited", "4 of 6"),
    ("NPCs encountered", "6"),
    ("Answer keys collected", "4"),
    ("Encounter success rate", "67%"),
    ("Times stopped", "2"),
    ("Cards Played", "13"),
    ("Answers Stolen", "3"),
    ("Answers Given", "1"),
)


class BoardView:
    def __init__(self, display, board):
        self.display = display
        self.board = board

        if board.stage_id == "campus":
            self.origin = (50, 65)
            self.cell_size = min(
                46,
                (display.get_width() - 100) // board.columns,
                (display.get_height() - self.origin[1] - 70) // board.rows,
            )
        else:
            self.origin = (50, 110)
            self.cell_size = min(
                90,
                (720 - self.origin[0]) // board.columns,
                (display.get_height() - self.origin[1] - 30) // board.rows,
            )

        self.font = pygame.font.Font(None, 24)
        self.small_font = pygame.font.Font(None, 20)

        self.rects = {
            tile_id: pygame.Rect(
                self.origin[0] + tile.column * self.cell_size,
                self.origin[1] + tile.row * self.cell_size,
                self.cell_size,
                self.cell_size,
            )
            for tile_id, tile in board.tiles.items()
        }

    def text(self, value, position, color="black", small=False):
        font = self.small_font if small else self.font
        image = font.render(value, True, color)
        self.display.blit(image, position)

    def tile_at(self, position):
        for tile_id, rect in self.rects.items():
            if self.board.tiles[tile_id].building and self.board.stage_id != "campus":
                continue
            if rect.collidepoint(position):
                return tile_id

        return None

    def character_layout(self, world):
        """
        Return character circles for this stage.

        Group shared-tile characters so their indicators remain
        individually visible.
        """
        groups = {}

        for character in world.characters:
            if character.stage_id == self.board.stage_id:
                groups.setdefault(character.tile_id, []).append(character)

        layout = []

        for tile_id, characters in groups.items():
            rect = self.rects[tile_id]
            count = len(characters)

            for index, character in enumerate(characters):
                x = rect.centerx + (index - (count - 1) / 2) * 30
                center = (round(x), rect.centery + 8)

                layout.append((character, center, 14))

        return layout

    def character_hit(self, world, character, position):
        for actor, center, radius in self.character_layout(world):
            if actor is character:
                dx = position[0] - center[0]
                dy = position[1] - center[1]

                return dx * dx + dy * dy <= radius * radius

        return False

    def draw_opening(self, start, end, color):
        gap_start = tuple(round((2 * a + b) / 3) for a, b in zip(start, end))
        gap_end = tuple(round((a + 2 * b) / 3) for a, b in zip(start, end))
        pygame.draw.line(self.display, color, gap_start, gap_end, 5)

    def draw_boundaries(self):
        stage = self.board.stage_id
        for tile_id, tile in self.board.tiles.items():
            rect = self.rects[tile_id]
            sides = (
                (-1, 0, rect.topleft, rect.bottomleft),
                (1, 0, rect.topright, rect.bottomright),
                (0, -1, rect.topleft, rect.topright),
                (0, 1, rect.bottomleft, rect.bottomright),
            )
            exit_marked = False
            for dx, dy, start, end in sides:
                neighbor_id = self.board.positions.get(
                    (tile.column + dx, tile.row + dy)
                )
                neighbor = self.board.tiles.get(neighbor_id)
                if neighbor is None or neighbor.building:
                    if tile.building:
                        continue
                    if stage == "campus" and neighbor is None:
                        continue
                    pygame.draw.line(self.display, "black", start, end, 4)
                    entrance = (stage, tile_id, neighbor_id) in ENTRANCES
                    interior_exit = (stage, tile_id) in EXITS and not exit_marked
                    if entrance or interior_exit:
                        self.draw_opening(start, end, "#57b879")
                        exit_marked = True
                    continue

                if tile.building or dx < 0 or dy < 0 or tile.area == neighbor.area:
                    continue
                pygame.draw.line(self.display, "black", start, end, 4)
                edge = frozenset((tile_id, neighbor_id))
                if edge in self.board.doors:
                    self.draw_opening(start, end, "#57b879")
                elif edge in self.board.windows:
                    self.draw_opening(start, end, "#33c9e8")

    def draw(
        self,
        world,
        selected=False,
        legal_moves=None,
        visible_tiles=None,
        inspected_tile=None,
    ):
        legal_moves = legal_moves or {}
        visible_tiles = visible_tiles or set()

        stage = self.board.stage_id
        is_campus = stage == "campus"
        if is_campus:
            title = "Campus"
        else:
            building, floor = stage.rsplit("_", 1)
            title = f"{building.replace('_', ' ').title()} | Floor {floor}"

        self.display.fill("#dadfe5")

        self.text(
            f"{title} | "
            f"Turn {world.turn_number} | "
            f"Active: {world.active_player.name}",
            (50, 25),
        )

        room_colors = {"outside": "#90b97d", "Hallway": "#e3ded3"}
        room_palette = ("#d6b7a4", "#a9c9d8", "#c7b3d9", "#dfd09f", "#abc8ba")
        rooms = dict.fromkeys(
            tile.area for tile in self.board.tiles.values()
            if not tile.building and tile.area not in room_colors
        )
        room_colors.update(
            (area, room_palette[index % len(room_palette)])
            for index, area in enumerate(rooms)
        )

        for tile_id, tile in self.board.tiles.items():
            if tile.building and not is_campus:
                continue
            rect = self.rects[tile_id]
            color = "#9298a1" if tile.building else room_colors[tile.area]

            pygame.draw.rect(self.display, color, rect)
            pygame.draw.rect(self.display, "black", rect, 1)

            if tile_id in visible_tiles:
                overlay = pygame.Surface(
                    rect.size,
                    pygame.SRCALPHA,
                )

                overlay.fill((40, 130, 255, 85))
                self.display.blit(overlay, rect.topleft)

                pygame.draw.rect(
                    self.display,
                    "#2685ff",
                    rect.inflate(-8, -8),
                    3,
                )

            if tile_id == inspected_tile:
                pygame.draw.rect(
                    self.display,
                    "#083b91",
                    rect.inflate(-16, -16),
                    4,
                )

            if tile_id in legal_moves:
                pygame.draw.rect(
                    self.display,
                    "#f4db45",
                    rect.inflate(-8, -8),
                    4,
                )

            position = (stage, tile_id)
            if position in EXITS:
                self.text("EXIT", (rect.x + 4, rect.bottom - 18),
                          color="#176936", small=True)
            elif position in STAIRS:
                self.text("STAIRS", (rect.x + 4, rect.bottom - 18),
                          color="#925100", small=True)

        self.draw_boundaries()

        for character, center, radius in self.character_layout(world):
            is_player = any(
                character is player
                for player in world.players
            )

            solid_color = (
                "black" if is_player else PRESENTATION_NPC_MARKERS.get(character.name)
            )
            pygame.draw.circle(
                self.display,
                solid_color or "white",
                center,
                radius,
            )

            pygame.draw.circle(
                self.display, "black", center, radius, 1
            )

            if solid_color is None:
                role, number = character.name.split()
                label = f"{role[0]}{number}"
                image = self.small_font.render(
                    label, True, "black"
                )

                self.display.blit(
                    image,
                    image.get_rect(center=center),
                )

            if selected and character is world.active_player:
                pygame.draw.circle(
                    self.display,
                    "#f4db45",
                    center,
                    radius + 4,
                    2,
                )

        hovered_id = self.tile_at(pygame.mouse.get_pos())
        focus_id = inspected_tile or hovered_id
        if is_campus:
            legend_y = self.origin[1] + self.board.rows * self.cell_size + 16
            self.text("Green: door", (self.origin[0] + 660, legend_y), small=True)
            for tile_id in (inspected_tile, hovered_id):
                tile = self.board.tiles.get(tile_id)
                if tile is not None and tile.building:
                    self.text(BUILDING_NAMES[tile.area], (self.origin[0], legend_y))
                    break
        else:
            sidebar_x = 760
            self.text(
                "Green: door   Cyan: window   Amber: stairs",
                (sidebar_x, 85),
                small=True,
            )
            if focus_id is not None:
                self.text(self.board.tiles[focus_id].area, (sidebar_x, 455))

        self.draw_game_stats()

    def draw_game_stats(self):
        panel = pygame.Rect(self.display.get_width() - 350, 110, 300, 380)
        pygame.draw.rect(self.display, "#f4f6f8", panel, border_radius=10)
        pygame.draw.rect(self.display, "#afb8c4", panel, width=1, border_radius=10)
        self.text("Game stats", (panel.left + 20, panel.top + 18))

        for index, (label, value) in enumerate(SAMPLE_GAME_STATS):
            y = panel.top + 60 + index * 35
            if index:
                pygame.draw.line(
                    self.display, "#d6dce3",
                    (panel.left + 20, y - 7), (panel.right - 20, y - 7),
                )
            self.text(label, (panel.left + 20, y), small=True)
            value_image = self.small_font.render(value, True, "#234c9e")
            self.display.blit(
                value_image, value_image.get_rect(topright=(panel.right - 20, y))
            )


class Campus(BoardView):
    pass

class Kunsela(BoardView):
    pass


# from GameStateManager import GameStateManager

# class Campus:
#     def __init__(self, display, gameStateManager):
#         self.display = display
#         self.gameStateManager = gameStateManager
#     def run(self):
#         self.display.fill('green')
#         keys = pygame.key.get_pressed()
#         if keys[pygame.K_e]:
#             self.gameStateManager.set_state('kunsela')   
        
# class Kunsela:
#     def __init__(self, display, gameStateManager):
#         self.display = display
#         self.gameStateManager = gameStateManager
#     def run(self):
#         self.display.fill('red')
#         keys = pygame.key.get_pressed()
#         if keys[pygame.K_e]:
#             self.gameStateManager.set_state('campus')
