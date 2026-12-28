"""The GM's Danger rules: classes, difficulties, loadouts, a scene's threshold and activation."""

from enum import StrEnum
from random import Random
from typing import Annotated, Self

from pydantic import Field, model_validator

from wid.profiles import PROFILES, Feature, Genre, Recovers, WiDProfile
from wid.rolls import Count, Die, FrozenModel, Standing, Word, roll_d6


class Ability(Word):
    HARASS = "harass"
    SCARE = "scare"
    KILL = "kill"
    # One per genre kit, in the order the kits are listed in profiles.py.
    DOMINATE = "dominate"
    EXTERMINATE = "exterminate"
    BLIGHT = "blight"
    MANIPULATE = "manipulate"
    SIEGE = "siege"


class DangerClass(Word):
    BRUTE = "brute"
    SWARM = "swarm"
    NIGHTMARE = "nightmare"
    DISASTER = "disaster"
    TITAN = "titan"
    OVERLORD = "overlord"
    DEFILER = "defiler"
    SCHEMER = "schemer"
    DEMOLISHER = "demolisher"

    @property
    def abilities(self) -> tuple[Ability, Ability]:
        return CLASS_ABILITIES[self]


# The two abilities a class fills dice 4 and 5 with.
CLASS_ABILITIES = {
    DangerClass.BRUTE: (Ability.KILL, Ability.KILL),
    DangerClass.SWARM: (Ability.HARASS, Ability.SCARE),
    DangerClass.NIGHTMARE: (Ability.SCARE, Ability.SCARE),
    DangerClass.DISASTER: (Ability.KILL, Ability.HARASS),
    DangerClass.TITAN: (Ability.DOMINATE, Ability.DOMINATE),
    DangerClass.OVERLORD: (Ability.EXTERMINATE, Ability.EXTERMINATE),
    DangerClass.DEFILER: (Ability.BLIGHT, Ability.BLIGHT),
    DangerClass.SCHEMER: (Ability.MANIPULATE, Ability.MANIPULATE),
    DangerClass.DEMOLISHER: (Ability.SIEGE, Ability.SIEGE),
}

BASE_CLASSES = (DangerClass.BRUTE, DangerClass.SWARM, DangerClass.NIGHTMARE, DangerClass.DISASTER)
KIT_CLASSES = {
    Genre.HECKBOY: DangerClass.TITAN,
    Genre.SECOND_CONTACT: DangerClass.OVERLORD,
    Genre.OLDHEART: DangerClass.DEFILER,
    Genre.BALL_SEASON: DangerClass.SCHEMER,
    Genre.THIS_ISNT_HAPPENING: DangerClass.DEMOLISHER,
}


def classes_for(genre: Genre) -> tuple[DangerClass, ...]:
    """The four base classes and, in a kit, the class it adds."""
    kit_class = KIT_CLASSES.get(genre)
    return BASE_CLASSES if kit_class is None else BASE_CLASSES + (kit_class,)


class DifficultyRule(FrozenModel):
    """What a difficulty gives a Danger.

    That is the ability on die 6, the hits a PC needs to pass a test, and the threshold as a
    multiple of the PC count plus an addend.
    """

    ability: Ability
    hits_to_pass: int
    multiplier: int
    addend: int = 0

    def threshold(self, pc_count: int) -> int:
        return pc_count * self.multiplier + self.addend


class Difficulty(Word):
    PETTY = "petty"
    HEAVY = "heavy"
    BOSS = "boss"
    MEGA = "mega"

    @property
    def rule(self) -> DifficultyRule:
        return DIFFICULTY_RULES[self]

    @property
    def rank(self) -> int:
        """Position from petty to mega, to find the strongest Danger in a scene."""
        return list(Difficulty).index(self)


def current_name(difficulty: str) -> str:
    """What a difficulty is called now: the game's creator renamed competent to heavy."""
    return Difficulty.HEAVY.value if difficulty == "competent" else difficulty


DIFFICULTY_RULES = {
    Difficulty.PETTY: DifficultyRule(ability=Ability.HARASS, hits_to_pass=1, multiplier=1, addend=1),
    Difficulty.HEAVY: DifficultyRule(ability=Ability.HARASS, hits_to_pass=1, multiplier=2),
    Difficulty.BOSS: DifficultyRule(ability=Ability.SCARE, hits_to_pass=2, multiplier=3),
    Difficulty.MEGA: DifficultyRule(ability=Ability.KILL, hits_to_pass=2, multiplier=4),
}


class Complexity(Word):
    """A task's complexity, which sets the strain the PCs share: the PC count times this."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

    @property
    def multiplier(self) -> int:
        return list(Complexity).index(self) + 1

    def strain_total(self, pc_count: int) -> int:
        return pc_count * self.multiplier

    @property
    def revelation_advance(self) -> int:
        """How far a task done advances Oldheart's revelations track: 2, 3 or 4."""
        return self.multiplier + 1


# What recovery after a Danger gives back, by difficulty: Heckboy's strain and This Isn't
# Happening's Resources. The base game's amount is not in the texts wid has.
RECOVERY: dict[Recovers, dict[Difficulty, int]] = {
    Recovers.STRAIN: {
        Difficulty.PETTY: 2,
        Difficulty.HEAVY: 2,
        Difficulty.BOSS: 3,
        Difficulty.MEGA: 3,
    },
    Recovers.RESOURCES: {
        Difficulty.PETTY: 0,
        Difficulty.HEAVY: 1,
        Difficulty.BOSS: 2,
        Difficulty.MEGA: 3,
    },
}


def recovery_amount(profile: WiDProfile, difficulty: Difficulty) -> int:
    if profile.recovers is None:
        raise ValueError(f"{profile.name} does not say how much a recovery gives back.")
    return RECOVERY[profile.recovers][difficulty]


# Dice 1 to 3 of every loadout.
DEFAULT_ABILITIES = (Ability.HARASS, Ability.SCARE, Ability.KILL)
type DangerId = Count


class Danger(FrozenModel):
    # Set by the scene it joins, so Undo can tell Dangers apart after one is removed.
    id: DangerId = 0
    name: str = ""
    danger_class: DangerClass
    difficulty: Difficulty
    # Ball Season only.
    standing: Standing | None = None

    def label(self, index: int) -> str:
        """The name, or "Danger 1" for the first unnamed Danger."""
        return self.name.strip() or f"Danger {index + 1}"

    @property
    def loadout(self) -> tuple[Ability, ...]:
        """The ability each die picks, from 1 to 6."""
        return DEFAULT_ABILITIES + self.danger_class.abilities + (self.difficulty.rule.ability,)

    @property
    def hits_to_pass(self) -> int:
        return self.difficulty.rule.hits_to_pass

    def threshold(self, pc_count: int) -> int:
        return self.difficulty.rule.threshold(pc_count)


def require_fits(danger: Danger, genre: Genre) -> None:
    """Refuse a Danger whose class or standing ``genre`` lacks."""
    if danger.danger_class not in classes_for(genre):
        raise ValueError(f"{PROFILES[genre].name} has no {danger.danger_class.label}s.")
    if danger.standing is not None:
        PROFILES[genre].require(Feature.STANDING)


def require_own_ids(dangers: tuple[Danger, ...], next_id: int) -> None:
    ids = [danger.id for danger in dangers]
    if len(set(ids)) != len(ids) or any(number >= next_id for number in ids):
        raise ValueError("Each Danger needs its own id, below the next id.")


def danger_at[D: Danger](dangers: tuple[D, ...], index: int) -> D:
    if not 0 <= index < len(dangers):
        raise ValueError("No such Danger.")
    return dangers[index]


def dangers_in_kit[D: Danger](dangers: tuple[D, ...], genre: Genre) -> tuple[tuple[D, ...], list[str]]:
    """The Dangers ``genre`` has a class for, and the labels of the ones dropped.

    A kit without standings takes the standing off the Dangers it keeps.
    """
    allowed = classes_for(genre)
    has_standing = PROFILES[genre].has_standing
    kept = tuple(
        danger if has_standing else danger.replace(standing=None)
        for danger in dangers
        if danger.danger_class in allowed
    )
    dropped = [
        danger.label(index) for index, danger in enumerate(dangers) if danger.danger_class not in allowed
    ]
    return kept, dropped


PC_MIN = 1
PC_MAX = 8
PC_START = 4
DANGERS_MAX = 4
BARRICADE_MAX = 6
# The hits the GM commits to the threshold, or raises it by, at once.
THRESHOLD_AMOUNTS = range(1, 7)
# Oldheart: a revelation every 4 spots advanced, 3 revelations unless the GM sets otherwise.
REVELATION_STEP = 4
REVELATIONS_DEFAULT = 3
REVELATIONS_MAX = 6


class SceneEnd(StrEnum):
    ENDED = "ended"
    LOST = "lost"


class Scene(FrozenModel):
    """A confrontation: the PCs against every Danger in it, sharing one threshold."""

    pc_count: Annotated[int, Field(strict=True, ge=PC_MIN, le=PC_MAX)] = PC_START
    dangers: tuple[Danger, ...] = Field(default=(), max_length=DANGERS_MAX)
    # Never reused, even after the Danger that had it is removed.
    next_id: DangerId = 0
    # The id of the Danger whose loadout the scene rolls on; None for the strongest.
    acting: DangerId | None = None
    progress: Count = 0
    # Added to the Dangers' thresholds, as Ball Season's manipulate does.
    raised: Count = 0
    hostile: bool = False
    # This Isn't Happening: the PCs' barricade, 0 when there is none.
    barricade: Annotated[int, Field(strict=True, ge=0, le=BARRICADE_MAX)] = 0
    # Oldheart: the spots advanced towards revelations, and how many there are to find.
    revelation_progress: Count = 0
    revelations: Annotated[int, Field(strict=True, ge=1, le=REVELATIONS_MAX)] = REVELATIONS_DEFAULT
    notes: str = ""
    # The scenario Danger the scene was started from; once it ends, the one the last scene was.
    scenario_danger_id: DangerId | None = None

    @model_validator(mode="after")
    def _within_bounds(self) -> Self:
        if self.progress > self.threshold:
            raise ValueError("Progress cannot exceed the threshold.")
        if self.revelation_progress > self.revelation_total:
            raise ValueError("The revelations track cannot go past its last revelation.")
        require_own_ids(self.dangers, self.next_id)
        if self.acting is not None and self.acting not in {danger.id for danger in self.dangers}:
            raise ValueError("The acting Danger is not in the scene.")
        return self

    @property
    def revelation_total(self) -> int:
        return self.revelations * REVELATION_STEP

    @property
    def revealed(self) -> int:
        """How many revelations the PCs have reached."""
        return self.revelation_progress // REVELATION_STEP

    @property
    def threshold(self) -> int:
        return sum(danger.threshold(self.pc_count) for danger in self.dangers) + self.raised

    @property
    def strongest(self) -> Danger | None:
        """The Danger with the highest difficulty; the first of equals."""
        if not self.dangers:
            return None
        return max(self.dangers, key=lambda danger: danger.difficulty.rank)

    @property
    def acting_index(self) -> int | None:
        """The index of the Danger whose loadout the scene rolls on.

        That is the chosen one, or else the strongest.
        """
        if not self.dangers:
            return None
        if self.acting is None:
            return self.dangers.index(self.strongest)
        return next(index for index, danger in enumerate(self.dangers) if danger.id == self.acting)

    @property
    def loadout(self) -> tuple[Ability, ...]:
        index = self.acting_index
        return () if index is None else self.dangers[index].loadout

    @property
    def hits_to_pass(self) -> int:
        return self.strongest.hits_to_pass if self.strongest else 0

    @property
    def overcome(self) -> bool:
        return bool(self.dangers) and self.progress >= self.threshold

    def commit(self, hits: int) -> Self:
        """Progress the threshold by ``hits``, never beyond it."""
        return self.replace(progress=min(self.threshold, self.progress + hits))

    def raise_threshold(self, amount: int) -> Self:
        return self.replace(raised=self.raised + amount)

    def with_pc_count(self, pc_count: int) -> Self:
        """The scene for ``pc_count`` PCs, the progress kept within the lower threshold."""
        return self._kept_within(pc_count=pc_count)

    def with_danger(self, danger: Danger, genre: Genre) -> Self:
        """The scene with ``danger`` added under the next id.

        Refused when ``genre`` lacks its class or standing.
        """
        require_fits(danger, genre)
        if len(self.dangers) >= DANGERS_MAX:
            raise ValueError(f"A scene holds up to {DANGERS_MAX} Dangers.")
        added = danger.replace(id=self.next_id)
        # A Danger added to an empty scene starts a scene of the GM's own, not the scenario's.
        started_from = self.scenario_danger_id if self.dangers else None
        return self.replace(
            dangers=(*self.dangers, added),
            next_id=self.next_id + 1,
            scenario_danger_id=started_from,
        )

    def cleared(self) -> Self:
        """An empty scene that keeps the PC count and the revelations to find.

        The id counter stays, so Undo never takes a new Danger for an old one. The scenario Danger
        the scene was started from stays too, so the next scene can start from the one after.
        """
        return type(self)(
            pc_count=self.pc_count,
            revelations=self.revelations,
            next_id=self.next_id,
            scenario_danger_id=self.scenario_danger_id,
        )

    def starting(self, danger: Danger, genre: Genre, scenario_danger_id: int) -> Self:
        """A fresh scene with ``danger`` alone, started from the scenario Danger of that id."""
        scene = self.cleared().with_danger(danger, genre)
        return scene.replace(scenario_danger_id=scenario_danger_id)

    def move_barricade(self, step: int, genre: Genre) -> Self:
        PROFILES[genre].require(Feature.BARRICADE)
        if self.barricade + step < 0:
            raise ValueError("There is no barricade.")
        if self.barricade + step > BARRICADE_MAX:
            raise ValueError(f"A barricade has at most strength {BARRICADE_MAX}.")
        return self.replace(barricade=self.barricade + step)

    def advance_revelations(self, amount: int, genre: Genre) -> Self:
        """Advance the revelations track by ``amount``, never past the last revelation."""
        PROFILES[genre].require(Feature.REVELATIONS)
        progress = min(self.revelation_total, self.revelation_progress + amount)
        return self.replace(revelation_progress=progress)

    def with_revelations(self, count: int, genre: Genre) -> Self:
        """The scene with ``count`` revelations to find, the progress kept within them."""
        PROFILES[genre].require(Feature.REVELATIONS)
        return self._kept_within(revelations=count)

    def rename(self, index: int, name: str) -> Self:
        danger = danger_at(self.dangers, index)
        dangers = (*self.dangers[:index], danger.replace(name=name), *self.dangers[index + 1 :])
        return self.replace(dangers=dangers)

    def with_acting(self, index: int | None) -> Self:
        """The scene rolling on the Danger at ``index``, or on the strongest for None."""
        if index is None:
            return self.replace(acting=None)
        return self.replace(acting=danger_at(self.dangers, index).id)

    def without(self, index: int) -> Self:
        """The scene without the Danger at ``index``, the progress kept within the threshold."""
        danger_at(self.dangers, index)
        return self._with_dangers(self.dangers[:index] + self.dangers[index + 1 :])

    def in_kit(self, genre: Genre) -> tuple[Self, list[str]]:
        """The scene as ``genre`` can hold it, and the labels of the Dangers dropped.

        It keeps only the Dangers the kit has a class for, and only the trackers the kit has.
        """
        profile = PROFILES[genre]
        kept, dropped = dangers_in_kit(self.dangers, genre)
        scene = self._with_dangers(kept)
        if not profile.has_barricade:
            scene = scene.replace(barricade=0)
        if not profile.has_revelations:
            scene = scene.replace(revelation_progress=0, revelations=REVELATIONS_DEFAULT)
        return scene, dropped

    def fits(self, genre: Genre) -> bool:
        """Whether ``genre`` could hold this scene as it is: nothing of another kit in it."""
        return self.in_kit(genre) == (self, [])

    def _with_dangers(self, dangers: tuple[Danger, ...]) -> Self:
        # Once the acting Danger is gone, the scene rolls on the strongest again.
        acting = self.acting if any(danger.id == self.acting for danger in dangers) else None
        return self._kept_within(dangers=dangers, acting=acting)

    def _kept_within(self, **changes: object) -> Self:
        """The scene with ``changes``, its progress cut to fit the new threshold and track."""
        # Built at 0 first: the validator refuses progress past the new limits.
        scene = self.replace(**changes, progress=0, revelation_progress=0)
        return scene.replace(
            progress=min(self.progress, scene.threshold),
            revelation_progress=min(self.revelation_progress, scene.revelation_total),
        )


# The activation table's Target column, by die. It is the base game's in every kit.
TARGETS = (
    "PC who acted most recently",
    "PC who acted most recently",
    "PC who acted most recently",
    "PC(s) with highest scared",
    "PC(s) with most strain",
    "PC(s) with most wounds",
)


def defending_attribute(genre: Genre, die: int) -> str:
    """The kit's attribute the Attribute column names for ``die``: two dice per attribute."""
    return PROFILES[genre].attributes[(die - 1) // 2]


class Activation(FrozenModel):
    """One roll of 3d6 on a Danger's loadout.

    It holds the ability, the target and the defending attribute each die picked, and the Danger
    as it was, with its index in the scene.
    """

    dice: tuple[Die, Die, Die]
    ability: Ability
    target: str
    attribute: str
    danger: Danger
    index: Count


def activate(scene: Scene, genre: Genre, rng: Random) -> Activation:
    """Roll the ability die, then the target die, then the attribute die."""
    index = scene.acting_index
    if index is None:
        raise ValueError("Add a Danger before activating.")
    dice = (roll_d6(rng), roll_d6(rng), roll_d6(rng))
    return Activation(
        dice=dice,
        ability=scene.loadout[dice[0] - 1],
        target=TARGETS[dice[1] - 1],
        attribute=defending_attribute(genre, dice[2]),
        danger=scene.dangers[index],
        index=index,
    )
