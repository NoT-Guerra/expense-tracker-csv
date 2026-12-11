FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .
COPY profiles ./profiles
COPY rules.yaml ./
COPY scripts ./scripts
# Mount a folder on /data to keep the database and reports outside the container
VOLUME ["/data"]
ENTRYPOINT ["expenses"]
CMD ["--help"]
