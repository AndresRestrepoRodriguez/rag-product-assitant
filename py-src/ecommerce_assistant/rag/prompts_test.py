from haystack import Document
from haystack.components.builders import PromptBuilder

from ecommerce_assistant.rag.prompts import USER_PROMPT_TEMPLATE


def make_document(**overrides: object) -> Document:
    defaults = {
        "product_name": "Royal Canin Adult",
        "variant_name": "2kg",
        "brands": "Royal Canin",
        "pet_type": "CATS",
        "price": 14.99,
        "currency": "GBP",
        "discount_label": "",
        "rating_average": 4.5,
        "rating_count": 120,
        "description": "Premium cat food.",
    }
    meta = {**defaults, **overrides}
    return Document(content="Royal Canin Adult 2kg", meta=meta)


def render(documents: list[Document], query: str) -> str:
    builder = PromptBuilder(template=USER_PROMPT_TEMPLATE)
    result = builder.run(documents=documents, query=query)
    return result["prompt"]


def test_renders_product_name_and_price():
    doc = make_document(product_name="Hill's Science Plan", price=16.05, currency="GBP")
    prompt = render([doc], query="cat food")
    assert "Hill's Science Plan" in prompt
    assert "16.05" in prompt
    assert "GBP" in prompt


def test_discount_label_shown_when_present():
    doc = make_document(discount_label="-15%")
    prompt = render([doc], query="cat food")
    assert "-15%" in prompt


def test_discount_label_absent_when_empty():
    doc = make_document(discount_label="")
    prompt = render([doc], query="cat food")
    assert "()" not in prompt


def test_context_xml_tags_present():
    prompt = render([make_document()], query="cat food")
    assert "<context>" in prompt
    assert "</context>" in prompt
    assert "<customer_question>" in prompt
    assert "</customer_question>" in prompt


def test_query_inside_customer_question_block():
    query = "best food for senior cats"
    prompt = render([make_document()], query=query)
    start = prompt.index("<customer_question>")
    end = prompt.index("</customer_question>")
    assert query in prompt[start:end]
