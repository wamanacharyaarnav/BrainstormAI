import streamlit as st
import requests

BACKEND_URL = "http://127.0.0.1:8000"

st.set_page_config(layout="wide")
st.title("AI Project Mentor")
st.markdown("---")


# -------------------------
# SESSION STATE
# -------------------------

if "current_session" not in st.session_state:
    st.session_state.current_session = None

if "messages" not in st.session_state:
    st.session_state.messages = []

if "sessions" not in st.session_state:
    st.session_state.sessions = []


# -------------------------
# BACKEND HELPERS
# -------------------------

def load_sessions():
    try:
        r = requests.get(f"{BACKEND_URL}/sessions", timeout=5)
        if r.status_code == 200:
            st.session_state.sessions = r.json().get("sessions", [])
    except:
        pass


def create_session():

    if st.session_state.get("creating_session", False):
        return

    st.session_state.creating_session = True

    try:

        r = requests.post(
            f"{BACKEND_URL}/sessions",
            timeout=5
        )

        if r.status_code == 200:

            data = r.json()
            session_data = data.get("session")

            if session_data:

                st.session_state.current_session = session_data["id"]
                st.session_state.messages = []

                load_sessions()

                st.session_state.creating_session = False
                st.rerun()

        else:
            st.error("Backend returned an error")

    except Exception as e:

        st.error(f"Backend error: {str(e)}")

    st.session_state.creating_session = False

def load_messages(session_id):
    try:
        r = requests.get(f"{BACKEND_URL}/messages/{session_id}", timeout=5)

        if r.status_code == 200:
            st.session_state.messages = r.json().get("messages", [])
        else:
            st.session_state.messages = []

    except:
        st.session_state.messages = []


def delete_session(session_id):
    try:
        requests.delete(f"{BACKEND_URL}/sessions/{session_id}", timeout=5)
    except:
        pass

    if st.session_state.current_session == session_id:
        st.session_state.current_session = None
        st.session_state.messages = []

    st.rerun()


def send_message(session_id, text):
    try:
        r = requests.post(
            f"{BACKEND_URL}/chat",
            json={
                "session_id": session_id,
                "message": text
            },
            timeout=120
        )

        if r.status_code == 200:
            return r.json().get("reply", "No reply returned")

        return "Backend returned an error"

    except:
        return "Backend connection failed"


# -------------------------
# LOAD INITIAL DATA
# -------------------------

load_sessions()


# -------------------------
# SIDEBAR (SESSION MANAGER)
# -------------------------

with st.sidebar:

    st.header("Sessions")

    if st.button("Start New Session", use_container_width=True):
        create_session()

    st.divider()

    if len(st.session_state.sessions) == 0:
        st.write("No sessions yet.")

    else:

        for s in st.session_state.sessions:

            col1, col2 = st.columns([4,1])

            with col1:
                if st.button(
                    f"{s['id']} • {s['project_name']}",
                    key=f"session_{s['id']}"
                ):
                    st.session_state.current_session = s["id"]
                    load_messages(s["id"])
                    st.rerun()

            with col2:
                if st.button("🗑", key=f"delete_{s['id']}"):
                    delete_session(s["id"])

    st.divider()

    st.subheader("Knowledge Tracker")

    st.write("Python")
    st.progress(0.7)

    st.write("Math")
    st.progress(0.3)


# -------------------------
# MAIN CHAT AREA
# -------------------------

if st.session_state.current_session is None:
    st.info("Start or select a session to begin.")
    st.stop()


st.subheader("Discussion")


# ---------- PROJECT DETAILS ----------

current_session_data = next(
    (s for s in st.session_state.sessions
     if s["id"] == st.session_state.current_session),
    None
)

if current_session_data:

    with st.expander("Current Project", expanded=False):

        st.write("Goal:", current_session_data["goal"])

        st.write("Concepts")
        for c in current_session_data.get("concepts", []):
            st.write("-", c)

        st.write("Progress")
        st.progress(current_session_data.get("progress", 0))

        st.write("Challenges")
        for ch in current_session_data.get("challenges", []):
            st.write("-", ch)


# -------------------------
# CHAT HISTORY
# -------------------------

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])


if len(st.session_state.messages) == 0:
    with st.chat_message("assistant"):
        st.write("Tell me what you are trying to build.")


# -------------------------
# CHAT INPUT
# -------------------------

user_input = st.chat_input("Type your message...")


if user_input:

    st.session_state.messages.append({
        "session_id": st.session_state.current_session,
        "role": "user",
        "content": user_input
    })

    with st.chat_message("user"):
        st.write(user_input)

    with st.spinner("AI mentor thinking..."):

        reply = send_message(
            st.session_state.current_session,
            user_input
        )

    st.session_state.messages.append({
        "session_id": st.session_state.current_session,
        "role": "assistant",
        "content": reply
    })

    st.rerun()