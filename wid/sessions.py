import os
import re
import sys
from collections.abc import Callable
from enum import StrEnum
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any, ClassVar, Literal, Self, overload

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationInfo,
    model_validator,
)

from wid.dangers import Scene, renamed
from wid.history import HistoryEntry
from wid.profiles import CULTURE, MUSCLE, PROFILES, SCIENCE, Feature, Genre
from wid.rolls import STANDING_START, FrozenModel, Index, RollRequest, RollSession
from wid.scenario import Scenario
from wid.storage import write_text

# wid run inside WSL, with the browser in Windows, is given Windows paths that WSL keeps
# under /mnt (C:\Users is /mnt/c/Users).
IN_WSL = "WSL_DISTRO_NAME" in os.environ
WINDOWS_PATH = re.compile(r"([A-Za-z]):[\\/](.*)")


def example_path() -> str:
    """A save's path in this computer's own form, for the hint by the browser's path boxes."""
    if sys.platform == "win32" or IN_WSL:
        return r"C:\Users\you\Documents\friday.json"
    return "~/Documents/friday.json"


def wsl_path(value: str) -> str:
    """A Windows path as WSL sees it, such as ``/mnt/c/Users/game.json``; others as given."""
    match = WINDOWS_PATH.fullmatch(value)
    if match is None:
        return value
    drive, rest = match.groups()
    return f"/mnt/{drive.lower()}/{rest.replace('\\', '/')}"


def session_file_path(value: str | Path, *, label: str = "session file") -> Path:
    value = str(value).strip()
    if not value:
        raise ValueError(f"Choose a {label} path.")
    if IN_WSL:
        value = wsl_path(value)
    try:
        path = Path(value).expanduser()
    except RuntimeError as error:
        raise ValueError("Could not determine the path's home directory.") from error
    # Checked first, so a folder is never offered as a file to replace.
    if path.is_dir():
        raise ValueError("That path is a folder; add a file name.")
    return path


class CharacterDetails(FrozenModel):
    name: str = ""
    looks: str = ""
    nature: str = ""


SaveData = dict[str, Any]


def note_succumbed_checks(data: SaveData) -> SaveData:
    """Version 2 notes on each manifestation check whether the character had already succumbed.

    Version 1 checks have no note, and its default (not succumbed) is how they were worded then.
    """
    return data


def add_wound_recovery(data: SaveData) -> SaveData:
    """Version 3 adds Oldheart's wound recovery, unticked in older saves."""
    return data


def upgrade_dangers(data: SaveData) -> SaveData:
    """Version 2 gives each Danger an id, in the order the scene lists them, and calls the
    competent difficulty heavy, as the game's creator renamed it."""
    scene = data["scene"]
    dangers = [
        {**danger, "id": index, "difficulty": renamed(danger["difficulty"])}
        for index, danger in enumerate(scene["dangers"])
    ]
    return {**data, "scene": {**scene, "dangers": dangers, "next_id": len(dangers)}}


type Upgrades = dict[int, Callable[[SaveData], SaveData]]
# Passed when reading a file, where a missing version is refused; a save built in code has none.
FROM_FILE = {"from_file": True}
# Each step turns a file of the version it is keyed by into the next version's data.
UPGRADES: Upgrades = {1: note_succumbed_checks, 2: add_wound_recovery}
GM_UPGRADES: Upgrades = {1: upgrade_dangers}


def upgrade_step(step: Callable[[SaveData], SaveData], data: SaveData, version: int) -> SaveData:
    """Run one upgrade; a file it cannot handle is refused rather than crashing a front end."""
    try:
        return step(data)
    except Exception as error:
        raise ValueError(f"This file could not be upgraded from save format {version}.") from error


NAME_MAX = 100
SessionName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=NAME_MAX)
]


class SaveFile(FrozenModel):
    upgrades: ClassVar[Upgrades]
    # Each kind of save declares these itself, so a save file's keys keep their order.
    if TYPE_CHECKING:
        name: str
        notes: str
        history: tuple[HistoryEntry, ...]

    @model_validator(mode="before")
    @classmethod
    def upgrade(cls, data: Any, info: ValidationInfo) -> Any:
        """Bring an older save up to the current version, one step at a time.

        A file from a newer wid, with no version, or with a version no wid wrote, gets a message
        that says so instead of pydantic's "Input should be 2".
        """
        if not isinstance(data, dict):
            return data
        current = cls.model_fields["version"].default
        if "version" not in data and info.context == FROM_FILE:
            raise ValueError("This file has no version, so wid did not save it.")
        version = data.get("version", current)
        # true and 1.0 both equal 1 in Python; wid never writes either.
        if type(version) is int:
            while (step := cls.upgrades.get(version)) is not None:
                data = {**upgrade_step(step, data, version), "version": version + 1}
                version += 1
            if version == current:
                return data
            if version > current:
                raise ValueError("This file was saved by a newer wid. Update wid to load it.")
        raise ValueError(f"This file has an unknown save format version ({version!r}).")

    def save(self, path: Path, *, overwrite: bool = False) -> None:
        write_text(path, self.model_dump_json(indent=2), overwrite=overwrite)


def applied_tech(session: RollSession) -> frozenset[int]:
    result = session.current_result
    return result.applied_tech if result is not None else frozenset()


# Each kit feature a saved character can hold, and whether it does.
SAVED_FEATURES: tuple[tuple[Feature, Callable[[RollSession], object]], ...] = (
    (Feature.POWERS, lambda session: session.total_strain),
    (Feature.SECOND_WIND, lambda session: session.second_wind_used),
    (
        Feature.CORRUPTION,
        lambda session: (
            session.total_corruption or session.manifestations or session.wound_recovered
        ),
    ),
    (Feature.STANDING, lambda session: session.standing != STANDING_START),
    (
        Feature.RESOURCES,
        lambda session: (
            session.resources is not None or session.resource_die or session.item_crafted
        ),
    ),
    (Feature.TECH, lambda session: session.tech is not None or applied_tech(session)),
)


class SavedSession(SaveFile):
    upgrades = UPGRADES
    version: Literal[3] = 3
    name: SessionName
    session: RollSession
    draft: RollRequest
    notes: str = ""
    character: CharacterDetails = Field(default_factory=CharacterDetails)
    history: tuple[HistoryEntry, ...] = ()
    reroll_indices: tuple[Index, ...] = ()
    item_target: Index | None = None

    @model_validator(mode="after")
    def validate_state(self) -> Self:
        if self.session.attributes is None:
            raise ValueError("Start the game before saving a session.")
        self.validate_request(self.draft)
        self.validate_draft()
        self.validate_result()
        self.validate_features()
        self.validate_tech()
        self.validate_pool_of_resources()
        self.validate_item_target()
        self.validate_reroll_indices()
        return self

    def validate_request(self, request: RollRequest) -> None:
        if request.profile_id != self.session.profile_id:
            raise ValueError("Saved request must match the session genre.")
        if request.attribute_rank != self.session.attribute_rank(request.attribute):
            raise ValueError("Saved request must use the assigned attribute rank.")

    def validate_result(self) -> None:
        session = self.session
        result = session.current_result
        if result is None:
            return
        self.validate_request(result.request)
        if result.strain_delta != result.request.power.cost:
            raise ValueError("Result strain must match its power.")
        if result.strain_delta > session.total_strain:
            raise ValueError("Result strain exceeds session total.")
        if result.corruption_delta > session.total_corruption:
            raise ValueError("Result Corruption exceeds session total.")
        if result.corruption_delta > len(result.dice):
            raise ValueError("Invalid reroll Corruption cost.")

    def validate_draft(self) -> None:
        if self.draft.manifestations != len(self.session.manifestations):
            raise ValueError("Draft manifestations must match the character's.")
        if self.draft.resource_die and not self.session.resource_die:
            raise ValueError("Draft Resources die requires a waiting die.")

    def validate_features(self) -> None:
        """Refuse a session holding something its kit lacks, such as Tech in Core WiD."""
        profile = PROFILES[self.session.profile_id]
        for feature, held in SAVED_FEATURES:
            if held(self.session):
                profile.require(feature)

    def validate_pool_of_resources(self) -> None:
        if PROFILES[self.session.profile_id].has_resources and self.session.resources is None:
            raise ValueError("This Isn't Happening needs its Resources pool.")

    def validate_tech(self) -> None:
        session = self.session
        tech = session.tech
        if not PROFILES[session.profile_id].has_tech:
            return
        if tech is None:
            raise ValueError("Second Contact needs its Tech slots.")
        ranks = (session.attribute_rank(SCIENCE), session.attribute_rank(CULTURE))
        if (tech.science, tech.culture) != ranks:
            raise ValueError("Tech must use the assigned Science and Culture ranks.")
        if len(tech.pieces) != session.attribute_rank(MUSCLE):
            raise ValueError("Tech needs one slot per Muscle rank.")
        if any(index >= len(tech.pieces) for index in applied_tech(session)):
            raise ValueError("Used Tech is outside the Tech slots.")

    def validate_item_target(self) -> None:
        if self.item_target is None:
            return
        result = self.session.current_result
        if result is None or self.item_target >= len(result.dice):
            raise ValueError("Item target requires a valid die from the current result.")

    def validate_reroll_indices(self) -> None:
        if not self.reroll_indices:
            return
        result = self.session.current_result
        if not PROFILES[self.session.profile_id].has_corruption or result is None:
            raise ValueError("Reroll selections require an Oldheart result.")
        if any(index >= len(result.dice) for index in self.reroll_indices):
            raise ValueError("Reroll selection is outside the current result.")


class GmSave(SaveFile):
    """A GM's game: the kit, the scene and the scenario. ``kind`` tells it from a player's
    save, which has none, and its version counts on its own."""

    upgrades = GM_UPGRADES
    kind: Literal["gm"] = "gm"
    version: Literal[2] = 2
    name: SessionName
    genre: Genre
    scene: Scene
    scenario: Scenario = Scenario()
    notes: str = ""
    history: tuple[HistoryEntry, ...] = ()

    @model_validator(mode="after")
    def validate_kit(self) -> Self:
        if not self.scene.fits(self.genre):
            raise ValueError(f"The scene holds something {PROFILES[self.genre].name} lacks.")
        if not self.scenario.fits(self.genre):
            raise ValueError(f"The scenario holds something {PROFILES[self.genre].name} lacks.")
        return self


class SaveHeader(BaseModel):
    """Only the field that says which mode wrote a save file."""

    model_config = ConfigDict(extra="ignore")

    kind: str = "player"


class Role(StrEnum):
    """Who a game belongs to. The values are what a save file's ``kind`` holds."""

    PLAYER = "player"
    GM = "gm"

    @property
    def other(self) -> Self:
        return Role.GM if self is Role.PLAYER else Role.PLAYER


SAVE_MODELS: dict[Role, type[SavedSession] | type[GmSave]] = {
    Role.PLAYER: SavedSession,
    Role.GM: GmSave,
}
# What a file of the other role says: the flag that opens it.
OTHER_ROLE = {
    Role.PLAYER: "This file holds a player's game; start wid without --gm to open it.",
    Role.GM: "This file holds a GM's game; start wid with --gm to open it.",
}


def file_role(path: str) -> Role | None:
    """The role the save at ``path`` belongs to, or None when it cannot be read or names no
    role: the app started then reports why."""
    try:
        text = session_file_path(path).read_text(encoding="utf-8")
        return Role(SaveHeader.model_validate_json(text).kind)
    except (OSError, ValueError):
        return None


@overload
def parse_save(text: str, role: Literal[Role.PLAYER]) -> SavedSession: ...
@overload
def parse_save(text: str, role: Literal[Role.GM]) -> GmSave: ...
def parse_save(text: str, role: Role) -> SavedSession | GmSave:
    """A save for ``role`` from its JSON; a file of the other role says which flag opens it."""
    found = SaveHeader.model_validate_json(text).kind
    if found not in SAVE_MODELS:
        raise ValueError(f"This file has an unknown save kind ({found!r}).")
    if found != role:
        raise ValueError(OTHER_ROLE[Role(found)])
    return SAVE_MODELS[role].model_validate_json(text, context=FROM_FILE)


class Recovery(FrozenModel):
    """The game as wid last changed it, kept until it is saved, so a crash loses nothing.

    A save needs a name, so ``game`` may carry a stand-in; ``name`` is the one the player typed,
    and ``path`` is the session file the game would be saved to.
    """

    name: str = ""
    path: str = ""
    game: SavedSession | GmSave

    @classmethod
    def read(cls, text: str) -> Self:
        return cls.model_validate_json(text, context=FROM_FILE)
