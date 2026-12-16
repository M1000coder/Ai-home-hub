FROM python:3.12-slim
WORKDIR /app
COPY . /app
RUN useradd --create-home hub && mkdir -p /app/data && chown -R hub:hub /app
USER hub
EXPOSE 8765
# For LAN access set AI_HOME_HUB_TOKEN and put TLS/VPN in front. Default command stays local inside the container.
CMD ["python3", "hub.py", "serve", "--host", "127.0.0.1", "--port", "8765"]
