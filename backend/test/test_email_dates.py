"""B-037: dates in emails use the email's language for the month name."""
import datetime

import pytest

from util.time_util import format_email_date

WHEN = datetime.datetime(2028, 8, 31, 14, 3)


@pytest.mark.parametrize("lang, date_only, with_time", [
    ("en", "31 Aug 2028", "31 Aug 2028, 14:03 UTC"),
    ("ru", "31 авг. 2028", "31 авг. 2028, 14:03 UTC"),
    ("es", "31 ago 2028", "31 ago 2028, 14:03 UTC"),
    ("de", "31 Aug 2028", "31 Aug 2028, 14:03 UTC"),   # unknown language: English, as before
])
def test_format_email_date(lang, date_only, with_time):
    assert format_email_date(WHEN, lang) == date_only
    assert format_email_date(WHEN, lang, with_time=True) == with_time


def test_day_is_zero_padded_like_before_and_every_month_has_a_name():
    assert format_email_date(datetime.datetime(2026, 1, 5), "en") == "05 Jan 2026"   # strftime("%d %b %Y") did the same
    for lang in ("en", "ru", "es"):
        names = {format_email_date(datetime.datetime(2026, m, 1), lang).split(" ")[1] for m in range(1, 13)}
        assert len(names) == 12
