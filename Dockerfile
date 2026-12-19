FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 SIGNAL_DB=/data/signaldesk.db
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home desk && mkdir /data && chown desk /data
COPY signaldesk/ signaldesk/
COPY playbooks/ playbooks/
COPY reports/offline.json reports/offline.json
USER desk
VOLUME ["/data"]
EXPOSE 8000
CMD ["python","-m","signaldesk","--host","0.0.0.0"]
