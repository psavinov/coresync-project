"""Content filters (I-06.10): known bad samples are blocked, clean samples pass, per language."""
import datetime as dt

import pytest

from social.content_filter import (FilterResult, check_text, find_bad_words, normalise, record_sent, spam_check,
                                   word_lists)

# Clean texts that a naive substring filter would block (Scunthorpe problem) or that are ordinary invites.
CLEAN = {
    "en": ["Want to keep each other accountable on our health goals?", "I live near Scunthorpe and love cocktails",
           "Class assessment tomorrow, then shiitake soup", "Dickens is my favourite author", "Peacock feathers",
           "Running 5k at 7 am, 3 times a week"],
    "ru": ["Давай поддерживать друг друга в целях по здоровью?", "Подстрахуй меня на тренировке",
           "Колебать уверенность не стоит", "Скипидар и хлебать суп", "Сукно для костюма", "Мудрый совет и учеба",
           "Употреблять меньше сахара", "Психуешь перед экзаменом?"],
    "es": ["¿Nos ayudamos con nuestras metas de salud?", "Un cono de helado, por favor", "La tortillería de la esquina",
           "Es un heredero putativo", "Me encanta la culebra del zoo", "Mi hija estudia mucho"],
}
SLURS = {"en": ["you f@ggot", "N I G G E R"], "ru": ["ты пидор", "жиды"], "es": ["maricón", "sudaca de mierda"]}
PROFANITY = {
    "en": ["what the fuuuck", "this is sh1t", "f.u.c.k off", "motherfucker"],
    "ru": ["иди нахуй", "ну ты сука", "заебал уже", "пиzдец", "охуенно"],
    "es": ["vete a la mierda", "qué coño", "eres un gilipollas", "joder tío", "pendejo"],
}


@pytest.mark.parametrize("lang", ["en", "ru", "es"])
def test_clean_samples_pass(lang):
    for text in CLEAN[lang]:
        assert check_text(text, "invite") == FilterResult(), (text, find_bad_words(text))
        assert check_text(text, "message", first_messages=True) == FilterResult(), text


@pytest.mark.parametrize("lang", ["en", "ru", "es"])
def test_slurs_are_blocked_everywhere(lang):
    for text in SLURS[lang]:
        for kind, first in (("invite", False), ("message", True), ("message", False)):
            result = check_text(text, kind, first_messages=first)
            assert result.blocked and "SLUR" in result.reasons, (text, kind)


@pytest.mark.parametrize("lang", ["en", "ru", "es"])
def test_profanity_is_blocked_in_invites_only(lang):
    for text in PROFANITY[lang]:
        assert check_text(text, "invite").reasons == ("PROFANITY",), (text, find_bad_words(text))
        assert check_text(text, "message").action == "allow", text


@pytest.mark.parametrize("text, finding", [
    ("Write me at ann.smith@example.com", "EMAIL"),
    ("see https://evil.example/login", "LINK"), ("www.example.org", "LINK"), ("t.me/annsmith", "LINK"),
    ("join mysite.ru now", "LINK"), ("call +34 612 345 678", "PHONE"), ("(555) 123-4567", "PHONE"),
    ("find me @ann_smith_88", "CONTACT_HANDLE"),
])
def test_contact_details_blocked_in_invites_warned_in_first_messages(text, finding):
    assert finding in check_text(text, "invite").reasons
    first = check_text(text, "message", first_messages=True)
    if finding == "CONTACT_HANDLE":
        assert first.action == "allow"
    else:
        assert first.action == "warn" and finding in first.reasons
    assert check_text(text, "message").action == "allow"


def test_numbers_that_arent_phones():
    for text in ("I run 5 km in 25 minutes", "Goal for 2026: 12 books", "Meet at 10:30"):
        assert check_text(text, "invite").action == "allow", text


def test_normalisation():
    assert normalise("F U C K") == ["fuck"] and normalise("Ёлка") == ["елка"] and normalise("coño")[0] == "coño"
    assert normalise("суkа") == ["сука"]                                    # Latin k inside a Russian word
    with pytest.raises(ValueError):
        check_text("hi", "email")


def test_lists_load_for_every_language():
    lists = word_lists()
    langs = {lang for _, _, lang in lists["stem"]}
    assert langs == {"en", "ru", "es"} and len(lists["word"]) > 30


def test_same_text_to_many_is_spam(app_ctx, db, mongo_clock):
    now = dt.datetime(2026, 12, 4, 12)
    mongo_clock(now)                      # fingerprints have a TTL: check it against `now`, not the real calendar
    text = "Hey! Want to be accountability partners?"
    for i in range(4):
        assert spam_check(db, "s1", text, f"r{i}", now) == FilterResult()
        record_sent(db, "s1", text, f"r{i}", now)
    assert spam_check(db, "s1", "hey   want to be ACCOUNTABILITY partners", "r9", now).reasons == ("SPAM",)
    assert spam_check(db, "s1", text, "r0", now) == FilterResult()            # same person again isn't "many"
    assert spam_check(db, "s1", "A different message", "r9", now) == FilterResult()
    assert spam_check(db, "s1", text, "r9", now + dt.timedelta(hours=25)) == FilterResult()
    assert spam_check(db, "s2", text, "r9", now) == FilterResult()
    assert "Hey" not in str(db.content_fingerprints.find_one({}))            # hashes only
