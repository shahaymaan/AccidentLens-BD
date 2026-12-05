FROM python:3.12-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

RUN python -m pip install --no-cache-dir \
    numpy==2.5.5 \
    pandas==3.1.2 \
    scikit-learn==1.9.1 \
    matplotlib==3.11.2 \
    seaborn==0.13.2 \
    joblib==1.6.0

RUN python -m pip check