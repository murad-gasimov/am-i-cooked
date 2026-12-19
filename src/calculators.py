from abc import ABC, abstractmethod


class GradingStrategy(ABC):
    name: str = ""
    label: str = ""
    max_score: float = 0.0
    pass_mark: float = 0.0

    def evaluate(self, score: float, remaining_weight: float = 0.0) -> dict:
        if score < 0 or score > self.max_score:
            raise ValueError(f"Score must be between 0 and {self.max_score:g}.")

        verdict, level, message = self._classify(score)
        result = {
            "system": self.name,
            "label": self.label,
            "score": round(score, 2),
            "max_score": self.max_score,
            "pass_mark": self.pass_mark,
            "percent_fill": round((score / self.max_score) * 100, 1),
            "verdict": verdict,
            "level": level,
            "message": message,
        }

        if remaining_weight > 0:
            if remaining_weight > 100:
                raise ValueError("Remaining exam weight must be between 0 and 100.")
            done_weight = 100.0 - remaining_weight
            needed = (self.pass_mark - score * (done_weight / 100.0)) / (remaining_weight / 100.0)
            result["remaining_weight"] = round(remaining_weight, 1)
            result["needed_on_final"] = round(max(0.0, needed), 2)
            result["impossible"] = needed > self.max_score
            result["already_safe"] = needed <= 0

        return result

    @abstractmethod
    def _classify(self, score: float) -> tuple[str, str, str]:
        raise NotImplementedError


class FrenchScaleStrategy(GradingStrategy):
    name = "french"
    label = "French Scale (0-20)"
    max_score = 20.0
    pass_mark = 10.0

    def _classify(self, score: float) -> tuple[str, str, str]:
        if score >= 14:
            return "Safe (Bien)", "safe", "Cruising comfortably — zero rattrapage stress."
        if score >= 10:
            return "Not Cooked (Pass)", "pass", "Passing the UE. Keep the momentum going."
        if score >= 8:
            return "Slightly Cooked", "warn", "Borderline — a strong final or compensation can save you."
        return "Cooked (Rattrapage)", "cooked", "Below 8/20 — time to lock in for the retake."


class PercentageStrategy(GradingStrategy):
    name = "percent"
    label = "Percentage (0-100%)"
    max_score = 100.0
    pass_mark = 50.0

    def _classify(self, score: float) -> tuple[str, str, str]:
        if score >= 75:
            return "Safe (Strong Pass)", "safe", "Solid margin above the passing mark."
        if score >= 50:
            return "Not Cooked (Pass)", "pass", "You cleared the 50% passing threshold."
        if score >= 40:
            return "Slightly Cooked", "warn", "Within striking distance — push hard on the final."
        return "Cooked (Fail)", "cooked", "Well below 50% — serious comeback needed."


class GPAStrategy(GradingStrategy):
    name = "gpa"
    label = "GPA (0.0-4.0)"
    max_score = 4.0
    pass_mark = 2.0

    def _classify(self, score: float) -> tuple[str, str, str]:
        if score >= 3.3:
            return "Safe (Dean's Zone)", "safe", "Strong academic standing."
        if score >= 2.0:
            return "Not Cooked (Pass)", "pass", "Good standing — above the 2.0 minimum."
        if score >= 1.5:
            return "Slightly Cooked", "warn", "Close to probation — aim higher on the next exam."
        return "Cooked (Probation Risk)", "cooked", "Below 1.5 GPA — recovery plan required."


class GradingCreator(ABC):
    """Factory Method base creator."""

    @abstractmethod
    def create_strategy(self) -> GradingStrategy:
        raise NotImplementedError

    def run_evaluation(self, score: float, remaining_weight: float = 0.0) -> dict:
        return self.create_strategy().evaluate(score, remaining_weight)


class FrenchGradingCreator(GradingCreator):
    def create_strategy(self) -> GradingStrategy:
        return FrenchScaleStrategy()


class PercentageGradingCreator(GradingCreator):
    def create_strategy(self) -> GradingStrategy:
        return PercentageStrategy()


class GPAGradingCreator(GradingCreator):
    def create_strategy(self) -> GradingStrategy:
        return GPAStrategy()


def get_creator(system: str) -> GradingCreator:
    creators = {
        "french": FrenchGradingCreator(),
        "percent": PercentageGradingCreator(),
        "gpa": GPAGradingCreator(),
    }
    key = (system or "").strip().lower()
    if key not in creators:
        raise ValueError(f"Unsupported grading system '{system}'. Choose french, percent, or gpa.")
    return creators[key]
