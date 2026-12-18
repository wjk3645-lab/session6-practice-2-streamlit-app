from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_DIR = Path(__file__).resolve().parents[1]


def start_app() -> AppTest:
    app = AppTest.from_file(str(APP_DIR / "app.py"), default_timeout=30)
    app.run()
    assert not app.exception
    return app


def test_app_loads_packaging_questions_and_roster():
    app = start_app()
    session = app.session_state["classroom_session"]

    assert session.question_key == "data/questions/packaging.json"
    assert session.group_key == "data/students/master_2026.json"
    assert len(session.questions) == 20
    assert session.navigation.current == 0
    assert session.question.question.startswith(
        "What is the purpose of an `__init__.py`"
    )
    assert session.students is not None
    assert session.students.current is not None
    assert sum(session.students.counts.values()) == 1

    assert app.selectbox(key="question_file").value == "data/questions/packaging.json"
    assert app.selectbox(key="group_file").value == "data/students/master_2026.json"


def test_navigation_hints_answers_and_status():
    app = start_app()

    app.button(key="next").click().run()
    session = app.session_state["classroom_session"]
    assert session.navigation.current == 1
    assert session.navigation.history == [0, 1]
    assert session.hints_shown == 0
    assert not session.answers_visible

    app.button(key="hint_next").click().run()
    session = app.session_state["classroom_session"]
    assert session.hints_shown == 1

    app.button(key="answers_toggle").click().run()
    session = app.session_state["classroom_session"]
    assert session.answers_visible
    assert any("Suggested Answers" in item.value for item in app.markdown)

    app.button(key="answered").click().run()
    session = app.session_state["classroom_session"]
    assert session.navigation.status(1) == "Answered"
    assert not app.exception


def test_student_reassignment_and_absence_keep_question():
    app = start_app()
    session = app.session_state["classroom_session"]
    question_index = session.navigation.current
    original_student = session.students.current

    app.button(key="pick_another").click().run()
    session = app.session_state["classroom_session"]
    assert session.navigation.current == question_index
    assert session.students.current != original_student
    assert not session.students.absent

    absent_student = session.students.current
    app.button(key="mark_absent").click().run()
    session = app.session_state["classroom_session"]
    assert session.navigation.current == question_index
    assert absent_student in session.students.absent
    assert session.students.current != absent_student
    assert not app.exception


def test_presentation_mode_and_restart():
    app = start_app()
    app.button(key="next").click().run()
    app.button(key="answered").click().run()

    app.radio(key="interface_mode").set_value("Presentation Mode").run()
    assert app.session_state["interface_mode"] == "Presentation Mode"
    session = app.session_state["classroom_session"]
    assert session.navigation.current == 1
    assert session.navigation.status(1) == "Answered"
    assert not any(button.key == "mark_absent" for button in app.button)

    app.button(key="restart").click().run()
    session = app.session_state["classroom_session"]
    assert session.navigation.current == 0
    assert session.navigation.history == [0]
    assert not session.navigation.statuses
    assert not app.exception
