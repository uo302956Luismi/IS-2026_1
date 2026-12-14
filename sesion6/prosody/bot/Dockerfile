FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir wheel slixmpp==1.8.6

COPY bot.py /app/bot.py

CMD ["python", "-u", "bot.py"]
