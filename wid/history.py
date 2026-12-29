"""Structured action history; text is produced only when an entry is rendered."""

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Self

from pydantic import model_validator

from wid.formatting import (
    check_summary,
    costs_line,
    counted,
    describe_dice,
    roll_line,
    summarize,
)
from wid.rolls import Count, FrozenModel, RollResult, TechPiece

# The action of an entry for a new test, as opposed to a reroll, bonus or undo that changes one.
ROLL_ACTION = "Roll"


@dataclass(frozen=True)
class Statistics:
    """The dice of every new test, counted as first rolled.

    Hits are the dice that hit, without the hit an Expertise adds. Pools map a pool's size to
    how many tests rolled it. The text is empty with no tests yet.
    """

    tests: int
    dice: int
    hits: int
    misses: int
    fumbles: int
    pools: Mapping[int, int]

    def __str__(self) -> str:
        if not self.tests:
            return ""
        sizes = ", ".join(f"{size}d6 ×{count}" for size, count in sorted(self.pools.items()))
        outcomes = ", ".join(
            (
                counted(self.hits, "hit", "hits"),
                counted(self.misses, "miss", "misses"),
                counted(self.fumbles, "fumble", "fumbles"),
            )
        )
        tests = counted(self.tests, "test", "tests")
        return f"{tests}, {counted(self.dice, 'die', 'dice')} as first rolled: {outcomes}. Pools: {sizes}."


class HistoryEntry(FrozenModel):
    """Either a plain notice or an action with the test it produced.

    Session totals are snapshots taken when the action happened.
    """

    notice: str = ""
    action: str = ""
    result: RollResult | None = None
    # False when a bonus, Tech or an undo changes a roll that was already paid for.
    charged: bool = True
    total_strain: Count = 0
    total_corruption: Count = 0
    tech_pieces: tuple[TechPiece, ...] | None = None
    expertise_name: str = ""

    @model_validator(mode="after")
    def validate_kind(self) -> Self:
        if bool(self.notice) == (self.result is not None):
            raise ValueError("History entry needs either a notice or a result.")
        if self.result is None:
            self.reject_action_fields()
        elif not self.action:
            raise ValueError("History entry for a result needs an action.")
        return self

    def reject_action_fields(self) -> None:
        for name, field in type(self).model_fields.items():
            if name != "notice" and getattr(self, name) != field.default:
                raise ValueError(f"A notice cannot set {name}.")

    def __str__(self) -> str:
        result = self.result
        if result is None:
            return self.notice
        request = result.request
        named = request.expertise and self.expertise_name.strip()
        # Bonuses copy the result they change, check included, but only the reroll made it.
        check = result.manifestation_check if self.charged else None
        lines = (
            f"{self.action}: {roll_line(result)}",
            f"Expertise name: {self.expertise_name}" if named else "",
            "Resources die: +1d6" if request.resource_die else "",
            f"Manifestations: {request.manifestation_dice:+d}d6" if request.manifestation_dice else "",
            describe_dice(result),
            summarize(result),
            costs_line(
                result,
                total_strain=self.total_strain,
                total_corruption=self.total_corruption,
                tech_pieces=self.tech_pieces,
                charged=self.charged,
            ),
            check_summary(check) if check is not None else "",
        )
        return "\n".join(line for line in lines if line)


def count_statistics(entries: Sequence[HistoryEntry]) -> Statistics:
    """How the dice have fallen: each test's dice as first rolled, and how big the pools were.

    Only new tests count, and an undone test still counts as first rolled. A reroll's entry
    repeats the dice it kept, and bonuses and undos repeat a whole result, so counting those would
    count the same dice twice.
    """
    rolls = [entry.result for entry in entries if entry.action == ROLL_ACTION and entry.result]
    totals = [result.totals for result in rolls]
    dice = sum(len(result.dice) for result in rolls)
    hits = sum(total.dice_hits for total in totals)
    misses = sum(total.misses for total in totals)
    fumbles = sum(total.fumbles for total in totals)
    pools = Counter(len(result.dice) for result in rolls)
    return Statistics(tests=len(rolls), dice=dice, hits=hits, misses=misses, fumbles=fumbles, pools=pools)


def history_statistics(entries: Sequence[HistoryEntry]) -> str:
    """The statistics as the one sentence the screens and the export show, or "" with no tests."""
    return str(count_statistics(entries))
