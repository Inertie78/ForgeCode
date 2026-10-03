# agents/autonomous/refactor_detector.py

class RefactorDetector:
    KEYWORDS = ["architecture", "refactor", "restructurer", "modulariser"]

    def detect(self, user_input: str) -> bool:
        text = user_input.lower()
        return any(k in text for k in self.KEYWORDS)
