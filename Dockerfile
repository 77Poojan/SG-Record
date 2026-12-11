FROM python:3.12-slim
ENV PYTHONUNBUFFERED 1

RUN rm -rf /var/lib/apt/lists/*

RUN apt-get update \
    && pip install --no-cache-dir --upgrade pip

WORKDIR /sg_backend
COPY ./requirements.txt /sg_backend
RUN pip install --no-cache-dir --requirement /sg_backend/requirements.txt
COPY . /sg_backend

EXPOSE 9000