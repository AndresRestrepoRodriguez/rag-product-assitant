import json

from bs4 import BeautifulSoup
from haystack import Document, component


@component
class CatalogJSONConverter:
    """Reads the product catalog JSON and converts records to Haystack Documents.

    Embedded content is assembled from the semantic text fields. HTML is stripped
    from description and stored as plain text in metadata for LLM context.
    """

    @component.output_types(documents=list[Document])
    def run(self, file_path: str) -> dict:
        with open(file_path) as f:
            records = json.load(f)

        documents = []
        for r in records:
            description_clean = BeautifulSoup(
                r.get("description", ""), "html.parser"
            ).get_text(separator=" ", strip=True)

            content = " ".join(
                part
                for part in [
                    r.get("product_name", ""),
                    r.get("variant_name", ""),
                    r.get("summary", ""),
                    r.get("ingredients", ""),
                    r.get("feeding_recommendations", ""),
                ]
                if part.strip()
            )

            documents.append(
                Document(
                    id=f"{r['article_id']}_{r['variant_id']}_{r['site_id']}",
                    content=content,
                    meta={
                        "site_id": r["site_id"],
                        "article_id": r["article_id"],
                        "product_id": r["product_id"],
                        "variant_id": r["variant_id"],
                        "locale": r["locale"],
                        "pet_type": r["pet_type"],
                        "brands": r["brands"],
                        "product_name": r["product_name"],
                        "variant_name": r.get("variant_name", ""),
                        "description": description_clean,
                        "price": r.get("price", 0.0),
                        "currency": r.get("currency", ""),
                        "discount_label": r.get("discount_label", ""),
                        "rating_average": r.get("rating_average", 0.0),
                        "rating_count": r.get("rating_count", 0),
                        "stock_units": r.get("stock_units", 0),
                    },
                )
            )

        return {"documents": documents}
