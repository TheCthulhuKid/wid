from wid.history import ROLL_ACTION, HistoryEntry, Statistics, count_statistics
from wid.rolls import DieResult, RollRequest, RollResult


def rolled(faces, **options) -> RollResult:
    return RollResult(request=RollRequest(**options), dice=tuple(DieResult(raw=face) for face in faces))


def test_statistics_count_each_new_test_once():
    first = rolled((6, 5, 3, 1), expertise=True)
    kept = rolled((6, 6, 6, 6), expertise=True)
    entries = [
        HistoryEntry(action=ROLL_ACTION, result=first),
        HistoryEntry(action="Reroll dice 3, 4", result=kept),
        HistoryEntry(action="Item", result=kept, charged=False),
        HistoryEntry(notice="Switched kit"),
        HistoryEntry(action=ROLL_ACTION, result=rolled((6, 5, 4, 2, 1), assisted=True)),
    ]
    assert count_statistics(entries) == Statistics(
        tests=2, dice=9, hits=5, misses=2, fumbles=2, pools={4: 1, 5: 1}
    )
