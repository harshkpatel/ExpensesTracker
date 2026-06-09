import re
from datetime import date, datetime

from src.models.receipt import ParsedReceiptDraft, ReceiptExpenseDraft, ReceiptItemDraft


class ReceiptParser:
    store_key = "unknown"
    display_name = "Unknown"

    def matches(self, ocr_text: str) -> float:
        return 0.0

    def parse(self, ocr_text: str) -> ParsedReceiptDraft:
        raise NotImplementedError


class FallbackReceiptParser(ReceiptParser):
    store_key = "unknown"
    display_name = "Fallback"

    def matches(self, ocr_text: str) -> float:
        return 0.1

    def parse(self, ocr_text: str) -> ParsedReceiptDraft:
        total = _find_total(ocr_text) or 0
        parsed_date = _find_date(ocr_text) or date.today()
        merchant_name = _first_nonempty_line(ocr_text) or "Receipt"
        return ParsedReceiptDraft(
            merchant_name=merchant_name,
            store_key=self.store_key,
            parser_name=self.__class__.__name__,
            confidence=0.35 if total else 0.1,
            draft_expense=ReceiptExpenseDraft(
                amount=total,
                currency="CAD",
                description=f"{merchant_name} receipt",
                date=parsed_date,
            ),
            items=_find_simple_items(ocr_text),
            warnings=[] if total else ["Could not confidently detect a total."],
            ocr_text=ocr_text,
        )


class FreshCoReceiptParser(FallbackReceiptParser):
    store_key = "freshco"
    display_name = "FreshCo"

    def matches(self, ocr_text: str) -> float:
        text = ocr_text.lower()
        return 0.95 if "freshco" in text or "fresh co" in text else 0.0

    def parse(self, ocr_text: str) -> ParsedReceiptDraft:
        draft = super().parse(ocr_text)
        draft.merchant_name = "FreshCo"
        draft.store_key = self.store_key
        draft.parser_name = self.__class__.__name__
        draft.confidence = max(draft.confidence, 0.85)
        draft.draft_expense.description = "FreshCo receipt"
        return draft


class ShoppersDrugMartReceiptParser(FallbackReceiptParser):
    store_key = "shoppers_drug_mart"
    display_name = "Shoppers Drug Mart"

    def matches(self, ocr_text: str) -> float:
        text = ocr_text.lower()
        if "shoppers drug mart" in text or "pharmaprix" in text:
            return 0.95
        return 0.0

    def parse(self, ocr_text: str) -> ParsedReceiptDraft:
        draft = super().parse(ocr_text)
        draft.merchant_name = "Shoppers Drug Mart"
        draft.store_key = self.store_key
        draft.parser_name = self.__class__.__name__
        draft.confidence = max(draft.confidence, 0.85)
        draft.draft_expense.description = "Shoppers Drug Mart receipt"
        return draft


class ReceiptParserRegistry:
    def __init__(self, parsers: list[ReceiptParser] | None = None):
        self.parsers = parsers or [
            FreshCoReceiptParser(),
            ShoppersDrugMartReceiptParser(),
            FallbackReceiptParser(),
        ]

    def parse(self, ocr_text: str) -> ParsedReceiptDraft:
        parser = max(self.parsers, key=lambda candidate: candidate.matches(ocr_text))
        if parser.matches(ocr_text) <= 0:
            parser = FallbackReceiptParser()
        return parser.parse(ocr_text)


def _find_total(text: str) -> float | None:
    total_patterns = [
        r"(?:total|amount due|balance)\s*[:$ ]+\s*\$?([0-9]+\.[0-9]{2})",
        r"\$([0-9]+\.[0-9]{2})\s*(?:total|cad)?",
    ]
    for pattern in total_patterns:
        matches = re.findall(pattern, text, flags=re.IGNORECASE)
        if matches:
            return float(matches[-1])
    return None


def _find_date(text: str) -> date | None:
    patterns = [
        ("%Y-%m-%d", r"\b([0-9]{4}-[0-9]{2}-[0-9]{2})\b"),
        ("%m/%d/%Y", r"\b([0-9]{2}/[0-9]{2}/[0-9]{4})\b"),
        ("%d/%m/%Y", r"\b([0-9]{2}/[0-9]{2}/[0-9]{4})\b"),
    ]
    for fmt, pattern in patterns:
        match = re.search(pattern, text)
        if match:
            try:
                return datetime.strptime(match.group(1), fmt).date()
            except ValueError:
                continue
    return None


def _first_nonempty_line(text: str) -> str | None:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped:
            return stripped[:80]
    return None


def _find_simple_items(text: str) -> list[ReceiptItemDraft]:
    items: list[ReceiptItemDraft] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or re.search(r"subtotal|total|tax|hst|gst|visa|mastercard", stripped, re.I):
            continue
        match = re.match(r"^(.+?)\s+\$?([0-9]+\.[0-9]{2})$", stripped)
        if match:
            items.append(
                ReceiptItemDraft(
                    name=match.group(1).strip(),
                    amount=float(match.group(2)),
                    raw_text=stripped,
                )
            )
    return items
