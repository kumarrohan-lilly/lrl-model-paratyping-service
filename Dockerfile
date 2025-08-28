FROM python:3.11

COPY requirements.txt /requirements.txt

RUN pip install -r /requirements.txt

WORKDIR /api/
COPY ./app /api/app

CMD [ "gunicorn", "app.main:app", "--bind", "0.0.0.0:8080", "--timeout", "3000", "-w", "1", "-k", "uvicorn.workers.UvicornWorker"]
