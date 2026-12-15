import pygame

MIDNIGHT = "#101822"
GOLD = "#e5ba69"
IVORY = "#f4f2eb"
GRID = "#293b35"
WALL = "#172129"
DOOR = "#80c79b"
WINDOW = "#68cce4"

from board import BUILDING_NAMES, ENTRANCES, EXITS, STAIRS

# These NPCs use player-style markers for the presentation.
PRESENTATION_NPC_MARKERS = {
    "Professor 1": "#234c9e",
    "TA 2": "#a12642",
    "Professor 4": "#653b91",
}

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
        
        self.stats = {}
        self.terrain_cache = None
        self.text_cache = {}
        self.visibility_overlay = pygame.Surface(
            (self.cell_size, self.cell_size),
            pygame.SRCALPHA
        )
        self.visibility_overlay.fill((40, 130, 255, 65))

    def text(self, value, position, color=IVORY, small=False):
        font = self.small_font if small else self.font
        key = (value, color, small)
        if key not in self.text_cache:
            if len(self.text_cache) >= 256:
                self.text_cache.clear()
            self.text_cache[key] = font.render(
                value, True, color
            ).convert_alpha()
        image = self.text_cache[key]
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
                    pygame.draw.line(self.display, WALL, start, end, 4)
                    entrance = (stage, tile_id, neighbor_id) in ENTRANCES
                    interior_exit = (stage, tile_id) in EXITS and not exit_marked
                    if entrance or interior_exit:
                        self.draw_opening(start, end, DOOR)
                        exit_marked = True
                    continue

                if tile.building or dx < 0 or dy < 0 or tile.area == neighbor.area:
                    continue
                pygame.draw.line(self.display, WALL, start, end, 4)
                edge = frozenset((tile_id, neighbor_id))
                if edge in self.board.doors:
                    self.draw_opening(start, end, DOOR)
                elif edge in self.board.windows:
                    self.draw_opening(start, end, WINDOW)

    def build_terrain(self):
        surface = pygame.Surface(
            self.display.get_size()
        ).convert()
        surface.fill(MIDNIGHT)

        is_campus = self.board.stage_id == "campus"

        terrain = (
            "#344c3e",
            "#30473a",
            "#374e40",
            "#32493c"
        )

        room_colors = {
            "outside": "#344c3e",
            "Hallway": "#626b70"
        }

        palette = (
            "#69594d",
            "#48616d",
            "#62566f",
            "#746749",
            "#46665d"
        )

        rooms = dict.fromkeys(
            tile.area for tile in self.board.tiles.values()
            if not tile.building and tile.area not in room_colors
        )

        room_colors.update(
            (area, palette[i % len(palette)])
            for i, area in enumerate(rooms)
        )

        frame = pygame.Rect(
            self.origin[0],
            self.origin[1],
            self.board.columns * self.cell_size,
            self.board.rows * self.cell_size
        )

        pygame.draw.rect(
            surface, "#0a1119",
            frame.inflate(16, 16)
        )
        pygame.draw.rect(
            surface, "#89734d",
            frame.inflate(16, 16), 1
        )

        for tile_id, tile in self.board.tiles.items():
            if tile.building and not is_campus:
                continue

            rect = self.rects[tile_id]

            if tile.building:
                pygame.draw.rect(
                    surface, "#263039", rect
                )
                roof = rect.inflate(-4, -4)
                pygame.draw.rect(
                    surface, "#505c65", roof
                )
                pygame.draw.line(
                    surface, "#78848b",
                    roof.topleft, roof.topright, 2
                )
                pygame.draw.line(
                    surface, "#78848b",
                    roof.topleft, roof.bottomleft, 2
                )
                pygame.draw.line(
                    surface, "#29333b",
                    roof.bottomleft, roof.bottomright, 3
                )
                pygame.draw.line(
                    surface, "#29333b",
                    roof.topright, roof.bottomright, 3
                )
                pygame.draw.rect(
                    surface, "#414d56",
                    roof.inflate(-12, -12), 1
                )
            else:
                color = (
                    terrain[
                        (tile.column * 7 + tile.row * 3
                         + tile.column * tile.row) % 4
                    ]
                    if is_campus
                    else room_colors[tile.area]
                )

                pygame.draw.rect(surface, color, rect)
                pygame.draw.rect(
                    surface, GRID if is_campus
                    else "#41494e", rect, 1
                )

        return surface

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

        if self.terrain_cache is None:
            self.terrain_cache = self.build_terrain()

        self.display.blit(self.terrain_cache, (0, 0))

        self.text(
            f"{title} | "
            f"Turn {world.turn_number} | "
            f"Active: {world.active_player.name}",
            (50, 25),
        )

        for tile_id, tile in self.board.tiles.items():
            if tile.building and not is_campus:
                continue

            rect = self.rects[tile_id]

            if tile_id in visible_tiles:
                self.display.blit(
                    self.visibility_overlay, rect.topleft
                )

                pygame.draw.rect(
                    self.display,
                    "#68aaff",
                    rect.inflate(-8, -8),
                    3,
                )

            if tile_id == inspected_tile:
                pygame.draw.rect(
                    self.display,
                    "#8bbcff",
                    rect.inflate(-16, -16),
                    4,
                )

            if tile_id in legal_moves:
                pygame.draw.rect(
                    self.display,
                    GOLD,
                    rect.inflate(-8, -8),
                    4,
                )

            position = (stage, tile_id)
            if position in EXITS:
                self.text("EXIT", (rect.x + 4, rect.bottom - 18),
                          color=DOOR, small=True)
            elif position in STAIRS:
                self.text("STAIRS", (rect.x + 4, rect.bottom - 18),
                          color=GOLD, small=True)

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
                    GOLD,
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
        pygame.draw.rect(self.display, "#19232e", panel, border_radius=10)
        pygame.draw.rect(self.display, "#89734d", panel, width=1, border_radius=10)
        self.text("Game stats", (panel.left + 20, panel.top + 18))

        for index, (label, value) in enumerate(self.stats.items()):
            y = panel.top + 60 + index * 35
            if index:
                pygame.draw.line(
                    self.display, "#34414b",
                    (panel.left + 20, y - 7), (panel.right - 20, y - 7),
                )
            self.text(label, (panel.left + 20, y), small=True)
            value_image = self.small_font.render(str(value), True, GOLD)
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
