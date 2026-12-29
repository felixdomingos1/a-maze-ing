"""Colour helpers shared by the maze renderer and the screen layout."""

from __future__ import annotations

import os
import re
import sys
from typing import Tuple

RESET: str = "\033[0m"
ANSI_PATTERN: re.Pattern[str] = re.compile(r"\033\[[0-9;]*m")

# (name, ANSI foreground code) - colours the user can rotate through.
COLOURS: Tuple[Tuple[str, str], ...] = (
    ("sky", "\033[38;5;75m"),
    ("silver", "\033[38;5;250m"),
    ("emerald", "\033[38;5;78m"),
    ("gold", "\033[38;5;220m"),
    ("coral", "\033[38;5;209m"),
    ("rose", "\033[38;5;211m"),
    ("violet", "\033[38;5;141m"),
)
ENTRY_COLOUR: str = "\033[1;38;5;83m"    # bright green
EXIT_COLOUR: str = "\033[1;38;5;203m"    # bright red
PATH_COLOUR: str = "\033[1;38;5;51m"     # bright cyan
FRAME_COLOUR: str = "\033[38;5;242m"     # grey
LABEL_COLOUR: str = "\033[38;5;246m"     # light grey
TITLE_COLOUR: str = "\033[1m"            # bold
NOTICE_COLOUR: str = "\033[38;5;220m"    # yellow


def colour_supported() -> bool:
    """Return True if standard output is a terminal that accepts colours.

    The ``NO_COLOR`` convention (https://no-color.org) is respected.
    """
    return (sys.stdout.isatty()
            and not os.environ.get("NO_COLOR")
            and os.environ.get("TERM") != "dumb")


def paint(text: str, colour: str, enabled: bool = True) -> str:
    """Return *text* wrapped in *colour*, or unchanged if not *enabled*."""
    if not enabled or not colour or not text:
        return text
    return f"{colour}{text}{RESET}"


def visible_length(text: str) -> int:
    """Return the number of columns *text* takes, ignoring colour codes."""
    return len(ANSI_PATTERN.sub("", text))
