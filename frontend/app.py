import os

import httpx
import streamlit as st
from html import escape

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(
    page_title="Enterprise Knowledge Assistant",
    page_icon="📚",
    layout="wide",
)

st.markdown(
    """
    <style>
        .block-container { max-width: 1000px; padding-top: 2rem; }
        .hero { padding: 1.5rem 0 0.5rem 0; }
        .hero h1 { margin-bottom: 0.25rem; }
        .source-card {
            border-left: 4px solid #4f46e5;
            background: #f6f7fb;
            border-radius: 0.4rem;
            padding: 0.8rem 1rem;
            margin-bottom: 0.75rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

if "messages" not in st.session_state:
    st.session_state.messages = []

if "indexed_documents" not in st.session_state:
    st.session_state.indexed_documents = []

with st.sidebar:
    st.header("Knowledge base")
    st.caption("Upload PDF, DOCX, or TXT files up to 10 MB.")

    uploaded_file = st.file_uploader(
        "Choose a document",
        type=["pdf", "docx", "txt"],
        label_visibility="collapsed",
    )

    if uploaded_file and st.button("Index document", use_container_width=True):
        with st.spinner(f"Indexing {uploaded_file.name}..."):
            try:
                response = httpx.post(
                    f"{API_URL}/documents",
                    files={
                        "file": (
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                            uploaded_file.type,
                        )
                    },
                    timeout=120.0,
                )
                response.raise_for_status()
                result = response.json()

                st.session_state.indexed_documents.append(
                    {
                        "id": result["document_id"],
                        "name": result["document_name"],
                    }
                )
                st.success(
                    f"Indexed {result['document_name']} "
                    f"({result['chunks_created']} chunk(s))."
                )
            except httpx.HTTPStatusError as error:
                detail = error.response.json().get("detail", "Unknown upload error.")
                st.error(detail)
            except httpx.RequestError:
                st.error("Cannot reach the API. Start FastAPI on port 8000.")

    if st.session_state.indexed_documents:
        st.divider()
        st.subheader("This session's documents")

        for document in st.session_state.indexed_documents:
            name_column, delete_column = st.columns([4, 1])

            with name_column:
                st.caption(f"📄 {document['name']}")

            with delete_column:
                if st.button("Delete", key=f"delete-{document['id']}"):
                    try:
                        response = httpx.delete(
                            f"{API_URL}/documents/{document['id']}",
                            timeout=30.0,
                        )
                        response.raise_for_status()
                        st.session_state.indexed_documents = [
                            item
                            for item in st.session_state.indexed_documents
                            if item["id"] != document["id"]
                        ]
                        st.rerun()
                    except httpx.HTTPStatusError as error:
                        detail = error.response.json().get(
                            "detail", "Could not delete document."
                        )
                        st.error(detail)
                    except httpx.RequestError:
                        st.error("Cannot reach the API.")

    st.divider()
    if st.button("Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.caption(
        "Uploaded originals are removed after indexing. "
        "Searchable chunks stay local."
    )

st.markdown(
    """
    <div class="hero">
        <h1>📚 Enterprise Knowledge Assistant by Debanjan Dutta</h1>
        <p>Ask precise questions about your uploaded internal documents.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

        if message["role"] == "assistant" and message.get("sources"):
            with st.expander(f"Sources ({len(message['sources'])})"):
                for source in message["sources"]:
                    st.markdown(
                        (
                            '<div class="source-card">'
                            f"<strong>{escape(source['document_name'])}</strong>"
                            f" — chunk {source['chunk_index']}<br><br>"
                            f"{escape(source['excerpt'])}"
                            "</div>"
                        ),
                        unsafe_allow_html=True,
                    )

question = st.chat_input("Ask a question about your documents...")

if question:
    st.session_state.messages.append({"role": "user", "content": question})

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Searching your knowledge base..."):
            try:
                response = httpx.post(
                    f"{API_URL}/questions",
                    json={"question": question,"history": [{"role": message["role"], "content": message["content"]}for message in st.session_state.messages[:-1][-6:]],
                    },
                    timeout=120.0,
                )
                response.raise_for_status()
                result = response.json()

                st.markdown(result["answer"])

                if result["sources"]:
                    with st.expander(f"Sources ({len(result['sources'])})"):
                        for source in result["sources"]:
                            st.markdown(
                                (
                                    '<div class="source-card">'
                                    f"<strong>{escape(source['document_name'])}</strong>"
                                    f" — chunk {source['chunk_index']}<br><br>"
                                    f"{escape(source['excerpt'])}"
                                    "</div>"
                                ),
                                unsafe_allow_html=True,
                            )

                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": result["answer"],
                        "sources": result["sources"],
                    }
                )
            except httpx.HTTPStatusError as error:
                detail = error.response.json().get("detail", "Unknown question error.")
                st.error(detail)
            except httpx.RequestError:
                st.error("Cannot reach the API. Start FastAPI on port 8000.")