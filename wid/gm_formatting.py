"""Plain-text renderings of the GM's game: the scene, its Dangers and the scenario."""

from wid.dangers import (
    BARRICADE_MAX,
    DEFAULT_ABILITIES,
    TARGETS,
    Ability,
    Activation,
    Complexity,
    Danger,
    Difficulty,
    Scene,
    SceneEnd,
    classes_for,
    defending_attribute,
)
from wid.formatting import counted, one_line
from wid.profiles import Genre
from wid.scenario import RollOn, Scenario, ScenarioDanger, ScenarioList, Slot

NO_DANGER_HINT = "Add a Danger to start the scene."
NO_ACTIVATION_HINT = "Activate the Danger to see its roll here."
SCENARIO_LIST_LABELS = {
    ScenarioList.SCENE_STARTERS: "Scene starters",
    ScenarioList.NPCS: "NPCs",
    ScenarioList.WAYPOINTS: "Waypoints",
    ScenarioList.OBSTACLES: "Obstacles",
}
# What **Roll on** offers: the four lists, then the incitement table.
ROLL_ON_LABELS: dict[RollOn, str] = {kind: label for kind, label in SCENARIO_LIST_LABELS.items()} | {
    Slot.INCITEMENT: "Incitement"
}
INCITEMENT_ROLLS = ("1–2", "3–4", "5–6")
LOADOUT_COLUMNS = ("Die", "Ability", "Target", "Attribute")
CLASS_REFERENCE_COLUMNS = ("Class", "Die 4", "Die 5")
DIFFICULTY_REFERENCE_COLUMNS = ("Difficulty", "Hits", "Threshold", "Die 6")
REFERENCE_DICE = (
    f"Dice 1 to 3 are {', '.join(ability.label for ability in DEFAULT_ABILITIES[:-1])} and "
    f"{DEFAULT_ABILITIES[-1].label} for every Danger; the class gives dice 4 and 5, the "
    "difficulty die 6."
)


def hits_text(hits: int) -> str:
    return f"{counted(hits, 'hit', 'hits')} to pass"


def difficulty_and_class(danger: Danger) -> str:
    """Such as ``Heavy Brute``."""
    return f"{danger.difficulty.label} {danger.danger_class.label}"


def danger_kind(danger: Danger) -> str:
    """Such as ``Heavy Brute``, with the standing after the class in Ball Season."""
    kind = difficulty_and_class(danger)
    return kind if danger.standing is None else f"{kind}, {danger.standing.label}"


def danger_summary(danger: Danger, index: int, pc_count: int) -> str:
    """One Danger's line, such as ``Danger 1: Heavy Brute — threshold 8, 1 hit to pass``."""
    return (
        f"{one_line(danger.label(index))}: {danger_kind(danger)} — "
        f"threshold {danger.threshold(pc_count)}, {hits_text(danger.hits_to_pass)}"
    )


def scene_summary(scene: Scene) -> str:
    """The combined threshold, what is raised and committed, and the strongest Danger's hits."""
    if not scene.dangers:
        return NO_DANGER_HINT
    raised = f" (raised {scene.raised})" if scene.raised else ""
    endings = {
        "Overcome": scene.overcome,
        "Dangers fight each other": scene.hostile,
        barricade_text(scene.barricade): scene.barricade,
    }
    return (
        f"Threshold {scene.threshold}{raised}, progress {scene.progress} — "
        f"{hits_text(scene.hits_to_pass)}"
        + "".join(f". {ending}" for ending, shown in endings.items() if shown)
    )


def barricade_text(strength: int) -> str:
    return f"Barricade {strength} of {BARRICADE_MAX}" if strength else "No barricade"


def revelations_line(scene: Scene) -> str:
    """Oldheart's track, such as ``Revelations: 5 of 12 advanced, 1 of 3 revealed``."""
    return (
        f"Revelations: {scene.revelation_progress} of {scene.revelation_total} advanced, "
        f"{scene.revealed} of {scene.revelations} revealed"
    )


def task_strain_line(complexity: Complexity, pc_count: int, mismatched: int = 0) -> str:
    """A task's history line. In Ball Season each ``mismatched`` PC adds 1 strain."""
    base = complexity.strain_total(pc_count)
    pcs = counted(pc_count, "PC", "PCs")
    text = f"{complexity.label} task: {base + mismatched} strain for {pcs} to share"
    if mismatched:
        text += f" ({base}, +{mismatched} for the PCs of another standing)"
    return f"{text}."


def danger_title(danger: Danger, index: int) -> str:
    """A Danger's name with its difficulty and class, such as ``Zeus (Mega Titan)``."""
    return f"{one_line(danger.label(index))} ({difficulty_and_class(danger)})"


def scenario_line(scenario: Scenario) -> str:
    """The scenario for an export, such as ``Scenario: Night Ferry — Colossus (Mega Titan)``."""
    text = f"Scenario: {one_line(scenario.title) or 'Untitled'}"
    if scenario.dangers:
        titles = (danger_title(danger, index) for index, danger in enumerate(scenario.dangers))
        text += f" — {', '.join(titles)}"
    return text


def scene_record(scene: Scene, end: SceneEnd) -> str:
    """History entry for a scene that ended, with the scene's notes below."""
    titles = ", ".join(danger_title(danger, index) for index, danger in enumerate(scene.dangers))
    text = f"Scene {end}: {titles}, progress {scene.progress} of {scene.threshold}."
    if end == SceneEnd.LOST:
        text += " They're dead. They're all dead!"
    notes = scene.notes.strip()
    return f"{text}\n{notes}" if notes else text


def roll_on_line(kind: RollOn, die: int, entry: str) -> str:
    """History line for a roll on the scenario, such as ``Waypoints (4): The old bus depot.``"""
    entry = one_line(entry) or "nothing is written there"
    return f"{ROLL_ON_LABELS[kind]} ({die}): {entry}."


def scenario_danger_text(danger: ScenarioDanger | None) -> str:
    """The description and prep notes of the scenario Danger a scene was started from."""
    if danger is None:
        return ""
    return "\n\n".join(text.strip() for text in (danger.description, danger.notes) if text.strip())


def loadout_heading(scene: Scene) -> str:
    """Whose loadout the activation table shows, or nothing with no Danger."""
    index = scene.acting_index
    return "" if index is None else f"Loadout: {danger_title(scene.dangers[index], index)}"


def acting_notice(scene: Scene) -> str:
    index = scene.acting_index
    if scene.acting is None or index is None:
        return "Acting Danger: the strongest."
    return f"Acting Danger: {danger_title(scene.dangers[index], index)}."


def activation_line(activation: Activation) -> str:
    """History line for an activation, the three dice in the order they were rolled."""
    dice = ", ".join(str(die) for die in activation.dice)
    text = (
        f"{danger_title(activation.danger, activation.index)} activates ({dice}): "
        f"{activation.ability.label} — {activation.target}, defending with {activation.attribute}"
    )
    if activation.danger.standing is not None:
        text += f"; the Danger is {activation.danger.standing.label}"
    return text


def class_reference_rows(genre: Genre) -> list[tuple[str, str, str]]:
    """Each class the kit offers, with the abilities it puts on dice 4 and 5."""
    return [(kind.label, kind.abilities[0].label, kind.abilities[1].label) for kind in classes_for(genre)]


def difficulty_reference_rows(pc_count: int) -> list[tuple[str, str, str, str]]:
    """Each difficulty with its hits to pass, its threshold for ``pc_count`` PCs and die 6."""
    return [
        (
            difficulty.label,
            str(difficulty.rule.hits_to_pass),
            str(difficulty.rule.threshold(pc_count)),
            difficulty.rule.ability.label,
        )
        for difficulty in Difficulty
    ]


def loadout_rows(loadout: tuple[Ability, ...], genre: Genre) -> list[tuple[str, str, str, str]]:
    """The activation table for a loadout, a row per die under ``LOADOUT_COLUMNS``."""
    return [
        (str(die), ability.label, TARGETS[die - 1], defending_attribute(genre, die))
        for die, ability in enumerate(loadout, start=1)
    ]
