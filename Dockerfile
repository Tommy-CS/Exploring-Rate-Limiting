FROM python:3.11-slim

WORKDIR /app

COPY Template.py .

RUN pip install aiohttp requests

ENTRYPOINT ["python3", "Template.py"]
