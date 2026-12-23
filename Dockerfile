FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY s3_backup ./s3_backup

# Run as a non-root user. Pass AWS credentials via environment variables
# or an IAM role at runtime — never bake them into the image.
RUN useradd --create-home appuser
USER appuser

ENTRYPOINT ["python", "-m", "s3_backup"]
CMD ["--help"]
