import pytest
from src.calculators import (
    FrenchGradingCreator,
    GPAGradingCreator,
    PercentageGradingCreator,
    get_creator,
)
from src.store import CourseStore


def test_singleton_returns_same_instance():
    a = CourseStore.get_instance()
    b = CourseStore()
    assert a is b


def test_factory_returns_expected_creators():
    assert isinstance(get_creator("french"), FrenchGradingCreator)
    assert isinstance(get_creator("percent"), PercentageGradingCreator)
    assert isinstance(get_creator("gpa"), GPAGradingCreator)


def test_factory_rejects_unknown_system():
    with pytest.raises(ValueError):
        get_creator("ects")


def test_french_scale_verdicts():
    creator = get_creator("french")
    assert creator.run_evaluation(16)["level"] == "safe"
    assert creator.run_evaluation(10)["level"] == "pass"
    assert creator.run_evaluation(8.5)["level"] == "warn"
    assert creator.run_evaluation(6)["level"] == "cooked"


def test_percent_scale_and_needed_score():
    result = get_creator("percent").run_evaluation(45, remaining_weight=40)
    assert result["level"] == "warn"
    assert result["needed_on_final"] == 57.5
    assert result["impossible"] is False


def test_impossible_to_pass_flag():
    result = get_creator("french").run_evaluation(2, remaining_weight=20)
    assert result["impossible"] is True
    assert result["needed_on_final"] == 42.0


def test_gpa_scale_boundaries():
    creator = get_creator("gpa")
    assert creator.run_evaluation(3.5)["level"] == "safe"
    assert creator.run_evaluation(2.0)["level"] == "pass"
    assert creator.run_evaluation(1.2)["level"] == "cooked"


def test_out_of_range_score_raises():
    with pytest.raises(ValueError):
        get_creator("french").run_evaluation(25)
    with pytest.raises(ValueError):
        get_creator("gpa").run_evaluation(-0.5)


def test_store_add_and_delete():
    store = CourseStore.get_instance()
    store.reset()
    before = len(store.get_all())
    added = store.add("Operating Systems", "french", 11.5, 50)
    assert len(store.get_all()) == before + 1
    assert store.get_by_id(added["id"])["verdict"] == "Not Cooked (Pass)"
    assert store.delete(added["id"]) is True
    assert store.delete(9999) is False
