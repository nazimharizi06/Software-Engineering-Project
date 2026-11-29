from dataclasses import dataclass
import math

@dataclass(frozen=True)
class Tile:
    tile_id: str
    stage_id: str
    column: int
    row: int
    area: str
    building: bool = False
    
class Board:
    def __init__(
        self,
        stage_id,
        columns,
        rows,
        area_for,
        building_tiles=(),
        doors=(),
        windows=(),
    ):
        self.stage_id = stage_id
        self.columns = columns
        self.rows = rows
        
        self.tiles = {}
        self.positions = {}
        self.doors = {frozenset(pair) for pair in doors}
        self.windows = {frozenset(pair) for pair in windows}

        for row in range(rows):
            for column in range(columns):
                tile_id = tile_at(stage_id, (column, row))
                tile = Tile(
                    tile_id = tile_id,
                    stage_id = stage_id,
                    column = column,
                    row = row,
                    area = area_for(column, row),
                    building = tile_id in building_tiles,
                )
                
                self.tiles[tile_id] = tile
                self.positions[(column, row)] = tile_id
                
    def cardinal_connection(self, source_id, target_id):
        if source_id not in self.tiles or target_id not in self.tiles:
            return False

        source = self.tiles[source_id]
        target = self.tiles[target_id]

        if source.building or target.building:
            return False

        distance = (
            abs(source.column - target.column)
            + abs(source.row - target.row)
        )

        if distance != 1:
            return False

        return (
            source.area == target.area
            or frozenset((source_id, target_id)) in self.doors
        )

    def can_step(self, source_id, target_id):
        if source_id not in self.tiles or target_id not in self.tiles:
            return False

        source = self.tiles[source_id]
        target = self.tiles[target_id]

        if source.building or target.building:
            return False

        dx = target.column - source.column
        dy = target.row - source.row

        if max(abs(dx), abs(dy)) != 1:
            return False

        if dx == 0 or dy == 0:
            return self.cardinal_connection(source_id, target_id)

        horizontal_id = self.positions.get(
            (source.column + dx, source.row)
        )
        vertical_id = self.positions.get(
            (source.column, source.row + dy)
        )

        if horizontal_id is None or vertical_id is None:
            return False

        return all((
            self.cardinal_connection(source_id, horizontal_id),
            self.cardinal_connection(horizontal_id, target_id),
            self.cardinal_connection(source_id, vertical_id),
            self.cardinal_connection(vertical_id, target_id),
        ))
        
    def sight_crosses_edge(self, source_id, target_id, offset):
        """
        offset is the crossing position along an edge, from 0 to 1.
        Door and window openings occupy the middle third of their edge.
        """
        source = self.tiles[source_id]
        target = self.tiles[target_id]
        if source.building or target.building:
            return False

        if source.area == target.area:
            return True

        edge = frozenset((source_id, target_id))
        return (
            (edge in self.doors or edge in self.windows)
            and 1 / 3 <= offset <= 2 / 3
        )

    def can_see(self, source_id, target_id):
        if source_id not in self.tiles or target_id not in self.tiles:
            return False

        source = self.tiles[source_id]
        target = self.tiles[target_id]

        if source.building or target.building:
            return False

        if source_id == target_id:
            return True

        x = source.column
        y = source.row

        start_x = x + 0.5
        start_y = y + 0.5

        dx = target.column - x
        dy = target.row - y

        step_x = 1 if dx > 0 else -1
        step_y = 1 if dy > 0 else -1

        delta_x = 1 / abs(dx) if dx else math.inf
        delta_y = 1 / abs(dy) if dy else math.inf

        next_x = delta_x / 2
        next_y = delta_y / 2

        while (x, y) != (target.column, target.row):
            current_id = self.positions[(x, y)]

            if math.isclose(
                next_x,
                next_y,
                rel_tol=0,
                abs_tol=1e-10,
            ):
                # The ray passes exactly through a tile corner.
                # Require all four surrounding tiles to share an
                # open area, preventing sight through wall corners.
                positions = (
                    (x, y),
                    (x + step_x, y),
                    (x, y + step_y),
                    (x + step_x, y + step_y),
                )

                tiles = [
                    self.tiles[self.positions[position]]
                    for position in positions
                ]

                if (
                    any(tile.building for tile in tiles)
                    or len({tile.area for tile in tiles}) != 1
                ):
                    return False

                x += step_x
                y += step_y

                next_x += delta_x
                next_y += delta_y

            elif next_x < next_y:
                neighbor_id = self.positions[(x + step_x, y)]
                crossing_y = start_y + next_x * dy

                if not self.sight_crosses_edge(
                    current_id,
                    neighbor_id,
                    crossing_y - y,
                ):
                    return False

                x += step_x
                next_x += delta_x

            else:
                neighbor_id = self.positions[(x, y + step_y)]
                crossing_x = start_x + next_y * dx

                if not self.sight_crosses_edge(
                    current_id,
                    neighbor_id,
                    crossing_x - x,
                ):
                    return False

                y += step_y
                next_y += delta_y

        return True

    def tiles_that_see(self, target_id):
        return {
            tile_id
            for tile_id in self.tiles
            if self.can_see(tile_id, target_id)
        }
        
BUILDING_NAMES = {
    "K": "Kunsela Hall",
    "D": "Donovan Hall",
    "S": "Student Center",
    "L": "Cayan Library",
    "C": "Campus Center",
    "F": "Wildcat Field House",
}

CAMPUS_LAYOUT = (
    "..................",
    "..........CCC.....",
    "...KKK....CCCC....",
    "..KKKK............",
    "....KK.DD.DD..FFF.",
    ".......DDDDD.FFFF.",
    ".LLL...DDDDD.FFFF.",
    ".LLLL.............",
    "..LL...SSSSS......",
    "........SSS.......",
    "..................",
)

# Each floor pairs its tile sketch with names for its rooms.
# A hash marks a blocked cell and h marks the hall.
FLOORS = {
    "kunsela_1": ((
        "####aaa###",
        "####aaa###",
        "####hhhrr#",
        "hhhhhhhhh#",
        "ccch##hhh#",
        "######hbb#",
        "######hbb#",
    ), {"a": "Auditorium", "r": "Classroom A129", "c": "West classrooms", "b": "Bookstore"}),
    "kunsela_2": ((
        "####rr####",
        "####rr#ff#",
        "####hh#ff#",
        "hhhhhhhhh#",
        "ccch##hhh#",
        "######hss#",
        "######hss#",
    ), {"r": "Registrar", "f": "Advising", "c": "Classroom C212", "s": "Study room"}),
    "donovan_1": ((
        "##aa##bb##",
        "##aa##bb##",
        "hhhhhhhhhh",
        "ww#hllh#ee",
        "##hhllhh##",
        "hhhhhhhhhh",
        "ssss#htttt",
    ), {"a": "Project room", "b": "Faculty offices", "w": "Lecture room G155",
        "l": "Computer lab", "e": "Classroom G225", "s": "Commons", "t": "Seminar room"}),
    "donovan_2": ((
        "###mmoo###",
        "###mmoo###",
        "###hhhh###",
        "###h##h###",
        "###hhhh###",
        "hhhhhhhhhh",
        "ssss##tttt",
    ), {"m": "Mac Lab 2147", "o": "Faculty offices", "s": "Seminar room", "t": "Study room"}),
    "student_center_1": ((
        "##oooh##",
        "llhhhhee",
        "llhhhhee",
        "#llllh##",
    ), {"o": "Club office", "l": "Lounge", "e": "Event room"}),
    "student_center_2": ((
        "##oooh##",
        "##hhhhss",
        "##hhhhss",
        "###sssss",
    ), {"o": "Student organizations", "s": "Study lounge"}),
    "library_1": ((
        "##ssss##",
        "#sssssr#",
        "#shhhrr#",
        "ddhhhhrr",
        "ddhh####",
    ), {"s": "Stacks", "r": "Reading room", "d": "Circulation desk"}),
    "library_2": ((
        "##aaaa##",
        "#aahhbb#",
        "#hhhhh##",
        "#qqhhh##",
        "#qq#####",
    ), {"a": "Group study A", "b": "Group study B", "q": "Quiet study"}),
    "campus_center_1": ((
        "###sss##",
        "#ddshhh#",
        "#dddhhhg",
        "ddddhhgg",
        "ddddhh##",
    ), {"s": "Servery", "d": "Dining hall", "g": "Games room"}),
    "campus_center_2": ((
        "###mmm##",
        "###hhhh#",
        "##shhh##",
        "##sshh##",
    ), {"m": "Meeting room", "s": "Mezzanine seating"}),
    "field_house_1": ((
        "#cccccc##",
        "#cccccc##",
        "#cccccc##",
        "#hhhhhhhh",
        "llhhkkeee",
        "llhhkkeee",
    ), {"c": "Court", "l": "Lobby", "k": "Locker rooms", "e": "Equipment storage"}),
    "field_house_2": ((
        "#######ff",
        "#######ff",
        "#######hh",
        "#hhhhhhhh",
        "##hh#####",
    ), {"f": "Fitness room"}),
}


def tile_at(stage, position):
    column, row = position
    return f"{stage}:{column},{row}"


def create_board(stage, layout, area_names):
    columns = len(layout[0])
    if any(len(row) != columns for row in layout):
        raise ValueError(f"{stage}: all layout rows must have equal length")

    campus = stage == "campus"
    blocked = []
    room_edges = {}
    for row, line in enumerate(layout):
        for column, area in enumerate(line):
            tile_id = tile_at(stage, (column, row))
            if area == "#" or (campus and area != "."):
                blocked.append(tile_id)
                continue
            if campus:
                continue

            for x, y in ((column + 1, row), (column, row + 1)):
                if x >= columns or y >= len(layout):
                    continue
                neighbor = layout[y][x]
                if neighbor in ("#", area):
                    continue

                edge = (tile_id, tile_at(stage, (x, y)))
                room_edges.setdefault(frozenset((area, neighbor)), []).append(edge)

    # The first edge for each adjoining pair is a door. Long hall walls
    # get a separate window at the far end.
    preferred_doors = {
        "kunsela_1": (((2, 3), (2, 4)), ((7, 2), (7, 3))),
        "campus_center_1": (((6, 2), (7, 2)),),
    }
    for first, second in preferred_doors.get(stage, ()):
        x, y = first
        next_x, next_y = second
        areas = frozenset((layout[y][x], layout[next_y][next_x]))
        edge = (tile_at(stage, first), tile_at(stage, second))
        edges = room_edges[areas]
        edges.remove(edge)
        edges.insert(0, edge)

    doors = [edges[0] for edges in room_edges.values()]
    windows = [
        edges[-1]
        for areas, edges in room_edges.items()
        if "h" in areas and len(edges) >= 3
    ]
    return Board(
        stage_id=stage,
        columns=columns,
        rows=len(layout),
        area_for=lambda column, row: area_names.get(
            layout[row][column], layout[row][column]
        ),
        building_tiles=blocked,
        doors=doors,
        windows=windows,
    )


def create_boards():
    boards = {"campus": create_board("campus", CAMPUS_LAYOUT, {".": "outside"})}
    for stage, (layout, rooms) in FLOORS.items():
        hall = "Spectator concourse" if stage == "field_house_2" else "Hallway"
        boards[stage] = create_board(stage, layout, {"h": hall, **rooms})
    return boards


# Campus approach, footprint cell, first floor, exit trigger, arrival tile.
BUILDING_DOORS = (
    ((1, 3), (2, 3), "kunsela_1", (0, 3), (1, 3)),
    ((6, 3), (5, 3), "kunsela_1", (8, 3), (7, 3)),
    ((8, 7), (8, 6), "donovan_1", (5, 6), (5, 5)),
    ((11, 7), (11, 8), "student_center_1", (5, 3), (5, 2)),
    ((4, 6), (3, 6), "library_1", (2, 4), (3, 4)),
    ((10, 3), (10, 2), "campus_center_1", (4, 4), (5, 4)),
    ((13, 4), (14, 4), "field_house_1", (2, 5), (2, 4)),
)

# Building, lower trigger and landing, upper trigger and landing.
STAIR_PAIRS = (
    ("kunsela", (6, 2), (6, 3), (5, 2), (5, 3)),
    ("donovan", (6, 4), (6, 5), (6, 4), (6, 5)),
    ("student_center", (5, 0), (5, 1), (5, 0), (5, 1)),
    ("library", (5, 3), (4, 3), (4, 2), (3, 2)),
    ("campus_center", (6, 1), (5, 1), (5, 2), (4, 2)),
    ("field_house", (3, 5), (3, 4), (3, 4), (3, 3)),
)

ENTRANCES = {}
EXITS = {}
STAIRS = {}

for approach, footprint, stage, trigger, landing in BUILDING_DOORS:
    outside = tile_at("campus", approach)
    wall = tile_at("campus", footprint)
    ENTRANCES[("campus", outside, wall)] = (stage, tile_at(stage, landing))
    EXITS[(stage, tile_at(stage, trigger))] = ("campus", outside)

for building, lower_trigger, lower_landing, upper_trigger, upper_landing in STAIR_PAIRS:
    lower = f"{building}_1"
    upper = f"{building}_2"
    STAIRS[(lower, tile_at(lower, lower_trigger))] = (
        upper, tile_at(upper, upper_landing)
    )
    STAIRS[(upper, tile_at(upper, upper_trigger))] = (
        lower, tile_at(lower, lower_landing)
    )


def resolve_move(boards, stage_id, source_id, target_id):
    entrance = ENTRANCES.get((stage_id, source_id, target_id))
    if entrance is not None:
        return entrance

    if not boards[stage_id].can_step(source_id, target_id):
        return None

    target = (stage_id, target_id)
    return EXITS.get(target) or STAIRS.get(target) or target
