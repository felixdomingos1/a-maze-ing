"""Screen layout: the maze next to (or above) an information panel."""

from __future__ import annotations

import shutil
from itertools import zip_longest
from typing import List, Tuple

from amazeing.display import (
    BLOCK,
    COMPACT_CELL,
    ENTRY_MARK,
    EXIT_MARK,
    WIDE_CELL,
    Renderer,
)
from amazeing.style import (
    COLOURS,
    ENTRY_COLOUR,
    EXIT_COLOUR,
    FRAME_COLOUR,
    LABEL_COLOUR,
    NOTICE_COLOUR,
    PATH_COLOUR,
    TITLE_COLOUR,
    paint,
    visible_length,
)
from mazegen import MazeGenerator

CLEAR_SCREEN: str = "\033[H\033[2J"
MARGIN: str = "  "
GAP: str = "   "
PANEL_INNER: int = 30                   # text columns inside the panel
PANEL_WIDTH: int = PANEL_INNER + 4      # plus borders and padding
RESERVED_ROWS: int = 5                  # blank lines, message and prompt


class Screen:
    """Compose the full interactive screen.

    Attributes:
        renderer: Maze renderer (colours, path visibility, cell width).
    """

    def __init__(self, renderer: Renderer) -> None:
        """Keep the *renderer* used to draw the maze."""
        self.renderer: Renderer = renderer

    def show(self, maze: MazeGenerator, message: str) -> None:
        """Clear the terminal and print the maze, the panel and *message*."""
        size = shutil.get_terminal_size()
        text = self.compose(maze, size.columns, size.lines)
        print(f"{CLEAR_SCREEN}\n{text}\n")
        width = 2 * maze.width + 1 + len(MARGIN)
        if width > size.columns:
            self._notice(f"The terminal is too narrow: this maze needs "
                         f"{width} columns.")
        if maze.pattern_skipped:
            self._notice("Error: no room for the '42' pattern (maze too "
                         "small, or entry/exit in the way).")
        if message:
            print(MARGIN + self._paint(message, LABEL_COLOUR))

    def prompt(self) -> str:
        """Return the text shown before the user's input."""
        return f"{MARGIN}{self._paint('Choice ›', TITLE_COLOUR)} "

    def compose(self, maze: MazeGenerator, columns: int, rows: int) -> str:
        """Return the maze and the panel laid out for a terminal size.

        Wide cells are preferred; compact cells are used when they are the
        only way to fit. The panel goes on the right if there is room.
        """
        panel = self.panel(maze)
        self.renderer.cell_width, beside = self._layout(
            maze, len(panel), columns, rows)
        picture = self.renderer.render(maze).split("\n")
        if not beside:
            return "\n".join(MARGIN + line
                             for line in picture + [""] + panel)
        blank = " " * visible_length(picture[0])
        return "\n".join(
            (MARGIN + left + GAP + right).rstrip()
            for left, right in zip_longest(
                picture + [blank] * (len(panel) - len(picture)),
                panel, fillvalue="")
        )

    @staticmethod
    def _layout(maze: MazeGenerator, panel_rows: int, columns: int,
                rows: int) -> Tuple[int, bool]:
        """Return the best ``(cell_width, panel_beside)`` for the terminal."""
        picture_rows = 2 * maze.height + 1
        fits_width: List[Tuple[int, bool]] = []
        for cell in (WIDE_CELL, COMPACT_CELL):
            for beside in (True, False):
                width = len(MARGIN) + (cell + 1) * maze.width + 1
                height = picture_rows + 1 + panel_rows
                if beside:
                    width += len(GAP) + PANEL_WIDTH
                    height = max(picture_rows, panel_rows)
                if width > columns:
                    continue
                if height + RESERVED_ROWS <= rows:
                    return cell, beside
                fits_width.append((cell, beside))
        return fits_width[0] if fits_width else (COMPACT_CELL, False)

    def panel(self, maze: MazeGenerator) -> List[str]:
        """Return the lines of the framed panel: details, legend and menu."""
        renderer = self.renderer
        wall_name, _ = COLOURS[renderer.wall_index]
        pattern_name, pattern_colour = COLOURS[renderer.pattern_index]
        details = [
            self._row("Size", f"{maze.width} × {maze.height}"),
            self._row("Type", "Perfect" if maze.perfect else "Pac-Man"),
            self._row("Algorithm", maze.algorithm.capitalize()),
            self._row("Seed", str(maze.seed)),
            self._row("Shortest path", f"{len(maze.solve())} steps"),
        ]
        legend = [
            self._legend(ENTRY_MARK, ENTRY_COLOUR, "Entry")
            + self._legend(EXIT_MARK, EXIT_COLOUR, "Exit"),
            self._legend("━", PATH_COLOUR, "Path")
            + self._legend(BLOCK, pattern_colour, "42"),
        ]
        menu = [
            self._option("1", "New maze"),
            self._option("2", "Shortest path",
                         "shown" if renderer.show_path else "hidden"),
            self._option("3", "Wall colour", wall_name),
            self._option("4", "'42' colour", pattern_name),
            self._option("5", "Quit"),
        ]
        title = self._paint("A-MAZE-ING", TITLE_COLOUR)
        lines = [self._rule("╭", "╮"), self._framed(title)]
        for section in (details, legend, menu):
            lines.append(self._rule("├", "┤"))
            lines.extend(self._framed(row) for row in section)
        lines.append(self._rule("╰", "╯"))
        return lines

    def _paint(self, text: str, colour: str) -> str:
        """Colour *text* if the renderer uses colours."""
        return paint(text, colour, self.renderer.colour)

    def _notice(self, text: str) -> None:
        """Print a highlighted warning line."""
        print(MARGIN + self._paint(text, NOTICE_COLOUR))

    def _rule(self, left: str, right: str) -> str:
        """Return a horizontal line of the panel frame."""
        return self._paint(left + "─" * (PANEL_INNER + 2) + right,
                           FRAME_COLOUR)

    def _framed(self, text: str) -> str:
        """Return *text* padded between the two sides of the frame."""
        side = self._paint("│", FRAME_COLOUR)
        padding = " " * (PANEL_INNER - visible_length(text))
        return f"{side} {text}{padding} {side}"

    def _row(self, label: str, value: str) -> str:
        """Return a detail line: label on the left, value on the right."""
        room = PANEL_INNER - len(label) - 1
        if len(value) > room:
            value = value[:room - 1] + "…"
        return self._paint(label, LABEL_COLOUR) + value.rjust(room + 1)

    def _legend(self, mark: str, colour: str, name: str) -> str:
        """Return one legend entry, half a panel wide."""
        return (self._paint(mark, colour) + " "
                + name.ljust(PANEL_INNER // 2 - 2))

    def _option(self, key: str, name: str, state: str = "") -> str:
        """Return a menu line: key, action and its current state."""
        room = PANEL_INNER - len(key) - 2 - len(name)
        return (self._paint(key, TITLE_COLOUR) + "  " + name
                + self._paint(state.rjust(room), LABEL_COLOUR))
