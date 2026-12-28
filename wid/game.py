"""The player's game: the character sheet and its actions, on top of ``BaseGame``."""

from collections.abc import Callable, Iterable
from pathlib import Path
from random import Random
from typing import Any, Literal, Self

from wid.base_game import BaseGame
from wid.dangers import Difficulty, recovery_amount
from wid.formatting import (
    BONUS_LABELS,
    CORRUPTION_AMOUNTS,
    check_summary,
    counted,
    recovery_notice,
    resources_gained,
    resources_notice,
    sheet_lines,
    spend_summary,
    standing_notice,
    strain_notice,
)
from wid.history import ROLL_ACTION, HistoryEntry
from wid.profiles import PROFILES, Genre, Recovers, WiDProfile
from wid.rolls import (
    SACRIFICE_RESOURCES,
    SCARED_MAX,
    BonusKind,
    FrozenModel,
    PowerMode,
    ResourceEffect,
    RollRequest,
    RollResult,
    RollSession,
    Standing,
    StrainTracker,
)
from wid.sessions import CharacterDetails, Role, SavedSession, parse_save

type NameField = Literal["bonus", "power", "manifestation", "tech", "strain"]

# The session setter for each name the player types; the slot is the bonus kind for bonuses
# and the row or index for the others.
RENAMERS: dict[NameField, Callable[[RollSession, Any, str], object]] = {
    "bonus": RollSession.set_bonus_name,
    "power": RollSession.set_power_name,
    "manifestation": RollSession.set_manifestation_name,
    "tech": RollSession.set_tech_name,
    "strain": RollSession.set_strain_name,
}

type NameSlot = tuple[NameField, int | BonusKind]


class NextTest(FrozenModel):
    """The options for the next test, and the dice picked from the current result."""

    tested_attribute: str
    fear_level: int = 0
    assisted: bool = False
    expertise: bool = False
    power: PowerMode = PowerMode.NONE
    target_standing: Standing | None = None
    reroll_selection: tuple[int, ...] = ()
    item_target: int | None = None

    def after_roll(self) -> Self:
        """Clear the options that last one test; Scared and the attribute stay."""
        return self.replace(assisted=False, expertise=False, power=PowerMode.NONE, target_standing=None)


class Game(BaseGame[RollSession, SavedSession]):
    """The player's game: the character sheet, the options for the next test and its actions."""

    save_model = SavedSession

    def __init__(self, *, rng: Random | None = None, recovery_path: Path | None = None):
        super().__init__(rng=rng, recovery_path=recovery_path)
        self.reset_sheet(Genre.CORE)

    def reset_sheet(self, genre: Genre) -> None:
        """A fresh character of ``genre``: session, details and the options for the next test."""
        self.session = RollSession(profile_id=genre)
        self.character = CharacterDetails()
        self.next_test = NextTest(tested_attribute=PROFILES[genre].attributes[0])
        # A new sheet has nothing to take back.
        self.undo_stack = []

    @property
    def state(self) -> RollSession:
        return self.session

    @property
    def in_play(self) -> bool:
        return self.session.in_play

    @property
    def savable(self) -> bool:
        return self.session.attributes is not None

    @property
    def profile(self) -> WiDProfile:
        return PROFILES[self.session.profile_id]

    @property
    def role(self) -> Role:
        return Role.PLAYER

    def log_result(self, result: RollResult, action: str, *, charged: bool = True) -> None:
        session = self.session
        self.record(
            HistoryEntry(
                action=action,
                result=result,
                charged=charged,
                total_strain=session.total_strain,
                total_corruption=session.total_corruption,
                tech_pieces=session.tech.pieces if session.tech else None,
                expertise_name=session.bonuses.expertise,
            )
        )
        # A new roll can have fewer dice than the one the item was aimed at.
        target = self.next_test.item_target
        if target is not None and target >= self.dice_count:
            target = None
        self.next_test = self.next_test.replace(reroll_selection=(), item_target=target)

    @property
    def dice_count(self) -> int:
        result = self.session.current_result
        return len(result.dice) if result is not None else 0

    def set_test_options(
        self,
        *,
        fear_level: int,
        assisted: bool,
        expertise: bool,
        power: PowerMode,
        reroll: Iterable[int],
        item_target: int | None,
        target_standing: Standing | None = None,
    ) -> None:
        """Take the options for the next test and the dice picked from the current result.

        Scared off its track is refused. A die the current result does not have is dropped, since
        a front end may still show the dice of an earlier roll, and so are rerolls in a kit
        without them.
        """
        if not 0 <= fear_level <= SCARED_MAX:
            raise ValueError(f"Scared runs from 0 to {SCARED_MAX}.")
        count = self.dice_count
        picked = {index for index in reroll if 0 <= index < count}
        on_a_die = item_target is not None and 0 <= item_target < count
        self.next_test = self.next_test.replace(
            fear_level=fear_level,
            assisted=assisted,
            expertise=expertise,
            power=power,
            target_standing=target_standing if self.profile.has_standing else None,
            reroll_selection=tuple(sorted(picked)) if self.profile.has_corruption else (),
            item_target=item_target if on_a_die else None,
        )

    def rename(self, field: NameField, slot: int | BonusKind, name: str) -> None:
        """Name a bonus, power, manifestation, Tech piece or strain row; nothing is logged."""
        RENAMERS[field](self.session, slot, name)

    def typed_names(self, state: RollSession) -> dict[NameSlot, str]:
        """Every name the player types into ``state``, by the field and slot ``RENAMERS`` take."""
        pieces = state.tech.pieces if state.tech else ()
        return {
            **{("bonus", kind): state.bonuses.name(kind) for kind in BonusKind},
            **{("power", index): name for index, name in enumerate(state.power_names)},
            **{("manifestation", index): name for index, name in enumerate(state.manifestations)},
            **{("tech", index): piece.name for index, piece in enumerate(pieces)},
            **{("strain", row): name for row, name in enumerate(state.strain.names)},
        }

    def draft_request(self, *, preview: bool = False) -> RollRequest:
        """The next test as the options stand; ``preview`` skips the rank, which needs setup."""
        session, options = self.session, self.next_test
        return RollRequest(
            profile_id=session.profile_id,
            attribute=options.tested_attribute,
            attribute_rank=1 if preview else session.attribute_rank(options.tested_attribute),
            assisted=options.assisted,
            fear_level=options.fear_level,
            expertise=options.expertise,
            power=options.power if self.profile.has_powers else PowerMode.NONE,
            resource_die=session.resource_die,
            manifestations=len(session.manifestations),
            standing=session.standing,
            target_standing=options.target_standing,
        )

    def start_game(self, ranks: tuple[int, ...]) -> str:
        self.session.configure_attributes(ranks)
        return "Attributes set for this game; press Roll beside an attribute."

    def roll(self, attribute: str | None = None) -> str:
        """Test ``attribute``, or the last tested one again; one-test options are then cleared."""
        with self.undoable("roll", options=True):
            if attribute is not None:
                self.session.attribute_rank(attribute)
                self.next_test = self.next_test.replace(tested_attribute=attribute)
            marked = sum(self.session.strain.boxes)
            result = self.session.roll(self.draft_request(), rng=self.rng)
            self.log_result(result, ROLL_ACTION)
            self.next_test = self.next_test.after_roll()
        unfit = result.strain_delta - (sum(self.session.strain.boxes) - marked)
        if unfit:
            return self.notice(f"{unfit} strain from the power did not fit: Defeat is marked.")
        return ""

    def reroll(self, indices: set[int]) -> str:
        with self.undoable("reroll"):
            result = self.session.reroll(indices, rng=self.rng)
            self.log_result(result, f"Reroll dice {', '.join(str(i + 1) for i in sorted(indices))}")
        check = result.manifestation_check
        return "" if check is None else check_summary(check)

    def apply_bonus(self, kind: BonusKind, die: int) -> str:
        """Expertise adds a hit; an item adds 1 to ``die``."""
        name = self.session.bonuses.name(kind)
        with self.undoable("bonus"):
            if kind == BonusKind.EXPERTISE:
                result = self.session.apply_expertise()
                action = f"Expertise {name}: +1 hit"
            else:
                result = self.session.apply_item(kind, die)
                action = f"{BONUS_LABELS[kind]} {name}: +1 to die {die + 1}"
            self.log_result(result, action, charged=False)
        return ""

    def bonus_available(self, kind: BonusKind) -> bool:
        """Whether the bonus is named and still unused on the current test."""
        session = self.session
        result = session.current_result
        if result is None or not session.bonuses.name(kind).strip():
            return False
        if kind == BonusKind.EXPERTISE:
            return not result.request.expertise
        if kind == BonusKind.CRAFTED_ITEM and not session.item_crafted:
            return False
        return kind not in result.applied_items

    def apply_tech(self, index: int, die: int) -> str:
        with self.undoable("Tech use"):
            result = self.session.apply_tech(index, die)
            piece = self.session.require_tech().pieces[index]
            # Using a piece weakens it by 1, so the bonus it gave was one more than it has left.
            action = f"Tech {piece.label(index)}: +{piece.strength + 1} to die {die + 1}"
            self.log_result(result, action, charged=False)
        return ""

    def tech_usable(self, index: int) -> bool:
        """Whether Tech slot ``index`` holds a named, working piece unused on the current test."""
        result = self.session.current_result
        return (
            self.session.require_tech().pieces[index].working
            and result is not None
            and index not in result.applied_tech
        )

    def change_strain(self, wording: str, update: Callable[[StrainTracker], StrainTracker]) -> str:
        with self.undoable("strain change"):
            self.session.strain = update(self.session.strain)
        return self.notice(strain_notice(wording, self.session.strain))

    def set_strain_box(self, index: int, marked: bool) -> str:
        change = "Marked" if marked else "Cleared"
        return self.change_strain(
            f"{change} strain box {index + 1}", lambda strain: strain.set_box(index, marked)
        )

    def take_strain(self) -> str:
        return self.change_strain("Took 1 strain", StrainTracker.take_by_hand)

    def take_wound(self) -> str:
        return self.change_strain("Took a wound", StrainTracker.take_wound)

    def second_wind(self) -> str:
        with self.undoable("Second Wind"):
            cleared = self.session.second_wind()
        return self.notice(strain_notice(f"Second Wind: cleared {cleared} strain", self.session.strain))

    def start_scenario(self) -> str:
        with self.undoable("new scenario"):
            tech = self.session.start_scenario()
        slots = counted(len(tech.pieces), "empty Tech slot", "empty Tech slots")
        return self.notice(f"New scenario: {slots}.")

    def sacrifice_tech(self, index: int) -> str:
        with self.undoable("sacrifice"):
            piece = self.session.sacrifice_tech(index)
        return self.notice(f"Sacrificed {piece.label(index)}: strength {piece.strength} → 0.")

    def adjust_resources(self, amount: int) -> str:
        with self.undoable("Resources change"):
            pool = self.session.adjust_resources(amount)
        return self.notice(resources_notice(amount, pool))

    def spend_resources(self, effect: ResourceEffect) -> str:
        with self.undoable("Resources spend"):
            spend = self.session.spend_resources(effect, rng=self.rng)
        return self.notice(spend_summary(spend, self.session.require_pool()))

    def recover_after(self, difficulty: Difficulty) -> str:
        """Recovery after a Danger is overcome, as the kit states it: strain or Resources."""
        amount = recovery_amount(self.profile, difficulty)
        with self.undoable("recovery"):
            if self.profile.recovers == Recovers.RESOURCES:
                gained = self.session.gain_resources(amount)
                change = resources_gained(gained, amount, self.session.require_pool())
            else:
                cleared = self.session.recover_strain(amount)
                change = strain_notice(f"cleared {cleared} strain", self.session.strain)
        return self.notice(recovery_notice(difficulty, change))

    def spend_on_barricade(self, spent: int, *, build: bool) -> str:
        """Build a barricade, or strengthen the one there."""
        with self.undoable("barricade"):
            strength = self.session.spend_on_barricade(spent, build=build)
        change = (
            f"Built a barricade of strength {strength}"
            if build
            else f"Strengthened the barricade by {strength}"
        )
        return self.notice(f"{change} for {spent} Resources: {self.session.resources} in the pool.")

    def sacrifice_item(self, kind: BonusKind) -> str:
        name = self.session.bonuses.name(kind).strip()
        with self.undoable("sacrifice"):
            gained = self.session.sacrifice_item(kind)
        change = resources_gained(gained, SACRIFICE_RESOURCES, self.session.require_pool())
        return self.notice(f"Sacrificed {BONUS_LABELS[kind]} {name}: {change}")

    def lose_crafted_item(self) -> str:
        with self.undoable("lost crafted item"):
            self.session.lose_crafted_item()
        return self.notice("Lost the crafted item; its slot is free again.")

    def gain_corruption(self, amount: int) -> str:
        return self.take_corruption(amount, f"Gained {amount} Corruption.")

    def avoid_strain(self, amount: int) -> str:
        """Strain avoided on a task costs as much Corruption, as Oldheart has it."""
        change = f"Avoided {amount} strain on a task: gained {amount} Corruption."
        return self.take_corruption(amount, change)

    def take_corruption(self, amount: int, change: str) -> str:
        if amount not in CORRUPTION_AMOUNTS:
            low, high = CORRUPTION_AMOUNTS[0], CORRUPTION_AMOUNTS[-1]
            raise ValueError(f"Gain {low} to {high} Corruption at once.")
        with self.undoable("Corruption gain"):
            check = self.session.add_corruption(amount, rng=self.rng)
        return self.notice(f"{change} {check_summary(check)}")

    def change_manifestations(self, *, add: bool) -> str:
        """Add a manifestation by hand, or remove the newest."""
        with self.undoable("manifestation change"):
            if add:
                self.session.add_manifestation()
            else:
                self.session.remove_manifestation()
        return self.notice(f"Manifestation {'added' if add else 'removed'} by hand.")

    def recover_wound(self) -> str:
        with self.undoable("wound recovery"):
            self.session.recover_wound()
        return self.notice(strain_notice("Recovered a wound", self.session.strain))

    def set_wound_recovered(self, recovered: bool) -> str:
        with self.undoable("wound recovery"):
            self.session.set_wound_recovered(recovered)
        if recovered:
            return self.notice("Ticked Wound recovered.")
        return self.notice("Unticked Wound recovered, for a new scenario.")

    def set_standing(self, standing: int) -> str:
        # Clicking the dot already chosen moves nothing, so there is nothing to log or undo.
        if standing == self.session.standing:
            return ""
        with self.undoable("Standing change"):
            standing = self.session.set_standing(standing)
        return self.notice(standing_notice(standing))

    def new_character(self) -> str:
        """Start the sheet over in the same kit; history, notes and the file stay."""
        self.reset_sheet(self.session.profile_id)
        return self.notice("New character started.")

    def change_kit(self, genre: Genre) -> str:
        """A genre kit lasts a whole game, so changing it starts over: sheet, history and file."""
        self.reset_sheet(genre)
        self.start_over()
        return f"New {PROFILES[genre].name} game started."

    def snapshot(self) -> dict[str, object]:
        """What a save keeps.

        The dice picked for a reroll or an item are left out, as they are not worth a question.
        """
        return {
            **super().snapshot(),
            "session": self.session.model_dump(),
            "character": self.character,
            "draft": self.next_test.model_dump(exclude={"reroll_selection", "item_target"}),
        }

    def wrote_anything(self) -> bool:
        """Whether the player typed anything: the session name, notes, details or names."""
        session = self.session
        written = (
            *self.character.model_dump().values(),
            *session.bonuses.model_dump().values(),
            *session.power_names,
            *session.strain.names,
        )
        return super().wrote_anything() or any(written)

    def saved_session(self, name: str) -> SavedSession:
        return SavedSession(
            name=name,
            session=self.session.model_copy(deep=True),
            draft=self.draft_request(),
            notes=self.notes,
            character=self.character,
            history=tuple(self.history),
            reroll_indices=self.next_test.reroll_selection,
            item_target=self.next_test.item_target,
        )

    def parse_save(self, text: str) -> SavedSession:
        return parse_save(text, Role.PLAYER)

    def take_over(self, saved: SavedSession) -> None:
        """Replace this game with ``saved``: the sheet, history, name, notes and options."""
        super().take_over(saved)
        self.session = saved.session.model_copy(deep=True)
        self.character = saved.character
        draft = saved.draft
        self.next_test = NextTest(
            tested_attribute=draft.attribute,
            fear_level=draft.fear_level,
            assisted=draft.assisted,
            expertise=draft.expertise,
            power=draft.power,
            target_standing=draft.target_standing,
            reroll_selection=saved.reroll_indices,
            item_target=saved.item_target,
        )

    def options(self) -> NextTest:
        return self.next_test

    def restore_options(self, options: NextTest) -> None:
        # A roll leaves Scared as it is, so undoing one keeps the Scared set since.
        self.next_test = options.replace(fear_level=self.next_test.fear_level)

    def restore(self, state: RollSession, names: dict[NameSlot, str], action: str) -> None:
        shown = self.session.current_result
        for slot, name in names.items():
            RENAMERS[slot[0]](state, slot[1], name)
        self.session = state
        result = self.session.current_result
        # When the dice change back, the history shows them as they are again.
        if result is not None and result != shown:
            self.log_result(result, action, charged=False)
        else:
            self.notice(f"{action}.")

    def export_character(self) -> CharacterDetails:
        return self.character

    def sheet_lines(self) -> list[str]:
        return sheet_lines(self.session)
