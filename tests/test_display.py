"""Unit tests for the terminal renderer and the screen layout (pytest)."""

from __future__ import annotations

import pytest

from amazeing.display import ENTRY_MARK, EXIT_MARK, Renderer
from amazeing.screen import PANEL_WIDTH, Screen
from amazeing.style import visible_length
from mazegen import MazeGenerator

UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8
# Every line glyph -> the sides of its character box that it touches.
ARMS = {
    "╵": 1, "╶": 2, "╷": 4, "╴": 8, "│": 5, "─": 10, "┃": 5, "━": 10,
    "╭": 6, "╮": 12, "╰": 3, "╯": 9, "┏": 6, "┓": 12, "┗": 3, "┛": 9,
    "├": 7, "┤": 13, "┬": 14, "┴": 11, "┼": 15,
    "┠": 7, "┨": 13, "┯": 14, "┷": 11,
}


def make(width: int = 20, height: int = 15, perfect: bool = False,
         seed: int = 42) -> MazeGenerator:
    """Return a generated maze."""
    maze = MazeGenerator(width, height, perfect=perfect, seed=seed)
    maze.generate()
    return maze


@pytest.mark.parametrize("size", [(1, 2), (2, 1), (3, 3), (9, 7), (20, 15)])
@pytest.mark.parametrize("cell_width", [1, 3])
@pytest.mark.parametrize("perfect", [True, False])
@pytest.mark.parametrize("seed", range(5))
def test_lines_are_continuous(size: tuple[int, int], cell_width: int,
                              perfect: bool, seed: int) -> None:
    """No wall line is broken: every arm meets the next character's arm."""
    renderer = Renderer(colour=False)
    renderer.cell_width = cell_width
    rows = renderer.render(make(*size, perfect, seed)).split("\n")
    assert len(rows) == 2 * size[1] + 1
    assert {len(row) for row in rows} == {(cell_width + 1) * size[0] + 1}
    arms = [[ARMS.get(char, 0) for char in row] for row in rows]
    for y, row in enumerate(arms):
        for x, arm in enumerate(row):
            right = row[x + 1] if x + 1 < len(row) else 0
            below = arms[y + 1][x] if y + 1 < len(arms) else 0
            assert bool(arm & RIGHT) == bool(right & LEFT)
            assert bool(arm & DOWN) == bool(below & UP)


@pytest.mark.parametrize("cell_width", [1, 3])
def test_path_is_drawn_from_entry_to_exit(cell_width: int) -> None:
    """Following the path glyphs from the entry leads to the exit."""
    maze = make()
    renderer = Renderer(colour=False)
    renderer.cell_width = cell_width
    hidden = renderer.render(maze)
    assert ENTRY_MARK in hidden and EXIT_MARK in hidden
    renderer.show_path = True
    rows = renderer.render(maze).split("\n")
    step = cell_width + 1
    for x, y in maze.solution_cells()[1:-1]:
        assert rows[2 * y + 1][step * x + 1 + cell_width // 2] in "┃━┏┓┗┛"


def test_colour_does_not_change_the_picture() -> None:
    """Colour codes take no room, and are absent when disabled."""
    maze = make()
    plain = Renderer(colour=False).render(maze).split("\n")
    coloured = Renderer().render(maze).split("\n")
    assert "\033" not in "".join(plain)
    assert [len(row) for row in plain] == [visible_length(r)
                                           for r in coloured]


@pytest.mark.parametrize("columns, rows, cell_width", [
    (130, 40, 3), (85, 60, 3), (80, 40, 1), (50, 60, 1),
])
def test_layout_fits_the_terminal(columns: int, rows: int,
                                  cell_width: int) -> None:
    """The layout adapts to the terminal and never overflows its width."""
    screen = Screen(Renderer())
    text = screen.compose(make(), columns, rows)
    assert screen.renderer.cell_width == cell_width
    assert max(visible_length(line) for line in text.split("\n")) <= columns


def test_panel_is_aligned_with_a_huge_seed() -> None:
    """A very long seed is shortened instead of breaking the frame."""
    panel = Screen(Renderer()).panel(make(seed=10 ** 60))
    assert {visible_length(line) for line in panel} == {PANEL_WIDTH}
