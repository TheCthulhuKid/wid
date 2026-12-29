from unittest.mock import patch

import pytest

from wid import selftest


@pytest.mark.ui
def test_a_failing_check_is_reported():
    async def broken(app, pilot, folder):
        selftest.require(False, "boom")

    with patch.object(selftest, "SUITES", ((selftest.RollerApp, (("broken", broken),)),)):
        assert selftest.run_self_test() == 1
