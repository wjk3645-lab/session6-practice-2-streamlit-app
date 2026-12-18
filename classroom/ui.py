"""Reusable Streamlit views. All actions delegate to the session controller."""

from html import escape
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from .data import Catalog, DataFile
from .questions import ANSWERED, NOT_VISITED, SKIPPED
from .session import ClassroomSession
from .students import BALANCED, FULLY_RANDOM


def _select_file(label: str, files: dict[str, DataFile], key: str) -> DataFile | None:
    if not files:
        st.caption(f"No valid {label.lower()} files found.")
        return None
    options = list(files)
    if st.session_state.get(key) not in options:
        st.session_state[key] = options[0]
    selected = st.selectbox(label, options, key=key,
                            format_func=lambda item: files[item].label,
                            help="Files are read again on every application rerun.")
    st.caption(selected)
    return files[selected]


def render_sidebar(catalog: Catalog, session: ClassroomSession):
    with st.sidebar:
        st.html('<div class="sidebar-brand"><span>✳</span> Classroom</div>')
        st.caption("A little structure. More conversation.")
        st.divider()
        st.markdown("### Session setup")
        group = _select_file("Student Group", catalog.groups, "group_file")
        questions = _select_file("Question Set", catalog.question_sets, "question_file")
        st.divider()
        with st.expander("Selection Settings", expanded=True):
            mode = st.radio("Question Selection", ["Sequential", "Random"], key="question_mode")
            no_repeat = st.checkbox("Avoid Repeated Questions", value=True, key="no_repeat",
                                    help="Applies to Random Question and random Next Question. "
                                    "Previous and direct jumps can revisit questions.")
            strategy = st.selectbox("Student Selection", [BALANCED, FULLY_RANDOM], key="strategy")
            avoid = st.checkbox("Avoid Consecutive Student Assignments", value=True,
                                key="avoid_consecutive",
                                help="Balanced Random always completes a shuffled cycle first. "
                                "With one eligible student, consecutive assignments are allowed.")
            st.caption("Balanced Random gives everyone a turn before a new shuffled cycle.")
        session.configure(mode, no_repeat, strategy, avoid)
        st.button("Refresh Data", key="refresh_data", width="stretch",
                  help="Reload available JSON files. Current selections stay in place when valid.")
        if catalog.issues:
            with st.expander(f"Data Notices ({len(catalog.issues)})"):
                for issue in catalog.issues:
                    st.warning(issue)
        st.divider()
        with st.expander("Restart Session"):
            st.caption("Reset question progress, history, statuses, and revealed materials. "
                       "Attendance and participation counts stay for this running session.")
            st.button("Restart Session", key="restart", width="stretch",
                      on_click=session.restart, disabled=not session.questions)
        st.caption("SESSION 06 · DATA ENGINEERING")
    return questions, group


def render_header(presentation: bool) -> None:
    left, right = st.columns([1.6, 1], vertical_alignment="center")
    with left:
        st.html('<div class="eyebrow">CLASSROOM / LIVE DISCUSSION</div>'
                '<div class="app-heading">Every question opens a conversation.</div>')
    with right:
        st.radio("Interface Mode", ["Teacher Mode", "Presentation Mode"],
                 key="interface_mode", horizontal=True, label_visibility="collapsed")
    if presentation:
        st.html('<style>[data-testid="stSidebar"] {display:none;}</style>')


def render_question(session: ClassroomSession, label: str) -> None:
    question, nav = session.question, session.navigation
    st.caption(label.upper())
    with st.container(border=True, key="question_card"):
        status = nav.status(nav.current)
        difficulty = question.difficulty
        badge = (f'<span class="badge difficulty-{difficulty.lower()}">{difficulty}</span>'
                 if difficulty else "")
        st.html(f'<div class="question-meta"><span class="eyebrow">'
                f'QUESTION {nav.current + 1:02d} <span class="muted">/ {nav.total:02d}</span>'
                f'</span><div>{badge}<span class="badge status-badge">{status}</span></div></div>')
        with st.container(key="question_text"):
            st.markdown(question.question)
        st.html('<div class="discussion-prompt">Take a moment to think. Then share your reasoning.</div>')


def render_student(session: ClassroomSession, group: DataFile | None, presentation: bool) -> None:
    selector = session.students
    students = {s.student_id: s for s in group.records} if group else {}
    student = students.get(selector.current) if selector else None
    with st.container(border=True, key="student_card"):
        left, right = st.columns([2.2, 1], vertical_alignment="center")
        with left:
            st.html('<div class="eyebrow">LET’S HEAR FROM</div>')
            if student:
                st.html(f'<div class="student-name">{escape(student.name)}</div>'
                        f'<div class="student-details">Student ID <strong>{escape(student.student_id)}</strong>'
                        f'<span> · </span>{selector.counts.get(student.student_id, 0)} '
                        'assignment(s) this session</div>')
            else:
                st.markdown("#### No eligible student")
                st.caption("Restore an absent student in Teacher Mode, or select a valid student group.")
        with right:
            st.button("Pick Another Student", key="pick_another", width="stretch",
                      on_click=session.assign_student, kwargs={"different": True},
                      disabled=not selector or len(selector.eligible) < 2,
                      help="Assign someone different without changing the question or attendance.")
            if not presentation:
                st.button("Mark as Absent", key="mark_absent", width="stretch",
                          on_click=session.mark_absent, disabled=student is None)
        if selector and len(selector.eligible) == 1:
            st.caption("One eligible student remains. New questions will be assigned to this student.")


def render_navigation(session: ClassroomSession, presentation: bool) -> None:
    nav = session.navigation
    if not presentation:
        left, middle, right = st.columns([1, 1, 1])
        left.button("Mark as Answered", key="answered", width="stretch",
                    on_click=nav.mark, args=(ANSWERED,))
        middle.button("Mark as Skipped", key="skipped", width="stretch",
                      on_click=nav.mark, args=(SKIPPED,))
        right.button("Clear Question Status", key="clear_status", width="stretch",
                     on_click=nav.mark, args=(NOT_VISITED,))
    left, middle, right = st.columns(3)
    left.button("Previous Question", key="previous", width="stretch",
                disabled=nav.position <= 0, on_click=session.navigate, args=("previous",))
    middle.button("Random Question", key="random", width="stretch",
                  disabled=not nav.random_candidates(session.no_repeat),
                  on_click=session.navigate, args=("random",))
    right.button("Next Question", key="next", type="primary", width="stretch",
                 disabled=not nav.can_next(session.question_mode, session.no_repeat),
                 on_click=session.navigate, args=("next",))
    if session.no_repeat and len(nav.seen) == nav.total:
        st.info("Every question has been displayed. Use Previous Question or Question Overview "
                "to revisit, enable repeats, or restart the session.")
    elif not nav.can_next(session.question_mode, session.no_repeat):
        st.info("You’ve reached the end of this set. Revisit a question or restart the session.")


def render_materials(session: ClassroomSession, presentation: bool) -> None:
    question = session.question
    if not question.hints and not question.suggested_answers:
        return
    with st.container(key="materials"):
        st.caption("DISCUSSION SUPPORT")
        columns = st.columns(3)
        all_shown = session.hints_shown >= len(question.hints)
        columns[0].button("Show Next Hint", key="hint_next", width="stretch",
                          disabled=all_shown, on_click=session.show_hint)
        columns[1].button("Show All Hints", key="hints_all", width="stretch",
                          disabled=all_shown, on_click=session.show_hint,
                          kwargs={"all_hints": True})
        columns[2].button("Hide Suggested Answers" if session.answers_visible else "Show Suggested Answers",
                          key="answers_toggle", width="stretch",
                          disabled=not question.suggested_answers, on_click=session.toggle_answers)
        for index, hint in enumerate(question.hints[:session.hints_shown], 1):
            with st.container(border=True):
                st.caption(f"HINT {index}")
                st.markdown(hint)
        if session.answers_visible:
            with st.container(border=True, key="suggested_answers"):
                st.markdown("**Suggested Answers**")
                st.caption("Possible directions for discussion. Other well-supported answers are welcome.")
                for answer in question.suggested_answers:
                    st.markdown(answer)


def render_overview(session: ClassroomSession) -> None:
    nav = session.navigation
    st.caption("Jump to any question. Direct jumps can revisit questions, including in no-repeat mode.")
    # A dropdown scales to arbitrary set sizes; a compact grid provides quick jumps.
    picked = st.selectbox("Jump to Question", range(nav.total), key="overview_target",
                          format_func=lambda i: f"{i + 1:02d} · {nav.status(i)} · "
                                                f"{session.questions[i].question[:110]}")
    st.button("Go to Question", key="go_to", on_click=session.navigate, args=("jump", picked),
              disabled=picked == nav.current)
    if nav.total <= 40:
        for start in range(0, nav.total, 8):
            columns = st.columns(8)
            for index in range(start, min(start + 8, nav.total)):
                symbol = {ANSWERED: "✓", SKIPPED: "↷", NOT_VISITED: "○"}[nav.status(index)]
                columns[index - start].button(f"{index + 1:02d} {symbol}",
                                              key=f"jump_{session.question_key}_{index}",
                                              type="primary" if index == nav.current else "secondary",
                                              help=f"Question {index + 1}: {nav.status(index)}",
                                              width="stretch",
                                              on_click=session.navigate, args=("jump", index))
    st.dataframe([{"Question": i + 1, "Status": nav.status(i),
                   "Displayed": "Yes" if i in nav.seen else "No", "Prompt": q.question}
                  for i, q in enumerate(session.questions)], hide_index=True,
                 width="stretch")
    st.caption("○ Not Visited (unmarked) · ✓ Answered · ↷ Skipped. Display history is tracked separately.")


def render_attendance(session: ClassroomSession, group: DataFile | None) -> None:
    if not session.students or not group:
        st.info("Select a valid student group to manage attendance.")
        return
    selector = session.students
    students = {student.student_id: student for student in group.records}
    st.markdown(f"**{len(selector.eligible)} eligible** · {len(selector.absent)} absent · "
                f"{sum(selector.counts.values())} assignments")
    st.markdown("##### Absent Students")
    if not selector.absent:
        st.caption("Everyone is eligible. Absences apply only to this running session.")
    for student_id in selector.student_ids:
        if student_id in selector.absent:
            student = students[student_id]
            label, action = st.columns([3, 1], vertical_alignment="center")
            label.markdown(f"{escape(student.name)} · `{student_id}`")
            action.button("Restore Student", key=f"restore_{student_id}",
                          on_click=session.restore_student, args=(student_id,), width="stretch")
    st.markdown("##### Participation")
    st.caption("Counts record assignments, including reassignments and assignments later marked absent.")
    st.dataframe([{"Name": student.name, "Student ID": student.student_id,
                   "Assignments": selector.counts.get(student.student_id, 0),
                   "Attendance": "Absent" if student.student_id in selector.absent else "Eligible"}
                  for student in group.records], hide_index=True, width="stretch")


def render_app(app_dir: Path, catalog: Catalog, session: ClassroomSession) -> None:
    st.html(f"<style>{(app_dir / 'classroom' / 'assets' / 'styles.css').read_text()}</style>")
    presentation = st.session_state.get("interface_mode", "Teacher Mode") == "Presentation Mode"
    if presentation:
        st.html('<style>.st-key-question_text p, .st-key-question_text li {font-size:clamp(2rem,3.2vw,3.5rem)!important;}'
                '.student-name {font-size:clamp(1.8rem,2.6vw,2.8rem)!important;}'
                '.stMainBlockContainer {max-width:1500px!important;}</style>')
    questions, group = render_sidebar(catalog, session)
    if session.sync(questions, group):
        st.toast("Question file updated. Question progression has been reset.")
    render_header(presentation)
    if not session.question:
        st.info("Add a valid question-set JSON file to data/questions/, then select Refresh Data.")
        st.caption("See README.md for the JSON format. Invalid files are listed in Data Notices.")
        return
    nav = session.navigation
    answered = sum(status == ANSWERED for status in nav.statuses.values())
    skipped = sum(status == SKIPPED for status in nav.statuses.values())
    st.html(f'<div class="progress-label"><span>{len(nav.seen)} of {nav.total} displayed</span>'
            f'<span>{answered} answered <span class="dot">·</span> {skipped} skipped</span></div>')
    st.progress(nav.resolved / nav.total)
    render_question(session, questions.label)
    render_student(session, group, presentation)
    render_navigation(session, presentation)
    render_materials(session, presentation)
    if not presentation:
        st.divider()
        overview, attendance = st.tabs(["Question Overview", "Attendance & Participation"])
        with overview:
            render_overview(session)
        with attendance:
            render_attendance(session, group)
    st.caption("SPACE  Next question     ·     R  Pick another student     ·     H  Next hint")
    components.html((app_dir / "classroom" / "assets" / "shortcuts.html").read_text(), height=0)
