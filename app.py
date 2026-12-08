import streamlit as st

from store import Store
from tutor import Tutor, label

st.set_page_config(page_title="OS Tutor", page_icon="🖥️")
st.title("🖥️ OS Tutor")
st.caption("Ask anything from Operating System Concepts (Galvin), or paste a numerical.")


@st.cache_resource
def load_tutor():
    return Tutor(Store())


tutor = load_tutor()

if "history" not in st.session_state:
    st.session_state.history = []

with st.sidebar:
    st.write(f"Chunks in database: {tutor.store.count()}")
    if st.button("New chat"):
        st.session_state.history = []
        st.rerun()

for msg in st.session_state.history:
    st.chat_message(msg["role"]).markdown(msg["content"])

question = st.chat_input("Ask an OS question")
if question:
    st.chat_message("user").markdown(question)
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            answer, hits, solver_output = tutor.ask(question, st.session_state.history)
        st.markdown(answer)
        if solver_output:
            with st.expander("Exact solver output"):
                st.code(solver_output)
        with st.expander("Sources from the book"):
            for i, h in enumerate(hits, 1):
                st.markdown(f"**[{i}] {label(h)}**")
                st.caption(h["text"][:300] + "…")
    st.session_state.history += [{"role": "user", "content": question},
                                 {"role": "assistant", "content": answer}]
