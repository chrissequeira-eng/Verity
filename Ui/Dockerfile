# Streamlit test UI image. Build context is the Ui folder.
FROM python:3.13-slim
WORKDIR /app
RUN pip install --no-cache-dir streamlit requests
COPY . /app
EXPOSE 8501
CMD ["streamlit", "run", "streamlit_app.py", "--server.port=8501", "--server.address=0.0.0.0"]
