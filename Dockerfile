FROM python:3.11-slim

# Install ML dependencies at build time — not at runtime
RUN pip install --no-cache-dir scikit-learn==1.6.1

# Copy scripts into the image
COPY scripts/ /scripts/

# No default entrypoint — each Job specifies its own command
