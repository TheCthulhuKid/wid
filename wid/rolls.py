from collections.abc import Callable
from enum import StrEnum
from random import Random
from typing import Annotated, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    TypeAdapter,
    ValidationError,
    model_validator,
)

from wid.profiles import (
    CHARITY,
    CULTURE,
    DEPRAVITY,
    ENDURANCE,
    HOSPITALITY,
    MUSCLE,
    PROFILES,
    SCIENCE,
    Feature,
    Genre,
)


class PowerMode(StrEnum):
    NONE = "none"
    RELIABLE = "reliable"
    ERRATIC = "erratic"

    @property
    def cost(self) -> int:
        return {PowerMode.NONE: 0, PowerMode.RELIABLE: 1, PowerMode.ERRATIC: 2}[self]


# A Heckboy character's two powers, in the order of ``power_names``.
POWERS = (PowerMode.RELIABLE, PowerMode.ERRATIC)


class Outcome(StrEnum):
    HIT = "hit"
    MISS = "miss"
    FUMBLE = "fumble"


class BonusKind(StrEnum):
    EXPERTISE = "expertise"
    APPROPRIATE_ITEM = "appropriate_item"
    INAPPROPRIATE_ITEM = "inappropriate_item"
    # This Isn't Happening only, once crafted with Resources.
    CRAFTED_ITEM = "crafted_item"


def bonus_words(kind: BonusKind) -> str:
    """The bonus as it reads inside a sentence, such as "appropriate item"."""
    return kind.value.replace("_", " ")


class ResourceEffect(StrEnum):
    """What a full pool of Resources can buy in This Isn't Happening."""

    EXTRA_DIE = "extra_die"
    AUTO_PASS = "auto_pass"
    CRAFT_ITEM = "craft_item"
    RECOVER_STRAIN = "recover_strain"


class FrozenModel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    def replace(self, **changes: object) -> Self:
        """A copy with ``changes``, built anew rather than copied so it is validated."""
        return type(self)(**{**dict(self), **changes})


class NamedBonuses(FrozenModel):
    expertise: str = ""
    appropriate_item: str = ""
    inappropriate_item: str = ""
    crafted_item: str = ""

    def name(self, kind: BonusKind) -> str:
        return getattr(self, kind)


Count = Annotated[int, Field(strict=True, ge=0)]
Index = Count
Die = Annotated[int, Field(strict=True, ge=1, le=6)]
Amount = Annotated[int, Field(strict=True, ge=1)]
INDEX = TypeAdapter(Index)
INDICES = TypeAdapter(set[Index])
AMOUNT = TypeAdapter(Amount)
BONUS_KIND = TypeAdapter(BonusKind)
RESOURCE_EFFECT = TypeAdapter(ResourceEffect)


def checked_index(index: int, size: int, message: str) -> int:
    """``index`` as a whole number from 0, refused with ``message`` when it is ``size`` or more."""
    index = INDEX.validate_python(index)
    if index >= size:
        raise ValueError(message)
    return index


RANK_MAX = 3
Rank = Annotated[int, Field(strict=True, ge=1, le=RANK_MAX)]
RANKS = range(1, RANK_MAX + 1)
SCARED_MAX = 3
RESOURCES_MIN = 1
RESOURCES_MAX = 6
# What This Isn't Happening's barricade can be built or strengthened with: a full pool can't be
# spent, as it never falls below 1.
BARRICADE_SPENDS = range(RESOURCES_MIN, RESOURCES_MAX)
# This Isn't Happening: what a sacrificed item is worth.
SACRIFICE_RESOURCES = 3


def roll_d6(rng: Random) -> int:
    return rng.randint(1, 6)


# Oldheart: corruption gained by hand at once. A reroll gains one per die, so it can gain more.
CORRUPTION_AMOUNTS = range(1, 7)
# Oldheart: the third manifestation means the character succumbs to corruption.
MANIFESTATION_LIMIT = 3
# Dice each manifestation adds to (or takes from) tests of these attributes.
MANIFESTATION_EFFECTS = {DEPRAVITY: 1, HOSPITALITY: -1}
# The largest pool Oldheart can roll, so the terminal has a reroll box for every die: the base 4,
# plus 1 for Assisted, plus a Depravity die per manifestation. Powers and Resources are other kits'.
OLDHEART_MAX_POOL = 4 + 1 + MANIFESTATION_EFFECTS[DEPRAVITY] * MANIFESTATION_LIMIT


class ManifestationCheck(FrozenModel):
    """One d6 per corruption just gained; a total at or under the new score manifests."""

    dice: tuple[Die, ...] = Field(min_length=1)
    score: Annotated[int, Field(strict=True, ge=1)]
    # Made after the character succumbed, so a manifestation adds nothing.
    succumbed: bool = False

    @property
    def total(self) -> int:
        return sum(self.dice)

    @property
    def triggered(self) -> bool:
        return self.total <= self.score


def manifestation_check(
    amount: int, score: int, rng: Random, *, succumbed: bool = False
) -> ManifestationCheck:
    dice = tuple(roll_d6(rng) for _ in range(amount))
    return ManifestationCheck(dice=dice, score=score, succumbed=succumbed)


class Word(StrEnum):
    """An enum whose value, capitalised, is its label on screen."""

    @property
    def label(self) -> str:
        return self.value.capitalize()


class Standing(Word):
    """A tier of Ball Season's standing: a character's, a Danger's or a test's target's."""

    ESTEEMED = "esteemed"
    REPUTABLE = "reputable"
    SCANDALOUS = "scandalous"

    @property
    def rank(self) -> int:
        return list(Standing).index(self)


# Ball Season's Standing track, from left to right; the game starts on the centre dot.
STANDING_TIERS = (
    Standing.ESTEEMED,
    Standing.REPUTABLE,
    Standing.REPUTABLE,
    Standing.REPUTABLE,
    Standing.SCANDALOUS,
)
STANDING_LABELS = tuple(tier.label for tier in STANDING_TIERS)
STANDING_START = 2
StandingDot = Annotated[int, Field(strict=True, ge=0, le=len(STANDING_TIERS) - 1)]
STANDING_DOT = TypeAdapter(StandingDot)


def standing_tier(dot: int) -> Standing:
    return STANDING_TIERS[dot]


def standing_label(dot: int) -> str:
    return standing_tier(dot).label


class RollRequest(FrozenModel):
    profile_id: Genre = Genre.CORE
    assisted: bool = False
    fear_level: Annotated[int, Field(strict=True, ge=0, le=SCARED_MAX)] = 0
    attribute_rank: Rank = 1
    attribute: str = "Athleticism"
    expertise: bool = False
    power: PowerMode = PowerMode.NONE
    # A +1d6 bought with a full pool of Resources (This Isn't Happening).
    resource_die: bool = False
    # Oldheart manifestations the character had when rolling; they change some pools.
    manifestations: Annotated[int, Field(strict=True, ge=0, le=MANIFESTATION_LIMIT)] = 0
    # Ball Season: the character's dot on the Standing track, and the tier of what the test is
    # made against; each tier between them is one more hit to pass.
    standing: StandingDot = STANDING_START
    target_standing: Standing | None = None

    @property
    def extra_hits(self) -> int:
        if self.target_standing is None:
            return 0
        return abs(standing_tier(self.standing).rank - self.target_standing.rank)

    @property
    def manifestation_dice(self) -> int:
        return MANIFESTATION_EFFECTS.get(self.attribute, 0) * self.manifestations

    @property
    def pool_size(self) -> int:
        pool = 4 - self.fear_level + int(self.assisted) + self.power.cost + int(self.resource_die)
        # Whatever takes dice away, a test always rolls at least one.
        return max(1, pool + self.manifestation_dice)

    @property
    def hit_threshold(self) -> int:
        return 4 if self.assisted else 5

    @model_validator(mode="after")
    def validate_options(self) -> Self:
        profile = PROFILES[self.profile_id]
        for feature, used in REQUEST_FEATURES:
            if used(self):
                profile.require(feature)
        return self


# Each kit feature a request can use, and whether it does.
REQUEST_FEATURES: tuple[tuple[Feature, Callable[[RollRequest], object]], ...] = (
    (Feature.POWERS, lambda request: request.power != PowerMode.NONE),
    (Feature.RESOURCES, lambda request: request.resource_die),
    (Feature.CORRUPTION, lambda request: request.manifestations),
    (Feature.STANDING, lambda request: request.target_standing is not None),
)


class DieResult(FrozenModel):
    raw: Die
    bonus: Annotated[int, Field(strict=True, ge=0)] = 0

    @property
    def effective(self) -> int:
        return self.raw + self.bonus

    def classify(self, request: RollRequest) -> Outcome:
        if self.effective >= request.hit_threshold:
            return Outcome.HIT
        if self.effective <= request.attribute_rank:
            return Outcome.FUMBLE
        return Outcome.MISS


class RollTotals(FrozenModel):
    dice_hits: int
    expertise_hits: int
    misses: int
    fumbles: int

    @property
    def hits(self) -> int:
        return self.dice_hits + self.expertise_hits


class RollResult(FrozenModel):
    request: RollRequest
    dice: tuple[DieResult, ...]
    strain_delta: Annotated[int, Field(ge=0)] = 0
    corruption_delta: Annotated[int, Field(ge=0)] = 0
    # Each item adds +1 to one die per test, so an item used here cannot be used again.
    applied_items: frozenset[BonusKind] = frozenset()
    # Slots of the Tech pieces used on this test; each piece alters one die per test.
    applied_tech: frozenset[Index] = frozenset()
    # The check made for the corruption a reroll inflicted.
    manifestation_check: ManifestationCheck | None = None

    @model_validator(mode="after")
    def validate_pool(self) -> Self:
        if len(self.dice) != self.request.pool_size:
            raise ValueError("Result must contain the complete dice pool.")
        return self

    @property
    def totals(self) -> RollTotals:
        outcomes = [die.classify(self.request) for die in self.dice]
        return RollTotals(
            dice_hits=outcomes.count(Outcome.HIT),
            expertise_hits=int(self.request.expertise),
            misses=outcomes.count(Outcome.MISS),
            fumbles=outcomes.count(Outcome.FUMBLE),
        )


class TechPiece(FrozenModel):
    """A Tech slot; it stays empty until the player names it, which defines the piece."""

    name: str = ""
    strength: Annotated[int, Field(strict=True, ge=0)] = 0

    @property
    def defined(self) -> bool:
        return bool(self.name.strip())

    @property
    def working(self) -> bool:
        """Named and not yet depleted, so it can be used or sacrificed."""
        return self.defined and self.strength > 0

    def label(self, index: int) -> str:
        return self.name.strip() or f"Tech {index + 1}"


class TechState(FrozenModel):
    """The character's pieces of Tech: one slot per Muscle rank, each with its own strength."""

    science: Rank
    culture: Rank
    pieces: tuple[TechPiece, ...] = Field(min_length=1, max_length=3)

    @property
    def starting_strength(self) -> int:
        return self.science + self.culture

    @model_validator(mode="after")
    def validate_strengths(self) -> Self:
        if any(piece.strength > self.starting_strength for piece in self.pieces):
            raise ValueError("Tech strength exceeds its starting bonus.")
        return self

    def piece(self, index: int) -> TechPiece:
        index = checked_index(index, len(self.pieces), "No such Tech piece.")
        return self.pieces[index]

    def with_piece(self, index: int, piece: TechPiece) -> Self:
        pieces = list(self.pieces)
        pieces[index] = piece
        return self.replace(pieces=tuple(pieces))


class AttributeSetup(FrozenModel):
    profile_id: Genre
    ranks: tuple[Rank, ...]

    @model_validator(mode="after")
    def validate_ranks(self) -> Self:
        if len(self.ranks) != len(PROFILES[self.profile_id].attributes):
            raise ValueError("Assign a rank to every attribute.")
        if len(set(self.ranks)) != len(self.ranks):
            raise ValueError("Each attribute rank (1–3) can appear only once.")
        return self

    def rank(self, attribute: str) -> int:
        attributes = PROFILES[self.profile_id].attributes
        if attribute not in attributes:
            raise ValueError("Attribute must belong to the current genre kit.")
        return self.ranks[attributes.index(attribute)]


# The last box of each row: two wounds, then Defeat. Each is preceded by three strain boxes.
STRAIN_ENDINGS = (3, 7, 11)
LOCKED_NOTE = "Locked: boxes before a marked wound stay marked until that wound is cleared."
NOT_READY_NOTE = "Mark all the strain before this wound first."
# The strain Heckboy's Second Wind clears; wounds stay marked.
SECOND_WIND_STRAIN = 2


class StrainTracker(FrozenModel):
    boxes: tuple[StrictBool, ...] = Field(default=(False,) * 12, min_length=12, max_length=12)
    names: tuple[str, str, str] = ("", "", "")

    @model_validator(mode="after")
    def validate_endings(self) -> Self:
        for ending in STRAIN_ENDINGS:
            if self.boxes[ending] and not all(self.boxes[:ending]):
                raise ValueError("A marked wound needs every earlier box marked.")
        return self

    @property
    def defeated(self) -> bool:
        return self.boxes[STRAIN_ENDINGS[-1]]

    @property
    def locked_boxes(self) -> frozenset[int]:
        """Boxes that must stay marked: everything before the last marked wound."""
        marked = [ending for ending in STRAIN_ENDINGS if self.boxes[ending]]
        return frozenset(range(max(marked))) if marked else frozenset()

    def lock_reason(self, index: int) -> str | None:
        """Why box ``index`` cannot change now, or None when the player may tick or clear it."""
        if index in self.locked_boxes:
            return LOCKED_NOTE
        # A wound can be marked once every box before it is marked; other boxes always.
        if not self.boxes[index] and index in STRAIN_ENDINGS and not all(self.boxes[:index]):
            return NOT_READY_NOTE
        return None

    def set_box(self, index: int, checked: bool) -> Self:
        index = checked_index(index, len(self.boxes), "Strain box is outside the tracker.")
        if checked != self.boxes[index] and (reason := self.lock_reason(index)):
            raise ValueError(reason)
        boxes = list(self.boxes)
        boxes[index] = checked
        return self.replace(boxes=boxes)

    def set_name(self, row: int, name: str) -> Self:
        row = checked_index(row, len(self.names), "Wound row is outside the tracker.")
        names = list(self.names)
        names[row] = name
        return self.replace(names=names)

    def take(self, points: int) -> Self:
        points = INDEX.validate_python(points)
        boxes = list(self.boxes)
        start = max((index + 1 for index in STRAIN_ENDINGS if boxes[index]), default=0)
        for index in range(start, len(boxes)):
            if points == 0:
                break
            if not boxes[index]:
                boxes[index] = True
                points -= 1
        return self.replace(boxes=boxes)

    def take_by_hand(self) -> Self:
        """Take 1 strain from the strain button; a strain-costing roll calls ``take`` instead."""
        # Taking strain starts after the last marked wound, so after Defeat nothing is left.
        if self.defeated:
            raise ValueError("Defeat is already marked.")
        return self.take(1)

    def recover(self, points: int) -> Self:
        """Unmark up to ``points`` of the newest strain; wounds and locked boxes stay marked."""
        points = INDEX.validate_python(points)
        boxes = list(self.boxes)
        for index in reversed(range(len(boxes))):
            if points == 0:
                break
            if boxes[index] and index not in STRAIN_ENDINGS and index not in self.locked_boxes:
                boxes[index] = False
                points -= 1
        return self.replace(boxes=boxes)

    def take_wound(self) -> Self:
        """Mark everything up to and including the next unmarked wound (or Defeat)."""
        ending = next((index for index in STRAIN_ENDINGS if not self.boxes[index]), None)
        if ending is None:
            raise ValueError("Defeat is already marked.")
        boxes = [index <= ending or marked for index, marked in enumerate(self.boxes)]
        return self.replace(boxes=boxes)

    def recover_wound(self) -> Self:
        """Unmark the newest marked wound. The strain before it stays marked."""
        if self.defeated:
            raise ValueError("Defeat is already marked.")
        wounds = [ending for ending in STRAIN_ENDINGS if self.boxes[ending]]
        if not wounds:
            raise ValueError("There is no wound to recover.")
        boxes = list(self.boxes)
        boxes[wounds[-1]] = False
        return self.replace(boxes=boxes)


def raised_die(result: RollResult, index: int, amount: int) -> tuple[DieResult, ...]:
    """The result's dice with ``amount`` added to the die at ``index``."""
    index = checked_index(index, len(result.dice), "That die is outside the dice pool.")
    dice = list(result.dice)
    dice[index] = DieResult(raw=dice[index].raw, bonus=dice[index].bonus + amount)
    return tuple(dice)


class ResourceSpend(FrozenModel):
    """What spending a full pool of Resources did."""

    effect: ResourceEffect
    # The 1d6 rolled to recover strain, and the strain boxes it cleared.
    die: Die | None = None
    recovered: Annotated[int, Field(ge=0)] = 0


class RollSession(BaseModel):
    model_config = ConfigDict(extra="forbid")

    profile_id: Genre = Genre.CORE
    attributes: AttributeSetup | None = None
    current_result: RollResult | None = None
    tech: TechState | None = None
    total_strain: int = Field(default=0, ge=0)
    total_corruption: int = Field(default=0, ge=0)
    strain: StrainTracker = Field(default_factory=StrainTracker)
    bonuses: NamedBonuses = Field(default_factory=NamedBonuses)
    # Heckboy power names, for the player's reference; they do not change rolls.
    power_names: tuple[str, str] = ("", "")
    # Heckboy only: the Second Wind can be used once.
    second_wind_used: bool = False
    # Ball Season only. It never changes the dice: a test against another tier costs extra hits to pass.
    standing: StandingDot = STANDING_START
    # This Isn't Happening only: the pool starts at the Charity rank when the game starts.
    resources: Annotated[int, Field(strict=True, ge=RESOURCES_MIN, le=RESOURCES_MAX)] | None = None
    # A +1d6 bought with Resources, waiting for the next test.
    resource_die: bool = False
    # Whether the third item, bought with Resources, has been crafted.
    item_crafted: bool = False
    # Oldheart: one optional name per manifestation, oldest first.
    manifestations: tuple[str, ...] = Field(default=(), max_length=MANIFESTATION_LIMIT)
    # Oldheart: the player unticks it when a new scenario starts.
    wound_recovered: bool = False

    @model_validator(mode="after")
    def validate_attributes(self) -> Self:
        if self.attributes is not None and self.attributes.profile_id != self.profile_id:
            raise ValueError("Attributes must match the session profile.")
        return self

    def set_bonus_name(self, kind: BonusKind, name: str) -> NamedBonuses:
        kind = BONUS_KIND.validate_python(kind)
        candidate = NamedBonuses.model_validate({**self.bonuses.model_dump(), kind.value: name})
        self.bonuses = candidate
        return candidate

    def set_power_name(self, index: int, name: str) -> None:
        index = checked_index(index, len(self.power_names), "No such power.")
        first, second = self.power_names
        self.power_names = (name, second) if index == 0 else (first, name)

    def _require(self, feature: Feature) -> None:
        PROFILES[self.profile_id].require(feature)

    def set_standing(self, standing: int) -> int:
        self._require(Feature.STANDING)
        try:
            standing = STANDING_DOT.validate_python(standing)
        except ValidationError as error:
            raise ValueError("Standing runs from Esteemed (dot 1) to Scandalous (dot 5).") from error
        self.standing = standing
        return standing

    def _current_test(self, doing: str = "applying bonuses") -> RollResult:
        previous = self.current_result
        if previous is None or previous.request.profile_id != self.profile_id:
            raise ValueError(f"Roll a test for the current genre kit before {doing}.")
        return previous

    def _named_bonus_result(self, kind: BonusKind) -> RollResult:
        previous = self._current_test()
        if not self.bonuses.name(kind).strip():
            raise ValueError(f"Name the {bonus_words(kind)} before applying it.")
        return previous

    def apply_item(self, kind: BonusKind, index: int) -> RollResult:
        kind = BONUS_KIND.validate_python(kind)
        if kind == BonusKind.EXPERTISE:
            raise ValueError("Expertise is not an item.")
        self._require(Feature.ITEMS)
        if kind == BonusKind.CRAFTED_ITEM and not self.item_crafted:
            raise ValueError(f"Spend {RESOURCES_MAX} Resources to craft an item first.")
        previous = self._named_bonus_result(kind)
        if kind in previous.applied_items:
            raise ValueError(f"The {bonus_words(kind)} was already used on this test.")
        dice = raised_die(previous, index, 1)
        candidate = previous.replace(dice=dice, applied_items=previous.applied_items | {kind})
        return self._replace_result(candidate)

    def apply_tech(self, index: int, die: int) -> RollResult:
        """Add a defined piece's strength to one die of the current test, then weaken it by 1."""
        previous = self._current_test()
        tech, piece = self._named_piece(index, "using")
        if piece.strength == 0:
            raise ValueError(f"{piece.label(index)} is depleted.")
        if index in previous.applied_tech:
            raise ValueError(f"{piece.label(index)} was already used on this test.")
        candidate = previous.replace(
            dice=raised_die(previous, die, piece.strength), applied_tech=previous.applied_tech | {index}
        )
        spent = TechPiece(name=piece.name, strength=piece.strength - 1)
        self.tech = tech.with_piece(index, spent)
        return self._replace_result(candidate)

    def apply_expertise(self) -> RollResult:
        previous = self._named_bonus_result(BonusKind.EXPERTISE)
        if previous.request.expertise:
            raise ValueError("Expertise has already been applied to this test.")
        candidate = previous.replace(request=previous.request.replace(expertise=True))
        return self._replace_result(candidate)

    def _replace_result(self, candidate: RollResult) -> RollResult:
        self.current_result = candidate
        return candidate

    def configure_attributes(self, ranks: tuple[int, ...]) -> AttributeSetup:
        if self.attributes is not None:
            raise ValueError("Attributes are fixed until changing genre kit or starting a new character.")
        candidate = AttributeSetup(profile_id=self.profile_id, ranks=ranks)
        self.attributes = candidate
        if PROFILES[self.profile_id].has_tech:
            self.start_scenario()
        if PROFILES[self.profile_id].has_resources:
            self.resources = self.attribute_rank(CHARITY)
        return candidate

    def require_tech(self) -> TechState:
        if self.tech is None:
            raise ValueError(f"{PROFILES[self.profile_id].name} has no Tech.")
        return self.tech

    def _named_piece(self, index: int, verb: str) -> tuple[TechState, TechPiece]:
        """The Tech and its piece at ``index``, refused while the piece has no name."""
        tech = self.require_tech()
        piece = tech.piece(index)
        if not piece.defined:
            raise ValueError(f"Name Tech {index + 1} before {verb} it.")
        return tech, piece

    def require_pool(self) -> int:
        if self.resources is None:
            raise ValueError(f"{PROFILES[self.profile_id].name} has no Resources.")
        return self.resources

    def gain_resources(self, amount: int) -> int:
        """Add to the pool, which holds at most ``RESOURCES_MAX``; returns what was gained."""
        pool = self.require_pool()
        gained = min(amount, RESOURCES_MAX - pool)
        self.resources = pool + gained
        return gained

    def spend_on_barricade(self, spent: int, *, build: bool) -> int:
        """Spend Resources on a barricade and return the strength built or added.

        Building costs the Endurance rank for strength 1 and 1 more per Resource beyond it;
        strengthening adds 1 per Resource. The pool never drops below ``RESOURCES_MIN``.
        """
        spent = AMOUNT.validate_python(spent)
        pool = self.require_pool()
        if pool - spent < RESOURCES_MIN:
            raise ValueError(f"Spending {spent} would leave fewer than {RESOURCES_MIN} Resources.")
        strength = spent
        if build:
            cost = self.attribute_rank(ENDURANCE)
            if spent < cost:
                raise ValueError(f"A barricade costs at least {cost} Resources, your Endurance.")
            strength = 1 + spent - cost
        self.resources = pool - spent
        return strength

    def sacrifice_item(self, kind: BonusKind) -> int:
        """Give up the named item for ``SACRIFICE_RESOURCES``; returns what the pool took."""
        kind = BONUS_KIND.validate_python(kind)
        pool = self.require_pool()
        if kind == BonusKind.EXPERTISE:
            raise ValueError("Expertise is not an item to sacrifice.")
        if not self.bonuses.name(kind).strip():
            raise ValueError("Name the item before sacrificing it.")
        if pool >= RESOURCES_MAX:
            raise ValueError("The pool is full: a sacrifice would gain nothing.")
        if kind == BonusKind.CRAFTED_ITEM:
            self.lose_crafted_item()
        else:
            self.bonuses = self.bonuses.replace(**{kind.value: ""})
        return self.gain_resources(SACRIFICE_RESOURCES)

    def recover_strain(self, points: int) -> int:
        """Clear up to ``points`` of the newest strain; returns how many boxes were cleared."""
        recovered = self.strain.recover(points)
        cleared = sum(self.strain.boxes) - sum(recovered.boxes)
        self.strain = recovered
        return cleared

    def second_wind(self) -> int:
        """Heckboy's one Second Wind: clear up to ``SECOND_WIND_STRAIN`` of the newest strain."""
        self._require(Feature.SECOND_WIND)
        if self.second_wind_used:
            raise ValueError("The Second Wind is already used.")
        self._require_strain_to_clear()
        self.second_wind_used = True
        return self.recover_strain(SECOND_WIND_STRAIN)

    def _require_strain_to_clear(self) -> None:
        """Refuse a recovery that would clear nothing, so what pays for it is not lost."""
        if self.strain.recover(1) == self.strain:
            raise ValueError("No strain to clear: wounds and the strain before them stay marked.")

    def adjust_resources(self, amount: int) -> int:
        """Add to or take from the pool, for taxes, Danger abilities and hits spent on it."""
        pool = self.require_pool() + amount
        if pool > RESOURCES_MAX:
            raise ValueError(f"Resources cannot go above {RESOURCES_MAX}.")
        if pool < RESOURCES_MIN:
            raise ValueError(f"Resources cannot go below {RESOURCES_MIN}.")
        self.resources = pool
        return pool

    def spend_resources(self, effect: ResourceEffect, *, rng: Random) -> ResourceSpend:
        """Spend a full pool on ``effect``, then reset the pool to the Charity rank."""
        effect = RESOURCE_EFFECT.validate_python(effect)
        if self.require_pool() < RESOURCES_MAX:
            raise ValueError(f"Spending needs a full pool of {RESOURCES_MAX} Resources.")
        gain = {
            ResourceEffect.EXTRA_DIE: self._arm_resource_die,
            ResourceEffect.AUTO_PASS: lambda _rng: ResourceSpend(effect=ResourceEffect.AUTO_PASS),
            ResourceEffect.CRAFT_ITEM: self._craft_item,
            ResourceEffect.RECOVER_STRAIN: self._recover_strain,
        }[effect]
        spend = gain(rng)
        self.resources = self.attribute_rank(CHARITY)
        return spend

    def _arm_resource_die(self, _rng: Random) -> ResourceSpend:
        if self.resource_die:
            raise ValueError("A Resources die is already waiting for the next test.")
        self.resource_die = True
        return ResourceSpend(effect=ResourceEffect.EXTRA_DIE)

    def _craft_item(self, _rng: Random) -> ResourceSpend:
        if self.item_crafted:
            raise ValueError("You already carry the most items you can (3).")
        self.item_crafted = True
        return ResourceSpend(effect=ResourceEffect.CRAFT_ITEM)

    def _recover_strain(self, rng: Random) -> ResourceSpend:
        self._require_strain_to_clear()
        die = roll_d6(rng)
        cleared = self.recover_strain(die)
        return ResourceSpend(effect=ResourceEffect.RECOVER_STRAIN, die=die, recovered=cleared)

    def add_corruption(self, amount: int, *, rng: Random) -> ManifestationCheck:
        """Gain corruption in one go and make the manifestation check it calls for."""
        self._require(Feature.CORRUPTION)
        amount = AMOUNT.validate_python(amount)
        score = self.total_corruption + amount
        check = manifestation_check(amount, score, rng, succumbed=self.succumbed)
        self.total_corruption += amount
        if check.triggered and not check.succumbed:
            self.manifestations = (*self.manifestations, "")
        return check

    @property
    def in_play(self) -> bool:
        """Whether play has changed anything: ranks, strain, Corruption or Standing."""
        changes = (
            self.attributes is not None,
            self.total_strain,
            self.total_corruption,
            any(self.strain.boxes),
            self.manifestations,
            self.standing != STANDING_START,
        )
        return any(changes)

    @property
    def succumbed(self) -> bool:
        return len(self.manifestations) >= MANIFESTATION_LIMIT

    def add_manifestation(self) -> None:
        """A manifestation from outside a check, such as delivering an undesirable quarry."""
        self._require(Feature.CORRUPTION)
        if self.succumbed:
            raise ValueError("The character has already succumbed to corruption.")
        self.manifestations = (*self.manifestations, "")

    def remove_manifestation(self) -> None:
        """Correct a manifestation added by mistake; the newest goes first."""
        if not self.manifestations:
            raise ValueError("There is no manifestation to remove.")
        self.manifestations = self.manifestations[:-1]

    def recover_wound(self) -> None:
        """Oldheart's wound recovery, once per scenario, for a character with a manifestation."""
        self._require(Feature.CORRUPTION)
        if not self.manifestations:
            raise ValueError("Recovering a wound needs a manifestation.")
        if self.wound_recovered:
            raise ValueError("A wound was already recovered this scenario.")
        self.strain = self.strain.recover_wound()
        self.wound_recovered = True

    def set_wound_recovered(self, recovered: bool) -> None:
        self._require(Feature.CORRUPTION)
        self.wound_recovered = recovered

    def set_strain_name(self, row: int, name: str) -> None:
        self.strain = self.strain.set_name(row, name)

    def set_manifestation_name(self, index: int, name: str) -> None:
        index = checked_index(index, len(self.manifestations), "No such manifestation.")
        names = list(self.manifestations)
        names[index] = name
        self.manifestations = tuple(names)

    def lose_crafted_item(self) -> None:
        """Drop the crafted item, which frees its slot for another one."""
        if not self.item_crafted:
            raise ValueError("There is no crafted item to lose.")
        self.item_crafted = False
        self.bonuses = self.bonuses.replace(crafted_item="")

    def attribute_rank(self, attribute: str) -> int:
        if self.attributes is None:
            raise ValueError("Set the ranks and press Start game first.")
        return self.attributes.rank(attribute)

    def start_scenario(self) -> TechState:
        """Empty every Tech slot (one per Muscle rank); a slot gives Science + Culture when used."""
        self._require(Feature.TECH)
        science = self.attribute_rank(SCIENCE)
        culture = self.attribute_rank(CULTURE)
        candidate = TechState(
            science=science,
            culture=culture,
            pieces=(TechPiece(strength=science + culture),) * self.attribute_rank(MUSCLE),
        )
        self.tech = candidate
        return candidate

    def set_tech_name(self, index: int, name: str) -> TechState:
        tech = self.require_tech()
        piece = tech.piece(index)
        candidate = tech.with_piece(index, TechPiece(name=name, strength=piece.strength))
        self.tech = candidate
        return candidate

    def sacrifice_tech(self, index: int) -> TechPiece:
        """Drop a piece to 0 strength to stop a Danger's extermination; returns it as it was."""
        tech, piece = self._named_piece(index, "sacrificing")
        if piece.strength == 0:
            raise ValueError(f"{piece.label(index)} is already at 0.")
        self.tech = tech.with_piece(index, TechPiece(name=piece.name, strength=0))
        return piece

    def roll(self, request: RollRequest, *, rng: Random) -> RollResult:
        self.validate_next_request(request)
        # Not part of the check above, as a saved draft may still hold a power after Defeat.
        if request.power != PowerMode.NONE and self.strain.defeated:
            raise ValueError("Defeat is already marked, so no power can be used.")
        candidate = RollResult(
            request=request,
            dice=tuple(DieResult(raw=roll_d6(rng)) for _ in range(request.pool_size)),
            strain_delta=request.power.cost,
        )
        next_strain = self.strain.take(candidate.strain_delta)
        self.strain = next_strain
        if request.resource_die:
            self.resource_die = False
        self.total_strain += candidate.strain_delta
        return self._replace_result(candidate)

    def validate_request(self, request: RollRequest) -> None:
        """Refuse a request for another kit or rank. A result's request must pass this too."""
        if request.profile_id != self.profile_id:
            raise ValueError("Request must match the session profile.")
        if request.attribute_rank != self.attribute_rank(request.attribute):
            raise ValueError("Tested rank must match the assigned attribute value.")

    def validate_next_request(self, request: RollRequest) -> None:
        """Refuse a request the next test cannot use. A saved draft must pass this too."""
        self.validate_request(request)
        if request.resource_die and not self.resource_die:
            raise ValueError("No Resources die is waiting; spend a full pool first.")
        if request.manifestations != len(self.manifestations):
            raise ValueError("Tested manifestations must match the character's.")

    def reroll(self, indices: set[int], *, rng: Random) -> RollResult:
        indices = INDICES.validate_python(indices)
        self._require(Feature.CORRUPTION)
        previous = self._current_test("rerolling")
        if not indices or any(index >= len(previous.dice) for index in indices):
            raise ValueError("Select at least one valid die from the current test.")
        # A rerolled die keeps an item's +1.
        dice = tuple(
            DieResult(raw=roll_d6(rng), bonus=die.bonus) if index in indices else die
            for index, die in enumerate(previous.dice)
        )
        candidate = RollResult(
            request=previous.request,
            dice=dice,
            corruption_delta=len(indices),
            applied_items=previous.applied_items,
            applied_tech=previous.applied_tech,
            manifestation_check=self.add_corruption(len(indices), rng=rng),
        )
        return self._replace_result(candidate)
