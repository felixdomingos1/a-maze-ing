#!/usr/bin/env python3
"""A-Maze-ing: generate a maze from a config file, save it and display it.

Usage:
    python3 a_maze_ing.py config.txt
"""

from __future__ import annotations

import io
import random
import sys
from typing import List

from amazeing.config import Config, ConfigError, load_config
from amazeing.display import Renderer
from amazeing.output import OutputError, write_maze
from amazeing.screen import Screen
from amazeing.style import colour_supported
from mazegen import MazeError, MazeGenerator


def build_maze(config: Config) -> MazeGenerator:
    """Create and generate the maze described by *config*.

    Raises:
        MazeError: If the parameters are impossible.
    """
    maze = MazeGenerator(
        width=config.width,
        height=config.height,
        entry=config.entry,
        exit=config.exit,
        perfect=config.perfect,
        seed=config.seed,
        algorithm=config.algorithm,
    )
    maze.generate()
    return maze


def warn_pattern(maze: MazeGenerator) -> None:
    """Print an error message if the "42" could not be drawn."""
    if maze.pattern_skipped:
        print("Error: the maze is too small (or the entry/exit is in the "
              "way) to draw the '42' pattern; it was omitted.",
              file=sys.stderr)


def interactive_loop(maze: MazeGenerator, config: Config) -> None:
    """Run the user menu until the user quits (or stdin is closed)."""
    renderer = Renderer(colour_supported())
    screen = Screen(renderer)
    message = f"Maze written to '{config.output_file}'."
    while True:
        screen.show(maze, message)
        try:
            choice = input(screen.prompt()).strip()
        except EOFError:
            print()
            return
        message = ""
        if choice == "1":
            maze.generate(seed=random.randrange(2 ** 32))
            write_maze(maze, config.output_file)
            message = f"New maze written to '{config.output_file}'."
        elif choice == "2":
            renderer.show_path = not renderer.show_path
        elif choice == "3":
            renderer.next_wall_colour()
        elif choice == "4":
            renderer.next_pattern_colour()
        elif choice == "5":
            return
        else:
            message = f"Invalid choice '{choice}'. Type a number from 1 to 5."


def main(argv: List[str]) -> int:
    """Program entry point; returns the process exit code."""
    if len(argv) != 1:
        print("Usage: python3 a_maze_ing.py <config_file>", file=sys.stderr)
        return 1
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")   # box-drawing characters
    try:
        config = load_config(argv[0])
        maze = build_maze(config)
        write_maze(maze, config.output_file)
        if not sys.stdin.isatty():
            warn_pattern(maze)
            print(Renderer(colour_supported()).render(maze))
            return 0
        interactive_loop(maze, config)
    except (ConfigError, MazeError) as error:
        print(f"Configuration error: {error}", file=sys.stderr)
        return 1
    except OutputError as error:
        print(f"Output error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        print("\nInterrupted. Bye!")
        sys.exit(130)
    except Exception as error:  # last safety net: never show a traceback
        print(f"Unexpected error: {error}", file=sys.stderr)
        sys.exit(1)
