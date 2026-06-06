import json

import pytest

from ecommerce_assistant.ingestion.converter import CatalogJSONConverter


def make_record(**overrides: object) -> dict:
    defaults: dict = {
        "article_id": 1001,
        "product_id": 2001,
        "variant_id": "3001.1",
        "site_id": 3,
        "locale": "en-GB",
        "pet_type": "DOGS",
        "brands": "Royal Canin",
        "product_name": "Royal Canin Adult",
        "variant_name": "2kg",
        "summary": "Complete dry food for adult dogs.",
        "description": "<p>Premium nutrition.</p>",
        "ingredients": "Chicken, rice, vitamins.",
        "feeding_recommendations": "Feed 100g per 10kg body weight.",
        "price": 14.99,
        "currency": "GBP",
        "discount_label": "-10%",
        "rating_average": 4.5,
        "rating_count": 120,
        "stock_units": 50,
    }
    return {**defaults, **overrides}


@pytest.fixture
def converter() -> CatalogJSONConverter:
    return CatalogJSONConverter()


def write_catalog(tmp_path, records: list[dict]) -> str:
    path = tmp_path / "catalog.json"
    path.write_text(json.dumps(records))
    return str(path)


def test_document_id_is_stable(converter: CatalogJSONConverter, tmp_path):
    record = make_record()
    path = write_catalog(tmp_path, [record])
    result = converter.run(file_path=path)
    doc = result["documents"][0]
    assert doc.id == f"{record['article_id']}_{record['variant_id']}_{record['site_id']}"


def test_content_assembles_semantic_fields(converter: CatalogJSONConverter, tmp_path):
    record = make_record()
    path = write_catalog(tmp_path, [record])
    result = converter.run(file_path=path)
    doc = result["documents"][0]
    assert record["product_name"] in doc.content
    assert record["variant_name"] in doc.content
    assert record["summary"] in doc.content
    assert record["ingredients"] in doc.content
    assert record["feeding_recommendations"] in doc.content


def test_html_stripped_from_description(converter: CatalogJSONConverter, tmp_path):
    record = make_record(description="<p>Fresh <b>meat</b> recipe.</p>")
    path = write_catalog(tmp_path, [record])
    result = converter.run(file_path=path)
    doc = result["documents"][0]
    assert doc.meta["description"] == "Fresh meat recipe."
    assert "<p>" not in doc.meta["description"]
    assert "<p>" not in (doc.content or "")


def test_missing_optional_fields_use_defaults(converter: CatalogJSONConverter, tmp_path):
    record = make_record()
    del record["ingredients"]
    del record["feeding_recommendations"]
    del record["discount_label"]
    path = write_catalog(tmp_path, [record])
    result = converter.run(file_path=path)
    doc = result["documents"][0]
    assert doc.meta["discount_label"] == ""
    assert doc.content is not None


def test_duplicate_records_produce_same_id(converter: CatalogJSONConverter, tmp_path):
    record = make_record()
    path = write_catalog(tmp_path, [record, record])
    result = converter.run(file_path=path)
    ids = [doc.id for doc in result["documents"]]
    assert ids[0] == ids[1]
