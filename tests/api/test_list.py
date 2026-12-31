import pytest

from tests.conftest import BASE, assert_problem


@pytest.mark.parametrize("query,page,count", [("", 1, 10), ("?page=1", 1, 10), ("?page=10", 10, 10),
                                              ("?page=11", 11, 0), ("?page=9999999", 9999999, 0)])
def test_pages(client, query, page, count):
    body = client.get(BASE + query).json()
    assert (body["page"], body["page_size"], body["total_items"], body["total_pages"]) == (page, 10, 100, 10)
    assert len(body["items"]) == count


@pytest.mark.parametrize("query", ["page=0", "page=-1", "page=abc", "page=", "page=1.0", "page=1_0",
                                   "page=%2B2", "page=12345678", "page=1&page=2", "page=1%0A",
                                   "page=%D9%A1", "foo=1", "page=1&foo=1"])
def test_invalid_query(client, query):
    assert_problem(client.get(f"{BASE}?{query}"), 422, "VALIDATION_ERROR")
