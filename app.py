import streamlit as st
import os

from src.ingest import ingest_pdf
from src.rag import ask_question


st.set_page_config(
    page_title="PDF Query AI",
    page_icon="📄",
    layout="wide"
)

st.title("📄 PDF Query AI")
st.subheader("Upload your PDF and ask anything about it")

st.write(
    "Powered by LangChain, HuggingFace, Astra DB and Groq"
)

uploaded_file = st.file_uploader(
    "Upload your PDF document",
    type=["pdf"]
)

if uploaded_file is not None:

    st.success(f"Uploaded: {uploaded_file.name}")

    if st.button("Process PDF"):

        with st.spinner("Processing your PDF..."):

            os.makedirs("data", exist_ok=True)

            pdf_path = os.path.join(
                "data",
                uploaded_file.name
            )

            with open(pdf_path, "wb") as f:
                f.write(uploaded_file.getbuffer())

            ingest_pdf(pdf_path)

            st.session_state["pdf_processed"] = True

        st.success("PDF processed successfully!")

    if st.session_state.get("pdf_processed", False):

        st.divider()

        st.subheader("Ask your PDF")

        question = st.text_input(
            "Enter your question"
        )

        if st.button("Get Answer"):

            if question:

                with st.spinner("Generating answer..."):

                    answer = ask_question(question)

                st.markdown("### Answer")
                st.write(answer)

            else:
                st.warning("Please enter a question.")
                