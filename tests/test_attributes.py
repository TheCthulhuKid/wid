from random import Random

import pytest

from wid.rolls import RollRequest, RollSession


def test_each_rank_goes_to_one_attribute_and_is_fixed_once_set():
    session = RollSession()
    with pytest.raises(ValueError):
        session.configure_attributes((1, 1, 3))
    session.configure_attributes((2, 3, 1))
    result = session.roll(RollRequest(attribute="Composure", attribute_rank=3), rng=Random(1))
    assert result.request.attribute_rank == 3
    with pytest.raises(ValueError):
        session.configure_attributes((1, 2, 3))
