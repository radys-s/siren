from src.reporting import summarize


def test_summarize_counts_rows_per_key():
    rows = [{"team": "red"}, {"team": "blue"}, {"team": "red"}]
    assert summarize(rows, "team") == {"red": 2, "blue": 1}
