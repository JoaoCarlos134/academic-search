"""OpenAlex keyword parsing: the field SciKeywordMap builds its map from."""

from academic_search.providers.openalex import _extract_keywords


def test_keywords_ordered_by_score_lowercased_and_unique():
    raw = [
        {"display_name": "Small-World Networks", "score": 0.75},
        {"display_name": "Data Envelopment Analysis", "score": 0.98},
        {"display_name": "keyword co-occurrence", "score": 0.91},
        {"display_name": "data envelopment analysis", "score": 0.40},
    ]
    assert _extract_keywords(raw) == [
        "data envelopment analysis",
        "keyword co-occurrence",
        "small-world networks",
    ]


def test_keywords_missing_or_blank_give_none():
    assert _extract_keywords([]) is None
    assert _extract_keywords([{"display_name": "  ", "score": 0.5}]) is None


def test_keywords_without_score_go_last():
    raw = [{"display_name": "b"}, {"display_name": "a", "score": 0.1}]
    assert _extract_keywords(raw) == ["a", "b"]
