# Content filter word lists (I-06.10)

One file per language. Lines: `<severity> <mode> <term>`; `#` starts a comment.

- severity: `slur` (blocked in invites and messages) or `profanity` (blocked in invites, allowed between contacts)
- mode: `word` (whole word only: avoids "cocktail", "Scunthorpe") or `stem` (start of a word, also after a common
  prefix of that language, e.g. Russian на-/за-/по-; never in the middle of a word)
- terms are matched after the same normalisation as the text (`social.content_filter.normalise`): lower case,
  accents removed (ñ kept), ё → е, look-alike digits/symbols (0→o, 1→i, 3→e, 4→a, 5→s, @→a, $→s), Latin look-alikes
  inside Cyrillic words folded to Cyrillic, runs of 3+ identical letters collapsed to one (doubles stay).

Keep the lists short and unambiguous; every addition needs a clean sample in `test_content_filter.py` that must
still pass. Owner action: native-speaker review of ru and es.
