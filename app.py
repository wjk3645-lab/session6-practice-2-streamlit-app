"""Launch with: streamlit run app.py (from the repository root)."""

from pathlib import Path
import sys

# Streamlit and AppTest can launch this script from any working directory.
APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import streamlit as st

from classroom.data import discover_data
from classroom.session import ClassroomSession
from classroom.ui import render_app


def main() -> None:
    st.set_page_config(page_title="Classroom · Question & Student Picker",
                       page_icon="✳", layout="wide", initial_sidebar_state="expanded")
    if "classroom_session" not in st.session_state:
        st.session_state.classroom_session = ClassroomSession()
    render_app(APP_DIR, discover_data(APP_DIR), st.session_state.classroom_session)


if __name__ == "__main__":
    main()
