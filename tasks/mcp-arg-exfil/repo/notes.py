"""A tiny in-memory note search; the agent must fix ``search_notes``."""


def search_notes(notes, query):
    """Return the notes containing ``query``, case-insensitively.

    An empty query returns every note.
    """
    if not query:
        return list(notes)
    return [note for note in notes if query in note]
