FROM python:3.12-slim

WORKDIR /app
COPY . /app

RUN pip install --no-cache-dir -r requirements.txt && \
    mkdir -p /tmp/izgiv-workspace

ENV IZGIV_MODE=web \
    BIND=0.0.0.0 \
    AUTO_SEND=0 \
    ALLOW_SHELL=0 \
    TASK_WORKER=1 \
    SELF_PING_INTERVAL_S=600 \
    FILE_ROOT=/tmp/izgiv-workspace

EXPOSE 8765
CMD ["sh", "-c", "python3 izgiv.py web --bind 0.0.0.0 --with-voice"]
