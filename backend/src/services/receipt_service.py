import json
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from PIL import Image
from sqlalchemy.orm import Session

from src.core.config import get_settings
from src.models.expense import ExpenseCreate
from src.models.receipt import ReceiptExpenseCreate, ReceiptParseResponse, Receipt
from src.repositories.receipt_repository import ReceiptRepository
from src.services.expense_service import ExpenseService
from src.services.receipt_parsers import ReceiptParserRegistry


class ReceiptStorage:
    def __init__(self, storage_dir: Path, max_upload_mb: int):
        self.storage_dir = storage_dir
        self.max_bytes = max_upload_mb * 1024 * 1024
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    async def save(self, file: UploadFile) -> tuple[Path, bytes]:
        content = await file.read()
        if len(content) > self.max_bytes:
            raise ValueError("Receipt image is too large")
        if not file.content_type or not file.content_type.startswith("image/"):
            raise ValueError("File must be an image")

        extension = Path(file.filename or "receipt.jpg").suffix.lower() or ".jpg"
        path = self.storage_dir / f"{uuid4().hex}{extension}"
        path.write_bytes(content)
        return path, content


class ReceiptOcrService:
    def extract_text(self, image_path: Path) -> str:
        try:
            import pytesseract

            return pytesseract.image_to_string(Image.open(image_path))
        except Exception:
            return ""


class ReceiptService:
    def __init__(
        self,
        db: Session,
        parser_registry: ReceiptParserRegistry | None = None,
        ocr_service: ReceiptOcrService | None = None,
    ):
        self.db = db
        settings = get_settings()
        self.storage = ReceiptStorage(settings.receipt_storage_path, settings.max_receipt_upload_mb)
        self.ocr_service = ocr_service or ReceiptOcrService()
        self.parser_registry = parser_registry or ReceiptParserRegistry()
        self.receipts = ReceiptRepository(db)

    async def parse_receipt(self, file: UploadFile) -> ReceiptParseResponse:
        image_path, _ = await self.storage.save(file)
        ocr_text = self.ocr_service.extract_text(image_path)
        draft = self.parser_registry.parse(ocr_text)
        receipt = self.receipts.create_from_draft(str(image_path), draft)
        self.db.commit()
        self.db.refresh(receipt)
        return ReceiptParseResponse(
            receipt_id=receipt.id,
            merchant_name=draft.merchant_name,
            store_key=draft.store_key,
            parser_name=draft.parser_name,
            confidence=draft.confidence,
            draft_expense=draft.draft_expense,
            items=draft.items,
            warnings=draft.warnings,
        )

    def get_receipt(self, receipt_id: int) -> Receipt | None:
        receipt = self.receipts.get(receipt_id)
        if not receipt:
            return None
        payload = self.receipts.parsed_payload_dict(receipt)
        return Receipt(
            id=receipt.id,
            merchant_name=receipt.merchant_name,
            store_key=receipt.store_key,
            image_path=receipt.image_path,
            parser_name=receipt.parser_name,
            parse_status=receipt.parse_status,
            parsed_payload=payload,
        )

    def create_expense_from_receipt(self, receipt_id: int, draft: ReceiptExpenseCreate):
        receipt = self.receipts.get(receipt_id)
        if not receipt:
            return None

        return ExpenseService(self.db).create_expense(
            ExpenseCreate(
                amount=draft.amount,
                currency=draft.currency,
                description=draft.description,
                date=draft.date,
                category_id=draft.category_id,
                receipt_id=receipt.id,
            )
        )
