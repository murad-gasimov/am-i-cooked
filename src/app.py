import logging
import os
from flask import Flask, jsonify, redirect, render_template, request, url_for
from src.calculators import get_creator
from src.store import CourseStore

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("am-i-cooked")

app = Flask(__name__)
store = CourseStore.get_instance()


def _parse_float(raw, field_name: str, default=None):
    if raw is None or str(raw).strip() == "":
        if default is not None:
            return default
        raise ValueError(f"{field_name} is required.")
    try:
        return float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be a number.") from exc


@app.route("/")
def home():
    return render_template(
        "index.html",
        courses=store.get_all(),
        stats=store.summary(),
        error=request.args.get("error"),
    )


@app.route("/health")
def health():
    return jsonify({"status": "ok", "service": "am-i-cooked"}), 200


@app.route("/courses", methods=["GET"])
def list_courses():
    return jsonify({"summary": store.summary(), "courses": store.get_all()}), 200


@app.route("/courses", methods=["POST"])
def create_course():
    is_json = request.is_json
    data = (request.get_json(silent=True) if is_json else request.form) or {}
    try:
        entry = store.add(
            data.get("name", ""),
            data.get("system", "french"),
            _parse_float(data.get("score"), "Score"),
            _parse_float(data.get("remaining_weight"), "Remaining weight", default=0.0),
        )
        logger.info("Added '%s' (%s=%.2f) -> %s", entry["name"], entry["system"], entry["score"], entry["verdict"])
    except ValueError as err:
        logger.warning("Rejected course submission: %s", err)
        if is_json:
            return jsonify({"error": str(err)}), 400
        return redirect(url_for("home", error=str(err)))

    if is_json:
        return jsonify(entry), 201
    return redirect(url_for("view_course", course_id=entry["id"]))


@app.route("/courses/<int:course_id>", methods=["GET"])
def get_course(course_id: int):
    course = store.get_by_id(course_id)
    if not course:
        return jsonify({"error": "Course not found"}), 404
    return jsonify(course), 200


@app.route("/courses/<int:course_id>/view", methods=["GET"])
def view_course(course_id: int):
    course = store.get_by_id(course_id)
    if not course:
        return render_template("result.html", error="Course not found.", result=None, course_name="Unknown"), 404
    return render_template("result.html", result=course, course_name=course["name"], error=None), 200


@app.route("/courses/<int:course_id>/delete", methods=["POST"])
def delete_course(course_id: int):
    deleted = store.delete(course_id)
    if not deleted:
        if request.is_json:
            return jsonify({"error": "Course not found"}), 404
        return redirect(url_for("home", error="Course not found."))
    logger.info("Deleted course id=%d", course_id)
    if request.is_json:
        return jsonify({"deleted": course_id}), 200
    return redirect(url_for("home"))


@app.route("/api/evaluate", methods=["POST"])
def api_evaluate():
    data = request.get_json(silent=True) or {}
    try:
        result = get_creator(data.get("system", "french")).run_evaluation(
            _parse_float(data.get("score"), "Score"),
            _parse_float(data.get("remaining_weight"), "Remaining weight", default=0.0),
        )
        return jsonify(result), 200
    except ValueError as err:
        return jsonify({"error": str(err)}), 400


@app.route("/verdict/<system>/<score>", methods=["GET"])
def instant_verdict(system: str, score: str):
    wants_json = request.args.get("format") == "json"
    try:
        result = get_creator(system).run_evaluation(
            _parse_float(score, "Score"),
            _parse_float(request.args.get("remaining_weight"), "Remaining weight", default=0.0),
        )
    except ValueError as err:
        if wants_json:
            return jsonify({"error": str(err)}), 400
        return render_template("result.html", error=str(err), result=None, course_name="Instant Check"), 400

    if wants_json:
        return jsonify(result), 200
    return render_template("result.html", result=result, course_name="Instant Check", error=None), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
