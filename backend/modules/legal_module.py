from dataclasses import dataclass
from typing import List


@dataclass
class LegalInput:
    uploaded_documents: List[str]
    government_verified: bool
    rera_verified: bool
    ocr_confidence: float
    nlp_risk_score: float
    extracted_name_match: bool
    extracted_property_match: bool
    stamp_symbol_detected: bool
    tampering_detected: bool


@dataclass
class LegalResult:
    document_status: str
    level: str
    ai_score: float
    reasons: List[str]


class LegalModule:
    """
    Module 1: Verifies whether the document appears real or fake
    using OCR and NLP-style signals.
    """

    def evaluate(self, payload: LegalInput) -> LegalResult:
        reasons: List[str] = []
        provided_docs = []
        for item in payload.uploaded_documents:
            name = item.strip().lower()
            if not name:
                continue
            provided_docs.append(name)

        documents_ok = len(provided_docs) >= 1
        tampering_ok = not payload.tampering_detected

        if documents_ok:
            reasons.append(f"{len(provided_docs)} document(s) uploaded for AI validation.")
        else:
            reasons.append("No documents uploaded for AI validation.")

        if payload.government_verified:
            reasons.append("Government registry validation is successful.")
        else:
            reasons.append("Government registry validation failed.")

        if payload.rera_verified:
            reasons.append("RERA validation is successful.")
        else:
            reasons.append("RERA marker not detected (optional for many resale deeds).")

        if payload.ocr_confidence >= 70:
            reasons.append(f"OCR confidence is strong ({payload.ocr_confidence:.1f}%).")
        elif payload.ocr_confidence >= 55:
            reasons.append(f"OCR confidence is moderate ({payload.ocr_confidence:.1f}%).")
        else:
            reasons.append(f"OCR confidence is low ({payload.ocr_confidence:.1f}%).")

        if payload.nlp_risk_score <= 35:
            reasons.append(f"NLP clause risk is low ({payload.nlp_risk_score:.1f}/100).")
        elif payload.nlp_risk_score <= 55:
            reasons.append(f"NLP clause risk is moderate ({payload.nlp_risk_score:.1f}/100).")
        else:
            reasons.append(f"NLP clause risk is high ({payload.nlp_risk_score:.1f}/100).")

        if payload.extracted_name_match:
            reasons.append("OCR-extracted name matches applicant name.")
        else:
            reasons.append("Applicant name not clearly found in OCR text (can happen in low-quality scans).")

        if payload.extracted_property_match:
            reasons.append("Property ID matches document text.")
        else:
            reasons.append("Property ID not clearly found in document text.")

        if payload.stamp_symbol_detected:
            reasons.append("Stamp symbol/emblem markers detected.")
        else:
            reasons.append("Stamp symbol/emblem markers missing.")

        if not tampering_ok:
            reasons.append("Tampering signs detected in document.")
        else:
            reasons.append("No tampering signs detected.")

        # User rule: government stamp presence is the primary authenticity gate.
        if not payload.stamp_symbol_detected:
            reasons.append("Government stamp/emblem not detected. Document rejected.")
            return LegalResult(document_status="Fake", level="Avoid", ai_score=10.0, reasons=reasons)

        score = 0.0
        if documents_ok:
            score += 18
        if payload.government_verified:
            score += 22
        if payload.ocr_confidence >= 70:
            score += 16
        elif payload.ocr_confidence >= 55:
            score += 8
        if payload.nlp_risk_score <= 35:
            score += 18
        elif payload.nlp_risk_score <= 55:
            score += 10
        if payload.extracted_name_match:
            score += 10
        if payload.extracted_property_match:
            score += 16
        if payload.stamp_symbol_detected:
            score += 18
        else:
            score -= 35
        if tampering_ok:
            score += 12
        else:
            score -= 20
        if payload.rera_verified:
            score += 4

        ai_score = max(1.0, min(100.0, round(score, 1)))
        hard_fake = (not tampering_ok) and (payload.ocr_confidence < 55) and (payload.nlp_risk_score > 65)

        if hard_fake or ai_score < 35:
            return LegalResult(document_status="Fake", level="Avoid", ai_score=ai_score, reasons=reasons)
        if ai_score >= 50:
            return LegalResult(document_status="Real", level="Safe", ai_score=ai_score, reasons=reasons)
        return LegalResult(document_status="Suspicious", level="Risk", ai_score=ai_score, reasons=reasons)
