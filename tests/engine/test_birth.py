"""Clock time to exact moment. Expected values are worked by hand from the recorded clock changes."""

from datetime import date, datetime, time

import pytest
from medhodya_engine.birth import BirthInput, InvalidBirth, resolve


def born(day: str, at: str | None, zone: str = "Asia/Kolkata", **more) -> BirthInput:
    clock = time.fromisoformat(at) if at else None
    accuracy = more.pop("accuracy", "exact" if at else "unknown")
    return BirthInput(date.fromisoformat(day), 19.0, 73.0, zone, clock, accuracy, **more)


@pytest.mark.parametrize(
    ("day", "at", "zone", "utc"),
    [
        ("1890-01-15", "12:00", "Asia/Kolkata", "1890-01-15 06:38:50"),  # Madras time, +5:21:10
        ("1930-01-15", "12:00", "Asia/Kolkata", "1930-01-15 06:30:00"),  # +5:30
        ("1941-12-01", "12:00", "Asia/Kolkata", "1941-12-01 05:30:00"),  # war time, +6:30
        ("1942-06-15", "12:00", "Asia/Kolkata", "1942-06-15 06:30:00"),  # +5:30 between the two war periods
        ("1944-06-15", "12:00", "Asia/Kolkata", "1944-06-15 05:30:00"),  # war time again
        ("1947-08-15", "00:00", "Asia/Kolkata", "1947-08-14 18:30:00"),  # the date changes
        ("1990-05-17", "05:00", "Asia/Kolkata", "1990-05-16 23:30:00"),
        ("1990-07-01", "12:00", "Europe/London", "1990-07-01 11:00:00"),  # summer time
        ("1990-01-01", "12:00", "America/New_York", "1990-01-01 17:00:00"),
        ("1990-01-01", "12:00", "Asia/Kathmandu", "1990-01-01 06:15:00"),
    ],
)
def test_hand_worked_times(day, at, zone, utc):
    moment = resolve(born(day, at, zone))
    assert moment.utc == moment.earliest == moment.latest == datetime.fromisoformat(utc)


def test_old_indian_births_ask_for_a_check():
    assert "historical_offset_check" in resolve(born("1950-01-01", "12:00")).warnings
    assert resolve(born("1956-01-01", "12:00")).warnings == ()


def test_documented_override():
    moment = resolve(born("1930-01-15", "12:00", utc_offset_override_minutes=291))  # Bombay time, +4:51
    assert moment.utc == datetime(1930, 1, 15, 7, 9) and moment.warnings == ()


def test_time_the_clock_skipped():
    for day, at, zone in [("1942-09-01", "00:30", "Asia/Kolkata"), ("2020-03-29", "01:30", "Europe/London")]:
        with pytest.raises(InvalidBirth) as caught:
            resolve(born(day, at, zone))
        assert caught.value.code == "time_skipped"


def test_time_the_clock_showed_twice():
    unsaid, first, second = (
        resolve(born("2020-10-25", "01:30", "Europe/London", fold=f)) for f in (None, 0, 1)
    )
    assert unsaid.warnings == ("time_happened_twice",) and first.warnings == second.warnings == ()
    assert unsaid.utc == first.utc == datetime(2020, 10, 25, 0, 30)
    assert second.utc == datetime(2020, 10, 25, 1, 30)


def test_spans():
    about = resolve(born("1990-05-17", "06:30", accuracy="approximate", uncertainty_minutes=20))
    assert (about.earliest, about.latest) == (datetime(1990, 5, 17, 0, 40), datetime(1990, 5, 17, 1, 20))
    unknown = resolve(born("1990-05-17", None))
    assert (unknown.earliest, unknown.latest) == (
        datetime(1990, 5, 16, 18, 30),
        datetime(1990, 5, 17, 18, 30),
    )
    short_day = resolve(born("2020-03-29", None, "Europe/London"))
    assert (short_day.latest - short_day.earliest).total_seconds() == 23 * 3600


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"birth_date": date(1799, 1, 1)}, "date_out_of_range"),
        ({"latitude": 91.0}, "place_invalid"),
        ({"longitude": float("nan")}, "place_invalid"),
        ({"latitude": 69.6}, "polar_latitude"),
        ({"timezone": "Asia/Nowhere"}, "timezone_unknown"),
        ({"timezone": "../../pyproject"}, "timezone_unknown"),
        ({"timezone": "Asia"}, "timezone_unknown"),
        ({"timezone": "tzdata.zi"}, "timezone_unknown"),
        ({"local_time": None}, "birth_time_required"),
        ({"accuracy": "unknown"}, "birth_time_required"),
        ({"accuracy": "approximate"}, "uncertainty_required"),
        ({"accuracy": "approximate", "uncertainty_minutes": 0}, "uncertainty_invalid"),
        ({"utc_offset_override_minutes": 901}, "offset_invalid"),
    ],
)
def test_impossible_details_are_refused(change, code):
    good = {"birth_date": date(1990, 1, 1), "latitude": 19.0, "longitude": 73.0, "timezone": "Asia/Kolkata",
            "local_time": time(12), "accuracy": "exact"}  # fmt: skip
    with pytest.raises(InvalidBirth) as caught:
        BirthInput(**{**good, **change})
    assert caught.value.code == code
