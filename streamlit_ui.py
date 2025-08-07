import streamlit as st

from service.core import run_RAG

# streamlit run streamlit_ui.py

st.markdown("""
    <link href="https://fonts.googleapis.com/css2?family=Special+Elite&display=swap" rel="stylesheet">
    <style>
        h1, .stMarkdown h1, .stTitle, .stApp h1, .stMarkdown h2, h2, .stMarkdown h3, h3 {
            font-family: 'Special Elite', sans-serif !important;
            font-weight: 400 !important;
        }
        /* Fixed header at the top */
        .sticky-header {
            position: fixed;
            top: 2.2rem;
            left: 0;
            width: 100vw;
            z-index: 1000;
            background: #fff;
            margin: 0;
            box-shadow: 0 2px 8px -6px rgba(0,0,0,0.08);
            text-align: left;
        }
        .header-inner {
            max-width: 700px;
            margin: 0 auto;
            padding-left: 0;
        }
        /* Remove Streamlit's default top padding */
        section.main > div.block-container {
            padding-top: 6.5rem !important; /* Adjust to match header height and new header position */
        }
        /* Remove extra margin from the top of the Streamlit app */
        .block-container {
            margin-top: 0 !important;
        }
    </style>
""", unsafe_allow_html=True)

st.markdown('''<div class="sticky-header"><div class="header-inner"><h1 style="font-family: \'Special Elite\', sans-serif; margin: 0;">under.radar</h1></div></div>''', unsafe_allow_html=True)
# Q: What is the 'margin of safety
# Q: How would you define undervalued stock?
# Q: What are the key indicators of a undervalued stock?
# Q: What are the key indicators of a overvalued stock?

# Display chat history at the top, like ChatGPT/Claude
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "user_prompt_history" not in st.session_state:
    st.session_state.user_prompt_history = []

for msg in st.session_state.chat_history:
    if msg["role"] == "user":
        st.markdown(f"**You:** {msg['content']}")
    elif msg["role"] == "assistant":
        answer, sources = msg["content"]
        st.markdown(f"**Assistant:** {answer}")
        import pandas as pd
        df = pd.DataFrame(sources)
        if not df.empty:
            st.table(df)

# --- Spinner State Initialization ---
if "is_thinking" not in st.session_state:
    st.session_state.is_thinking = False
if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None

# --- Chat Input Handler ---
def handle_chat():
    prompt = st.session_state["chat_input"]
    if prompt:
        st.session_state.is_thinking = True
        st.session_state.pending_prompt = prompt
        st.session_state["chat_input"] = ""
        st.rerun()

# --- Spinner and result processing block is now OUTSIDE the handler ---

# Input at the bottom, always
st.text_input(
    "",
    key="chat_input",
    on_change=handle_chat,
    placeholder="Ask a question about the stock market"
)

# --- After input: process if is_thinking and pending_prompt ---
if st.session_state.get("is_thinking", False) and st.session_state.get("pending_prompt"):
    with st.spinner("Thinking..."):
        prompt = st.session_state.pending_prompt
        generated_result = run_RAG(query=prompt)
        source_docs = generated_result["source_docs"]
        import pandas as pd
        def truncate(text: str, max_len: int = 50) -> str:
            return text if len(text) <= max_len else text[:max_len] + "..."
        table_data = []
        for doc in source_docs:
            metadata = getattr(doc, "metadata", {})
            page_content = getattr(doc, "page_content", "")
            source = metadata.get("source", "N/A") if isinstance(metadata, dict) else str(metadata)
            table_data.append({
                "Source": source,
                "Content": truncate(page_content)
            })
        st.session_state.user_prompt_history.append(prompt)
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        st.session_state.chat_history.append({"role": "assistant", "content": (generated_result["result"], table_data)})
        st.session_state.is_thinking = False
        st.session_state.pending_prompt = None
        st.rerun()

