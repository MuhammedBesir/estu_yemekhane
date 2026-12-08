FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOST=0.0.0.0 PORT=5055 YEMEKHANE_DATA=/data TZ=Europe/Istanbul
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -u 1000 -m app && mkdir /data && chown app /data
COPY estu.py app.py ui.py sablonlar.py run.py ./
USER app
VOLUME /data
EXPOSE 5055
HEALTHCHECK --interval=60s --timeout=5s CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:5055/app.css')"
CMD ["python", "run.py"]
