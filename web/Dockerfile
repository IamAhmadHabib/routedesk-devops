FROM python:3.12-slim
WORKDIR /app
COPY web/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY common.py web/app.py web/index.html ./
ARG RELEASE=v1
ENV RELEASE=$RELEASE PYTHONDONTWRITEBYTECODE=1
USER 10001
EXPOSE 8080
CMD ["gunicorn","-b","0.0.0.0:8080","--threads","12","app:app"]
