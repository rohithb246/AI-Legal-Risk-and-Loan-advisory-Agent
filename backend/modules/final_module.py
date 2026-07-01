from dataclasses import dataclass

from .legal_module import LegalResult
from .loan_module import LoanResult


@dataclass
class FinalResult:
    level: str
    explanation: str


class FinalModule:
    """
    Module 3: Combines legal + loan outcomes to final Safe/Risk/Avoid.
    """

    def evaluate(self, legal: LegalResult, loan: LoanResult) -> FinalResult:
        if legal.level == "Avoid":
            return FinalResult(level="Avoid", explanation="Document appears fake or heavily tampered.")

        if legal.level == "Safe" and loan.eligibility == "Eligible":
            return FinalResult(level="Safe", explanation="Document is real and loan profile is eligible.")

        if legal.level == "Risk" or loan.eligibility == "Conditional":
            return FinalResult(level="Risk", explanation="Application needs manual verification before approval.")

        if loan.eligibility == "Not Eligible":
            return FinalResult(level="Avoid", explanation="Financial profile does not meet loan criteria.")

        return FinalResult(level="Risk", explanation="Borderline result; send for secondary review.")
