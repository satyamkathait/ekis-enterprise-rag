import hmac
import logging
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv

load_dotenv()
st.set_page_config(page_title="EKIS · Policy workspace", layout="wide")
log = logging.getLogger(__name__)

st.markdown("""
<style>
[data-testid="stAppViewContainer"], .stApp {
    min-height:100vh; min-height:100dvh;
    background-color:#081424;
    background-image:radial-gradient(690px circle at var(--mx,72%) var(--my,22%),#16495c9c,transparent 88%),
      linear-gradient(120deg,#081421,#101e35 65%,#0b2830);
    background-attachment:fixed;
}
[data-testid="stHeader"] {background:transparent;}
.stApp .block-container,.stApp [data-testid="stMainBlockContainer"] {
    box-sizing:border-box; width:100% !important; max-width:none !important;
    padding:3.4rem clamp(16px,2.4vw,54px) 2rem !important;
}
.ek-head {position:relative;overflow:hidden;border-bottom:1px solid #437184;
    padding:12px 0 clamp(18px,3vh,34px);margin-bottom:.35rem;color:#edf9ff;}
.ek-head::after {content:"";position:absolute;right:0;top:0;bottom:0;width:39%;
    background-image:radial-gradient(#60b6bd88 1px,transparent 1.6px);
    background-size:15px 15px;mask-image:linear-gradient(90deg,transparent,#000);pointer-events:none;}
.ek-head small {font:650 .80rem system-ui;letter-spacing:.12em;color:#9be3df;}
.ek-head h1 {font:650 clamp(2.35rem,4vw,4.7rem)/1.12 system-ui;letter-spacing:-.05em;
    color:#f0fbff;padding:.35rem 0 0;margin:0;}
[data-testid="stForm"],.st-key-evidence {border:1px solid #34546b!important;
    border-radius:19px!important;background:#122339f0;padding:clamp(18px,2vw,32px)!important;}
.stApp h2,.stApp h3,.stApp [data-testid="stWidgetLabel"] p,.st-key-evidence p {color:#e6f6ff;}
.stApp [data-testid="stCaptionContainer"] p {color:#adc5d2;}
[data-testid="stFormSubmitButton"] button {background:#8cede2;color:#06282d;
    border:0;border-radius:9px;font-weight:700;min-height:44px;}
[data-testid="stFormSubmitButton"] button:hover {background:#b1fff3;color:#06282d;}
@media(max-width:760px){.stApp [data-testid="stMainBlockContainer"]{padding:3rem 1rem 2rem!important;}}
</style>
<div class="ek-head"><small>NEXORA TECHNOLOGIES</small><h1>EKIS Policy Assistant</h1></div>
""", unsafe_allow_html=True)

# A fixed gradient covers the viewport. Native Streamlit controls stay interactive.
components.html("""
<script>
try {
  const doc = window.parent.document;
  const root = doc.documentElement;
  const follow = e => {
    root.style.setProperty('--mx', e.clientX + 'px');
    root.style.setProperty('--my', e.clientY + 'px');
  };
  if (!window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    doc.addEventListener('pointermove', follow, {passive:true});
    window.addEventListener('pagehide', () => doc.removeEventListener('pointermove', follow));
  }
} catch (_) { /* Keep the static gradient if the host isolates components. */ }
</script>
""", height=0)

ask_tab, upload_tab = st.columns([1.4, 1], gap="large")
examples = {
    "Travel expenses": "When do I submit my travel expense claim?",
    "Visitor badges": "Where and by what time should I return my temporary visitor badge?",
    "Missing receipts": "What should I do if my expense receipt is missing?",
}

def fill_question(question):
    st.session_state["question"] = question

with ask_tab:
    with st.form("ask"):
        st.subheader("Ask a policy question")
        question = st.text_area("Your question", key="question",
                                placeholder="When should I submit my travel expense claim?", height=130)
        submitted = st.form_submit_button("Find answer →")
    with st.expander("Try a sample question"):
        for topic, sample in examples.items():
            st.button(topic, on_click=fill_question, args=(sample,), use_container_width=True)
    if submitted:
        st.session_state.pop("result", None)
        if question.strip():
            try:
                from retrieval.retrieval import answer_question
                with st.spinner("Searching policies and checking the answer…"):
                    answer = answer_question(question.strip())
                st.session_state["result"] = (question.strip(), answer)
            except Exception as error:
                log.error("Policy question failed: %s", type(error).__name__)
                st.error("EKIS could not complete this search. Try again or contact the administrator.")
        else:
            st.warning("Enter a question or choose a topic.")
    if "result" in st.session_state:
        asked, answer = st.session_state["result"]
        with st.container(border=True, key="evidence"):
            st.subheader("Policy answer")
            st.caption(asked)
            st.write(answer)

    else:
        with st.container(border=True, key="evidence"):
            st.subheader("Policy answer")
            st.caption("Submit a question to see the answer and its source here.")

with upload_tab:
    password = os.getenv("UPLOAD_PASSWORD")
    formats = ["txt", "pdf", "docx", "csv", "html", "htm"]
    groups = ["all_employees", "hr_compensation", "finance", "managers"]
    with st.form("upload"):
        st.subheader("Upload a policy")
        st.caption("PDF, DOCX, TXT, CSV or HTML · Up to 10 MB per file")
        file = st.file_uploader("Choose a document", type=formats)
        group = st.selectbox("Reader group", groups)
        supplied = st.text_input("Administrator upload password", type="password")
        upload = st.form_submit_button("Upload and index →", disabled=not password)
    if not password:
        st.info("Uploads are disabled until the administrator sets UPLOAD_PASSWORD.")
    if upload and password:
        if not hmac.compare_digest(supplied.encode(), password.encode()):
            st.error("The upload password is incorrect.")
        elif file is None or file.size == 0:
            st.warning("Choose a document containing text.")
        elif file.size > 10 * 1024 * 1024:
            st.warning("Choose a document of 10 MB or less.")
        else:
            name = Path(file.name.replace(chr(92), "/")).name
            try:
                from ingestion.upload_indexer import index_uploaded_file
                with st.spinner("Indexing the document…"), TemporaryDirectory() as folder:
                    path = Path(folder) / name
                    path.write_bytes(file.getbuffer())
                    count = index_uploaded_file(path, group, uuid4().hex)
                st.success(f"{name} indexed · {count} chunks · {group}")
            except Exception as error:
                log.error("Policy upload failed: %s", type(error).__name__)
                st.error("Indexing failed. Check that the file contains readable text.")
