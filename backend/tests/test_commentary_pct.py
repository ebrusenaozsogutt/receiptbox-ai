"""DECISIONS P-122: the change in percent is only told when it means something."""

import pytest

from app.services.commentary import shown_pct


@pytest.mark.parametrize(
    ("pct", "previous_minor", "expected"),
    [
        (132.9, 152_000, 132.9),
        (-40.0, 152_000, -40.0),
        (200.0, 10_000, 200.0),
        (8117.2, 30_000, None),  # owner report 2026-12-13: +%8117 against 300 TL
        (200.1, 152_000, None),  # more than three times as much
        (50.0, 9_999, None),  # the previous period is under 100 TL
        (None, 152_000, None),
    ],
)
def test_the_percentage_is_kept_only_when_it_means_something(
    pct: float | None, previous_minor: int, expected: float | None
) -> None:
    assert shown_pct(pct, previous_minor) == expected
