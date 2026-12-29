"""Terminal rendering of a maze with continuous box-drawing lines."""

from __future__ import annotations

from itertools import groupby
from typing import Dict, List, Set, Tuple

from amazeing.style import (
    COLOURS,
    ENTRY_COLOUR,
    EXIT_COLOUR,
    PATH_COLOUR,
    paint,
)
from mazegen import EAST, NORTH, SOUTH, WEST, Coord, MazeGenerator

ENTRY_MARK: str = "●"
EXIT_MARK: str = "◆"
BLOCK: str = "█"
WIDE_CELL: int = 3
COMPACT_CELL: int = 1

# Inner corners: the set of wall segments touching the corner -> glyph.
WALL_GLYPHS: Dict[int, str] = {
    0: " ",
    NORTH: "╵", EAST: "╶", SOUTH: "╷", WEST: "╴",
    NORTH | SOUTH: "│", EAST | WEST: "─",
    EAST | SOUTH: "╭", SOUTH | WEST: "╮",
    NORTH | EAST: "╰", NORTH | WEST: "╯",
    NORTH | EAST | SOUTH: "├", NORTH | SOUTH | WEST: "┤",
    EAST | SOUTH | WEST: "┬", NORTH | EAST | WEST: "┴",
    NORTH | EAST | SOUTH | WEST: "┼",
}
# Outer frame: same idea, the inner walls (thin) join the thick border.
FRAME_GLYPHS: Dict[int, str] = {
    EAST | SOUTH: "┏", SOUTH | WEST: "┓",
    NORTH | EAST: "┗", NORTH | WEST: "┛",
    EAST | WEST: "━", NORTH | SOUTH: "┃",
    EAST | SOUTH | WEST: "┯", NORTH | EAST | WEST: "┷",
    NORTH | EAST | SOUTH: "┠", NORTH | SOUTH | WEST: "┨",
}
# Solution path: the directions the path leaves the cell by -> glyph.
PATH_GLYPHS: Dict[int, str] = {
    NORTH | SOUTH: "┃", EAST | WEST: "━",
    EAST | SOUTH: "┏", SOUTH | WEST: "┓",
    NORTH | EAST: "┗", NORTH | WEST: "┛",
}
STEPS: Dict[Coord, int] = {
    (0, -1): NORTH, (1, 0): EAST, (0, 1): SOUTH, (-1, 0): WEST,
}

Piece = Tuple[str, str]
"""A ``(text, colour)`` pair."""


class Renderer:
    """Draw a :class:`MazeGenerator` in the terminal.

    The picture alternates wall rows (``2 * height + 1`` lines in total) and
    cell rows. In both, corners/vertical walls take 1 column and cells take
    ``cell_width`` columns.

    Attributes:
        wall_index: Index in ``COLOURS`` of the wall colour.
        pattern_index: Index in ``COLOURS`` of the "42" colour.
        show_path: Whether the shortest path is displayed.
        colour: Whether ANSI colours are used.
        cell_width: Columns per cell (``WIDE_CELL`` or ``COMPACT_CELL``).
    """

    def __init__(self, colour: bool = True) -> None:
        """Start with blue walls, a golden "42" and the path hidden."""
        self.wall_index: int = 0
        self.pattern_index: int = 3
        self.show_path: bool = False
        self.colour: bool = colour
        self.cell_width: int = WIDE_CELL
        self._links: Dict[Coord, int] = {}

    def next_wall_colour(self) -> str:
        """Cycle to the next wall colour and return its name."""
        self.wall_index = (self.wall_index + 1) % len(COLOURS)
        return COLOURS[self.wall_index][0]

    def next_pattern_colour(self) -> str:
        """Cycle to the next "42" colour and return its name."""
        self.pattern_index = (self.pattern_index + 1) % len(COLOURS)
        return COLOURS[self.pattern_index][0]

    def render(self, maze: MazeGenerator) -> str:
        """Return the picture of *maze* as a string."""
        self._links = self._path_links(maze) if self.show_path else {}
        lines: List[str] = []
        for y in range(maze.height):
            lines.append(self._join(self._wall_row(maze, y)))
            lines.append(self._join(self._cell_row(maze, y)))
        lines.append(self._join(self._wall_row(maze, maze.height)))
        return "\n".join(lines)

    def _join(self, pieces: List[Piece]) -> str:
        """Concatenate pieces, merging neighbours of the same colour."""
        return "".join(
            paint("".join(text for text, _ in group), colour, self.colour)
            for colour, group in groupby(pieces, key=lambda piece: piece[1])
        )

    @staticmethod
    def _path_links(maze: MazeGenerator) -> Dict[Coord, int]:
        """Map each path cell to the directions the path leaves it by."""
        path = maze.solution_cells()
        links: Dict[Coord, int] = {cell: 0 for cell in path}
        for (x1, y1), (x2, y2) in zip(path, path[1:]):
            links[(x1, y1)] |= STEPS[(x2 - x1, y2 - y1)]
            links[(x2, y2)] |= STEPS[(x1 - x2, y1 - y2)]
        return links

    def _wall_row(self, maze: MazeGenerator, y: int) -> List[Piece]:
        """Corners and horizontal walls above row *y* of cells."""
        wall = COLOURS[self.wall_index][1]
        pattern = COLOURS[self.pattern_index][1]
        line = "━" if y in (0, maze.height) else "─"
        pieces: List[Piece] = []
        for x in range(maze.width + 1):
            pieces.append((self._corner(maze, x, y), wall))
            if x == maze.width:
                break
            if self._wall_above(maze, x, y):
                pieces.append((line * self.cell_width, wall))
            elif self._inside_pattern(maze, (x, y - 1), (x, y)):
                pieces.append((BLOCK * self.cell_width, pattern))
            elif self._links.get((x, y), 0) & NORTH:
                pieces.append(("┃".center(self.cell_width), PATH_COLOUR))
            else:
                pieces.append((" " * self.cell_width, ""))
        return pieces

    def _cell_row(self, maze: MazeGenerator, y: int) -> List[Piece]:
        """Vertical walls and cell contents of row *y*."""
        wall = COLOURS[self.wall_index][1]
        pattern = COLOURS[self.pattern_index][1]
        pieces: List[Piece] = []
        for x in range(maze.width + 1):
            if self._wall_left(maze, x, y):
                pieces.append(("┃" if x in (0, maze.width) else "│", wall))
            elif self._inside_pattern(maze, (x - 1, y), (x, y)):
                pieces.append((BLOCK, pattern))
            elif self._links.get((x, y), 0) & WEST:
                pieces.append(("━", PATH_COLOUR))
            else:
                pieces.append((" ", ""))
            if x < maze.width:
                pieces.extend(self._cell(maze, (x, y), pattern))
        return pieces

    def _cell(self, maze: MazeGenerator, cell: Coord,
              pattern: str) -> List[Piece]:
        """Content of a cell: entry, exit, "42", path or empty."""
        if cell in maze.pattern_cells:
            return [(BLOCK * self.cell_width, pattern)]
        links = self._links.get(cell, 0)
        middle: Piece = (PATH_GLYPHS.get(links, " "), PATH_COLOUR)
        if cell == maze.entry:
            middle = (ENTRY_MARK, ENTRY_COLOUR)
        elif cell == maze.exit:
            middle = (EXIT_MARK, EXIT_COLOUR)
        side = self.cell_width // 2
        return [
            (("━" if links & WEST else " ") * side, PATH_COLOUR),
            middle,
            (("━" if links & EAST else " ") * side, PATH_COLOUR),
        ]

    @staticmethod
    def _inside_pattern(maze: MazeGenerator, first: Coord,
                        second: Coord) -> bool:
        """Return True if both cells belong to the "42"."""
        cells: Set[Coord] = maze.pattern_cells
        return first in cells and second in cells

    def _wall_above(self, maze: MazeGenerator, x: int, y: int) -> bool:
        """Return True if a line is drawn on top of cell ``(x, y)``.

        Walls between two "42" cells are filled instead of drawn, so the
        digits look like solid shapes.
        """
        if not 0 <= x < maze.width:
            return False
        if y in (0, maze.height):
            return True
        return (maze.has_wall(x, y, NORTH)
                and not self._inside_pattern(maze, (x, y - 1), (x, y)))

    def _wall_left(self, maze: MazeGenerator, x: int, y: int) -> bool:
        """Return True if a line is drawn on the left of cell ``(x, y)``."""
        if not 0 <= y < maze.height:
            return False
        if x in (0, maze.width):
            return True
        return (maze.has_wall(x, y, WEST)
                and not self._inside_pattern(maze, (x - 1, y), (x, y)))

    def _corner(self, maze: MazeGenerator, x: int, y: int) -> str:
        """Glyph joining the walls that meet at the corner ``(x, y)``.

        ``(x, y)`` is the top-left corner of the cell ``(x, y)``.
        """
        arms = 0
        if self._wall_left(maze, x, y - 1):
            arms |= NORTH
        if self._wall_above(maze, x, y):
            arms |= EAST
        if self._wall_left(maze, x, y):
            arms |= SOUTH
        if self._wall_above(maze, x - 1, y):
            arms |= WEST
        if x in (0, maze.width) or y in (0, maze.height):
            return FRAME_GLYPHS[arms]
        return WALL_GLYPHS[arms]
