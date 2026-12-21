FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    FASTEMBED_CACHE=/app/.cache/fastembed

WORKDIR /app

COPY requirements.txt .

# Skip the heavy PyTorch stack and packages the API never imports.
# Anything the app does need is still pulled in by pip as a dependency.
RUN grep -viE '^(torch|torchvision|torchaudio|triton|nvidia-[a-z0-9-]+|sentence-transformers|transformers|langchain-huggingface|streamlit|altair|pydeck|ipython|ipython_pygments_lexers|jedi|parso|pexpect|ptyprocess|prompt_toolkit|wcwidth|traitlets|matplotlib-inline|stack-data|asttokens|executing|pure_eval|pandas|pyarrow|scikit-learn|scipy|joblib|threadpoolctl|sympy|mpmath|networkx|argon2-cffi|argon2-cffi-bindings|pwdlib)([=<>~ ]|$)' requirements.txt > /tmp/requirements.txt \
    && pip install -r /tmp/requirements.txt \
    && pip install fastembed python-multipart pypdf

# Bake the embedding model into the image so cold starts don't download it
RUN python -c "from fastembed import TextEmbedding; TextEmbedding(model_name='sentence-transformers/all-MiniLM-L6-v2', cache_dir='/app/.cache/fastembed')"

COPY . .

EXPOSE 8080
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
