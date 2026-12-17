FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY registry.json access_policies.yaml groups.yaml ./
COPY portal_host portal_host
COPY dashboards dashboards
COPY reports reports
COPY public public
RUN useradd --create-home portal
USER portal
EXPOSE 8080
CMD ["uvicorn", "portal_host.main:app", "--host", "0.0.0.0", "--port", "8080"]
