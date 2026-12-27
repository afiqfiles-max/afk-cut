"""What a look tells about each kind of shot it can draw, so a plan can be checked before."""

from collections.abc import Callable
from typing import NamedTuple

from .huruf import Type


class Kind(NamedTuple):
    draw: Callable
    # Own fields a plan may set, and the ones it has to set
    keys: tuple[str, ...] = ()
    needs: tuple[str, ...] = ()
    # What is seen of the range: "gerak" all of it, "diam" one frame, "kosong" nothing. The
    # listed pictures instead: "isi" side by side, "bergiliran" in turn, "isi diam" as stills
    shows: str = "gerak"
    # Fewest and most pictures in `isi`
    items: tuple[int, int] = (0, 0)
    # Whether another shot may be whipped into or out of this one
    whips: bool = False
    # How the title of the film is set in this shot: one type for all rows, or one for each.
    # `asked` when it only shows if the plan asks for it
    title: tuple[Type, ...] = ()
    # Most rows of the title when one type sets them all
    rows: int = 2
    asked: bool = False
    # Seconds until the title can be read
    after: float = 0.0
    # Where the light turns when the plan does not say, as a share of the shot
    moment: float = 0.0
    # Seconds of footage before and after the range that are on screen as well
    beside: float = 0.0
    # How a text field of the shot, or line "info 1" of the film, is set
    texts: dict[str, Type] = {}
