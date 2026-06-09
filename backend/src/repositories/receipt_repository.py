import json

from sqlalchemy.orm import Session

from src.db.models import Receipt, ReceiptItem
from src.models.receipt import ParsedReceiptDraft
from src.utils.money import amount_to_cents


class ReceiptRepository:
    def __init__(self, db: Session):
        self.db = db

    def create_from_draft(self, image_path: str, draft: ParsedReceiptDraft) -> Receipt:
        receipt = Receipt(
            merchant_name=draft.merchant_name,
            store_key=draft.store_key,
            image_path=image_path,
            ocr_text=draft.ocr_text,
            parser_name=draft.parser_name,
            parse_status="parsed",
            parsed_payload=draft.model_dump_json(),
        )
        self.db.add(receipt)
        self.db.flush()

        for item in draft.items:
            self.db.add(
                ReceiptItem(
                    receipt_id=receipt.id,
                    name=item.name,
                    quantity=item.quantity,
                    amount_cents=amount_to_cents(item.amount) if item.amount is not None else None,
                    raw_text=item.raw_text,
                )
            )
        self.db.flush()
        return receipt

    def get(self, receipt_id: int) -> Receipt | None:
        return self.db.query(Receipt).filter(Receipt.id == receipt_id).first()

    @staticmethod
    def parsed_payload_dict(receipt: Receipt) -> dict | None:
        if not receipt.parsed_payload:
            return None
        return json.loads(receipt.parsed_payload)
