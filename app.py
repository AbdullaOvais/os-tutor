import streamlit as st

from agent import AgentTutor, format_trace
from store import Store
from tutor import Tutor, label

st.set_page_config(page_title="OS Tutor", page_icon="🖥️")
st.title("🖥️ OS Tutor")
st.caption("Ask anything from Operating System Concepts (Galvin), or paste a numerical.")


@st.cache_resource
def load_store():
    return Store()


store = load_store()

if "history" not in st.session_state:
    st.session_state.history = []

with st.sidebar:
    st.write(f"Chunks in database: {store.count()}")
    agent_mode = st.toggle("Agent mode", value=True,
                           help="The LLM chooses its own tools in a loop, and a verifier checks the answer.")
    if st.button("New chat"):
        st.session_state.history = []
        st.rerun()

tutor = AgentTutor(store) if agent_mode else Tutor(store)

for msg in st.session_state.history:
    st.chat_message(msg["role"]).markdown(msg["content"])

question = st.chat_input("Ask an OS question")
if question:
    st.chat_message("user").markdown(question)
    with st.chat_message("assistant"):
        # with st.spinner("Thinking..."):
        #     answer, hits, solver_output = tutor.ask(question, st.session_state.history)
        with st.spinner("Thinking..."):
            try:
                answer, hits, solver_output = tutor.ask(question, st.session_state.history)
            except Exception as e:                # show a message instead of crashing the whole app
                answer, hits, solver_output = f"Sorry, something went wrong: {type(e).__name__}: {e}", [], ""
                tutor.last_report = None
        st.markdown(answer)
        if agent_mode and tutor.last_report:
            r = tutor.last_report
            status = "verified" if r["ok"] else "needs checking"
            st.caption(f"Confidence: {r['confidence']} · {status}"
                       + (" · self-corrected" if r.get("corrected") else ""))
            with st.expander("Agent steps"):
                st.code(format_trace(tutor.last_trace) or "No tools used")
        if solver_output:
            with st.expander("Exact solver output"):
                st.code(solver_output)
        with st.expander("Sources from the book"):
            for i, h in enumerate(hits, 1):
                st.markdown(f"**[{i}] {label(h)}**")
                st.caption(h["text"][:300] + "…")
    st.session_state.history += [{"role": "user", "content": question},
                                 {"role": "assistant", "content": answer}]