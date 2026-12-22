from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class Genre(StrEnum):
    CORE = "core"
    HECKBOY = "heckboy"
    SECOND_CONTACT = "second_contact"
    OLDHEART = "oldheart"
    BALL_SEASON = "ball_season"
    THIS_ISNT_HAPPENING = "this_isnt_happening"


class Feature(StrEnum):
    """What a kit can have; the value is its name in "Core WiD has no Tech."."""

    ITEMS = "items"
    POWERS = "powers"
    SECOND_WIND = "Second Wind"
    TECH = "Tech"
    # Oldheart's rerolls, which cost Corruption and can bring manifestations.
    CORRUPTION = "Corruption"
    STANDING = "Standing"
    RESOURCES = "Resources"
    # The scene trackers a kit gives the GM.
    BARRICADE = "barricade"
    REVELATIONS = "revelations track"


class Recovers(StrEnum):
    """What a kit's recovery after a Danger gives back, where the kit states an amount."""

    STRAIN = "strain"
    RESOURCES = "resources"


class WiDProfile(BaseModel):
    """A kit's name, attributes, features and colours."""

    model_config = ConfigDict(frozen=True)

    genre: Genre
    name: str
    attributes: tuple[str, ...] = ("Athleticism", "Composure", "Reasoning")
    features: frozenset[Feature] = frozenset({Feature.ITEMS})
    # None where the kit's text gives no amount.
    recovers: Recovers | None = None
    # The kit's highlight on light paper and on dark paper (the browser's dark colours).
    highlight: str = "#B22222"
    dark_highlight: str = "#EF6A63"

    def require(self, feature: Feature) -> None:
        if feature not in self.features:
            raise ValueError(f"{self.name} has no {feature}.")

    @property
    def uses_items(self) -> bool:
        return Feature.ITEMS in self.features

    @property
    def has_powers(self) -> bool:
        return Feature.POWERS in self.features

    @property
    def has_second_wind(self) -> bool:
        return Feature.SECOND_WIND in self.features

    @property
    def has_tech(self) -> bool:
        return Feature.TECH in self.features

    @property
    def has_corruption(self) -> bool:
        return Feature.CORRUPTION in self.features

    @property
    def has_standing(self) -> bool:
        return Feature.STANDING in self.features

    @property
    def has_resources(self) -> bool:
        return Feature.RESOURCES in self.features

    @property
    def has_barricade(self) -> bool:
        return Feature.BARRICADE in self.features

    @property
    def has_revelations(self) -> bool:
        return Feature.REVELATIONS in self.features


# Attributes the rules read by name.
SCIENCE, CULTURE, MUSCLE = "Science", "Culture", "Muscle"
DEPRAVITY, HOSPITALITY = "Depravity", "Hospitality"
ENDURANCE, CHARITY = "Endurance", "Charity"

PROFILES = {
    Genre.CORE: WiDProfile(genre=Genre.CORE, name="Core WiD"),
    Genre.HECKBOY: WiDProfile(
        genre=Genre.HECKBOY,
        name="Heckboy",
        attributes=("Aberrance", "Ferocity", "Savvy"),
        features=frozenset({Feature.ITEMS, Feature.POWERS, Feature.SECOND_WIND}),
        recovers=Recovers.STRAIN,
        highlight="#D94F00",
        dark_highlight="#FF8A4C",
    ),
    Genre.SECOND_CONTACT: WiDProfile(
        genre=Genre.SECOND_CONTACT,
        name="Second Contact",
        attributes=(SCIENCE, CULTURE, MUSCLE),
        # Tech replaces items in this kit.
        features=frozenset({Feature.TECH}),
        highlight="#0072B2",
        dark_highlight="#5AB4F0",
    ),
    Genre.OLDHEART: WiDProfile(
        genre=Genre.OLDHEART,
        name="Oldheart",
        attributes=(DEPRAVITY, HOSPITALITY, "Fitness"),
        features=frozenset({Feature.ITEMS, Feature.CORRUPTION, Feature.REVELATIONS}),
        highlight="#3B2230",
        dark_highlight="#C99AB5",
    ),
    Genre.BALL_SEASON: WiDProfile(
        genre=Genre.BALL_SEASON,
        name="Ball Season",
        attributes=("Propriety", "Stoutness", "Yearning"),
        features=frozenset({Feature.ITEMS, Feature.STANDING}),
        highlight="#246F3C",
        dark_highlight="#5CBF7A",
    ),
    Genre.THIS_ISNT_HAPPENING: WiDProfile(
        genre=Genre.THIS_ISNT_HAPPENING,
        name="This Isn't Happening",
        attributes=("Instincts", ENDURANCE, CHARITY),
        features=frozenset({Feature.ITEMS, Feature.RESOURCES, Feature.BARRICADE}),
        recovers=Recovers.RESOURCES,
        highlight="#6E5015",
        dark_highlight="#D2A85A",
    ),
}
