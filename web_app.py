from flask import Flask, jsonify, render_template, request

from backend.database import init_db, save_evaluation
from backend.modules.document_ai import analyze_indian_property_documents
from backend.modules.final_module import FinalModule
from backend.modules.legal_module import LegalInput, LegalModule, LegalResult
from backend.modules.loan_module import LoanAdvisoryModule, LoanInput

app = Flask(__name__)
init_db()


@app.get("/")
def index():
    return render_template("home.html")


@app.post("/api/module1")
def module1_evaluate():
    applicant_name = str(request.form.get("applicant_name", "")).strip()
    property_id = str(request.form.get("property_id", "")).strip()
    files = request.files.getlist("documents")
    uploaded_documents = [file.filename for file in files if file and file.filename]

    file_payloads = []
    for file in files:
        if not file or not file.filename:
            continue
        file_payloads.append({"filename": file.filename, "content": file.read()})

    ai_result = analyze_indian_property_documents(
        file_payloads=file_payloads, applicant_name=applicant_name, property_id=property_id
    )

    legal_input = LegalInput(
        uploaded_documents=uploaded_documents,
        government_verified=ai_result.government_verified,
        rera_verified=ai_result.rera_verified,
        ocr_confidence=ai_result.ocr_confidence,
        nlp_risk_score=ai_result.nlp_risk_score,
        extracted_name_match=ai_result.extracted_name_match,
        extracted_property_match=ai_result.extracted_property_match,
        stamp_symbol_detected=ai_result.stamp_symbol_detected,
        tampering_detected=ai_result.tampering_detected,
    )
    legal_result = LegalModule().evaluate(legal_input)
    warning_message = ""
    if not ai_result.stamp_symbol_detected:
        warning_message = "Warning: Document rejected. Required stamp symbol/emblem was not detected."
    elif legal_result.level == "Avoid":
        warning_message = "Warning: Document appears suspicious/fake. Do not proceed without manual legal verification."
    elif legal_result.level == "Risk":
        warning_message = "Warning: Document has risk indicators. Please verify with a legal expert before proceeding."
    elif not ai_result.ocr_available:
        warning_message = "Warning: OCR extraction unavailable. Result is based on limited checks."

    return jsonify(
        {
            "context": {
                "applicant_name": applicant_name,
                "property_id": property_id,
            },
            "legal": {
                "document_status": legal_result.document_status,
                "level": legal_result.level,
                "ai_score": legal_result.ai_score,
                "reasons": legal_result.reasons,
                "ai_signals": ai_result.signals,
                "ocr_available": ai_result.ocr_available,
                "stamp_symbol_detected": ai_result.stamp_symbol_detected,
                "warning_message": warning_message,
            },
            "can_proceed_module2": legal_result.level == "Safe",
        }
    )


@app.post("/api/module2")
def module2_evaluate():
    payload = request.get_json(silent=True) or {}

    applicant_name = str(payload.get("applicant_name", "Unknown")).strip()
    property_id = str(payload.get("property_id", "NA")).strip()
    legal_level = str(payload.get("legal_level", "Risk")).strip()
    legal_document_status = str(payload.get("legal_document_status", "Suspicious")).strip()

    if legal_level != "Safe":
        return jsonify({"error": "Module 1 must be Safe before Module 2 evaluation."}), 400

    annual_income = float(payload.get("annual_income", 0))
    loan_required = float(payload.get("loan_required", 0))
    cibil_score = int(payload.get("cibil_score", 300))
    tenure_years = int(payload.get("tenure_years", 5))

    loan_input = LoanInput(
        annual_income=annual_income,
        loan_required=loan_required,
        cibil_score=cibil_score,
        tenure_years=tenure_years,
    )
    loan_result = LoanAdvisoryModule().evaluate(loan_input)

    legal_result = LegalResult(document_status=legal_document_status, level=legal_level, ai_score=100.0, reasons=[])
    final_result = FinalModule().evaluate(legal_result, loan_result)

    save_evaluation(
        {
            "applicant_name": applicant_name,
            "property_id": property_id,
            "document_status": legal_result.document_status,
            "legal_level": legal_result.level,
            "loan_eligibility": loan_result.eligibility,
            "final_result": final_result.level,
            "annual_income": annual_income,
            "loan_required": loan_required,
            "cibil_score": cibil_score,
        }
    )

    return jsonify(
        {
            "loan": {
                "eligibility": loan_result.eligibility,
                "interest_rate": loan_result.interest_rate,
                "emi": loan_result.emi,
                "reasons": loan_result.reasons,
            },
            "final": {
                "level": final_result.level,
                "explanation": final_result.explanation,
            },
        }
    )


if __name__ == "__main__":
    app.run(debug=True)
