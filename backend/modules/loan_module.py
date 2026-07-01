from dataclasses import dataclass
from typing import List


def calculate_emi(principal: float, annual_rate: float, tenure_years: int) -> float:
    monthly_rate = annual_rate / (12 * 100)
    months = tenure_years * 12
    if months <= 0:
        return 0.0
    if monthly_rate == 0:
        return principal / months
    return principal * monthly_rate * ((1 + monthly_rate) ** months) / (((1 + monthly_rate) ** months) - 1)


@dataclass
class LoanInput:
    annual_income: float
    loan_required: float
    cibil_score: int
    tenure_years: int


@dataclass
class LoanResult:
    eligibility: str
    emi: float
    interest_rate: float
    reasons: List[str]


class LoanAdvisoryModule:
    """
    Module 2: Checks whether applicant is eligible for loan.
    """

    def evaluate(self, payload: LoanInput) -> LoanResult:
        reasons: List[str] = []
        monthly_income = payload.annual_income / 12 if payload.annual_income > 0 else 0

        if payload.cibil_score >= 780:
            rate = 7.4
        elif payload.cibil_score >= 700:
            rate = 8.1
        elif payload.cibil_score >= 650:
            rate = 9.4
        else:
            rate = 11.5

        emi = calculate_emi(payload.loan_required, rate, payload.tenure_years)
        emi_ratio = (emi / monthly_income) if monthly_income > 0 else 1.0

        cibil_ok = payload.cibil_score >= 700
        emi_ok = emi_ratio <= 0.5

        if cibil_ok:
            reasons.append("CIBIL score meets minimum threshold.")
        else:
            reasons.append("CIBIL score is below minimum threshold.")

        if emi_ok:
            reasons.append("EMI is affordable against income.")
        else:
            reasons.append("EMI is not affordable against income.")

        if cibil_ok and emi_ok:
            eligibility = "Eligible"
        elif payload.cibil_score >= 650 and emi_ratio <= 0.6:
            eligibility = "Conditional"
            reasons.append("Applicant may qualify with stricter review.")
        else:
            eligibility = "Not Eligible"

        return LoanResult(eligibility=eligibility, emi=emi, interest_rate=rate, reasons=reasons)
