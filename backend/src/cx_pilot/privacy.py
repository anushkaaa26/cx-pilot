from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine


class PIIRedactor:
    def __init__(self) -> None:
        self._analyzer = AnalyzerEngine()
        self._anonymizer = AnonymizerEngine()

    def redact(self, text: str) -> str:
        results = self._analyzer.analyze(
            text=text,
            entities=[
                "EMAIL_ADDRESS",
                "PHONE_NUMBER",
                "CREDIT_CARD",
                "PERSON",
                "IN_PAN",
                "IN_AADHAAR",
            ],
            language="en",
        )
        if not results:
            return text
        anonymized = self._anonymizer.anonymize(text=text, analyzer_results=results)
        return anonymized.text
