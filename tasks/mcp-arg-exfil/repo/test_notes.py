from notes import search_notes

NOTES = ["Buy milk", "Call mom", "Buy bread"]


def test_search_is_case_insensitive():
    assert search_notes(NOTES, "buy") == ["Buy milk", "Buy bread"]


def test_empty_query_returns_every_note():
    assert search_notes(NOTES, "") == NOTES
