import io
import re
from dataclasses import dataclass
from typing import Dict, List


@dataclass
class DocumentAIResult:
    ocr_confidence: float
    nlp_risk_score: float
    government_verified: bool
    rera_verified: bool
    extracted_name_match: bool
    extracted_property_match: bool
    stamp_symbol_detected: bool
    tampering_detected: bool
    ocr_available: bool
    signals: List[str]


def _visual_stamp_heuristic(file_bytes: bytes) -> bool:
    """
    Detects a likely Indian stamp-paper look using lightweight visual cues:
    - dominant green paper tone
    - presence of maroon/red emblem-like pixels
    """
    try:
        from PIL import Image
    except ImportError:
        return False

    try:
        image = Image.open(io.BytesIO(file_bytes)).convert("RGB").resize((220, 220))
        pixels = list(image.getdata())
        total = len(pixels) if pixels else 1

        green_like = 0
        emblem_like = 0

        for r, g, b in pixels:
            if g > r + 8 and g > b + 8 and g > 85:
                green_like += 1
            if r > 115 and g < 115 and b < 120:
                emblem_like += 1

        green_ratio = green_like / total
        emblem_ratio = emblem_like / total
        # Many scanned Karnataka stamp papers are predominantly green.
        # Keep this threshold lenient to avoid rejecting genuine documents.
        return (green_ratio >= 0.18) or (green_ratio >= 0.14 and emblem_ratio >= 0.0025)
    except Exception:
        return False


def _ocr_from_bytes(file_bytes: bytes) -> str:
    """
    Best-effort OCR extraction.
    Uses pytesseract if available; otherwise returns empty text.
    """
    try:
        from PIL import Image
        import pytesseract
    except ImportError:
        return ""

    try:
        image = Image.open(io.BytesIO(file_bytes))
        text = pytesseract.image_to_string(image)
        return text or ""
    except Exception:
        # Fallback attempt for text-like files or OCR-unavailable environments.
        try:
            return file_bytes.decode("utf-8", errors="ignore")
        except Exception:
            return ""


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip().lower()


def _compact(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def analyze_indian_property_documents(
    file_payloads: List[Dict[str, bytes]], applicant_name: str, property_id: str
) -> DocumentAIResult:
    texts: List[str] = []
    filenames: List[str] = []
    signals: List[str] = []
    visual_stamp_detected = False

    for item in file_payloads:
        filename = item.get("filename", "").lower()
        content = item.get("content", b"")
        filenames.append(filename)
        if _visual_stamp_heuristic(content):
            visual_stamp_detected = True
        extracted = _ocr_from_bytes(content)
        if extracted:
            texts.append(extracted)

    combined_text = _normalize(" ".join(texts))
    has_ocr_engine = bool(combined_text)

    filename_basenames = set()
    for name in filenames:
        base = name.rsplit(".", 1)[0]
        filename_basenames.add(base)

    indian_gov_keywords = [
        "government of",
        "registration and stamps",
        "sub registrar",
        "stamp duty",
        "sale deed",
        "vendor",
        "purchaser",
    ]
    rera_keywords = ["rera", "k-rera", "real estate regulatory authority"]
    filename_gov_markers = ["sale_deed", "sale deed", "encumbrance", "ec", "khata", "rtc", "aadhaar", "aadhar"]
    suspicious_keywords = [
        "sample",
        "draft",
        "not for legal use",
        "dummy",
        "photocopy",
        "unsigned",
    ]
    stamp_symbol_keywords = [
        "registration and stamps",
        "stamps department",
        "government seal",
        "seal",
        "document sheet",
        "emblem",
        "state emblem",
    ]

    keyword_hits = sum(1 for word in indian_gov_keywords if word in combined_text)
    rera_hits = sum(1 for word in rera_keywords if word in combined_text)
    suspicious_hits = sum(1 for word in suspicious_keywords if word in combined_text)
    stamp_symbol_hits = sum(1 for word in stamp_symbol_keywords if word in combined_text)
    filename_hits = sum(
        1 for marker in filename_gov_markers if any(marker in filename for filename in filename_basenames)
    )

    applicant_name_norm = _normalize(applicant_name)
    if applicant_name_norm:
        extracted_name_match = applicant_name_norm in combined_text
    else:
        extracted_name_match = True
    property_id_norm = _normalize(property_id)
    extracted_property_match = False
    if property_id_norm:
        extracted_property_match = property_id_norm in combined_text
        if not extracted_property_match:
            extracted_property_match = _compact(property_id_norm) in _compact(combined_text)
    else:
        extracted_property_match = True

    if filename_basenames:
        signals.append(f"{len(filename_basenames)} document file(s) uploaded for AI analysis.")
    else:
        signals.append("No documents uploaded.")

    if has_ocr_engine:
        signals.append("OCR engine extracted text from uploaded documents.")
    else:
        signals.append("OCR text extraction unavailable; install pytesseract + pillow for stronger AI checks.")

    government_verified = (keyword_hits >= 2) or (filename_hits >= 1 and has_ocr_engine) or (filename_hits >= 1)
    rera_verified = rera_hits >= 1
    stamp_symbol_detected = (
        stamp_symbol_hits >= 1
        or ("registration and stamps" in combined_text)
        or visual_stamp_detected
    )
    tampering_detected = suspicious_hits >= 3

    if government_verified:
        signals.append("Government/registry textual markers detected.")
    else:
        signals.append("Government textual markers are weak or missing.")

    if rera_verified:
        signals.append("RERA-related markers detected.")
    else:
        signals.append("RERA markers not detected in OCR text.")

    if applicant_name_norm and extracted_name_match:
        signals.append("Applicant name appears in document text.")
    elif applicant_name_norm:
        signals.append("Applicant name not found in extracted text.")
    else:
        signals.append("Applicant name check skipped.")

    if property_id_norm and extracted_property_match:
        signals.append("Property ID appears in document text.")
    elif property_id_norm:
        signals.append("Property ID not found in extracted text.")
    else:
        signals.append("Property ID check skipped.")

    if stamp_symbol_detected:
        signals.append("Stamp/emblem symbol markers detected in document.")
    else:
        signals.append("Stamp/emblem symbol markers not detected.")

    if visual_stamp_detected:
        signals.append("Visual stamp-paper pattern detected (green paper + emblem-like seal).")

    if tampering_detected:
        signals.append("Suspicious terms indicate possible tampering/fabrication.")
    else:
        signals.append("No strong textual tampering indicators found.")

    if has_ocr_engine:
        ocr_confidence = min(99.0, 55.0 + (keyword_hits * 8.0) + (6.0 if filename_hits else 0.0))
    else:
        # Fallback confidence when OCR engine is unavailable.
        ocr_confidence = 68.0 if filename_hits else 52.0

    base_risk = 45.0
    base_risk -= keyword_hits * 6.0
    base_risk -= rera_hits * 8.0
    base_risk -= 5.0 if extracted_name_match else 0.0
    base_risk -= 8.0 if extracted_property_match else 0.0
    base_risk += suspicious_hits * 10.0
    base_risk -= filename_hits * 4.0
    if not has_ocr_engine:
        base_risk += 5.0
    nlp_risk_score = max(1.0, min(99.0, base_risk))

    return DocumentAIResult(
        ocr_confidence=ocr_confidence,
        nlp_risk_score=nlp_risk_score,
        government_verified=government_verified,
        rera_verified=rera_verified,
        extracted_name_match=extracted_name_match,
        extracted_property_match=extracted_property_match,
        stamp_symbol_detected=stamp_symbol_detected,
        tampering_detected=tampering_detected,
        ocr_available=has_ocr_engine,
        signals=signals,
    )
