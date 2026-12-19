from src.calculators import get_creator


class CourseStore:
    """Singleton in-memory store shared across all Flask routes."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.reset()
        return cls._instance

    @classmethod
    def get_instance(cls):
        return cls()

    def reset(self):
        self.courses = []
        self.next_id = 1
        self.add("Software Engineering (UE606)", "french", 14.5, 40)
        self.add("Algorithms & Data Structures", "french", 9.0, 50)
        self.add("Linear Algebra", "percent", 62.0, 30)

    def get_all(self):
        return list(self.courses)

    def get_by_id(self, course_id: int):
        return next((c for c in self.courses if c["id"] == course_id), None)

    def add(self, name: str, system: str, score: float, remaining_weight: float = 0.0):
        clean_name = (name or "").strip()
        if not clean_name:
            raise ValueError("Course name is required.")
        evaluation = get_creator(system).run_evaluation(score, remaining_weight)
        entry = {
            "id": self.next_id,
            "name": clean_name,
            **evaluation,
        }
        self.courses.append(entry)
        self.next_id += 1
        return entry

    def delete(self, course_id: int) -> bool:
        course = self.get_by_id(course_id)
        if not course:
            return False
        self.courses.remove(course)
        return True

    def summary(self):
        total = len(self.courses)
        at_risk = sum(1 for c in self.courses if c["level"] in ("cooked", "warn"))
        return {"total": total, "safe_or_pass": total - at_risk, "at_risk": at_risk}
