# The API for the public demo, on Cloud Run (see docs/deploy.md). Local use doesn't need it.
FROM python:3.12-slim

# FluidSynth renders the phrase as audio for the download
RUN apt-get update \
    && apt-get install -y --no-install-recommends libfluidsynth3 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY scripts/download_data.py ./scripts/
# Editable, like in development, so the package finds data/ next to src/
RUN pip install --no-cache-dir -e .

# Corpora, SoundFont and face model are fetched from their sources while building the image (they
# are not in the repository), and the Bach chorales are parsed once into data/cache
RUN python scripts/download_data.py \
    && python -c "from mezzanine.api.app import train; from mezzanine.generator.corpus import STYLES; [train(s) for s in STYLES]"

ENV MEZZANINE_PUBLIC_DEMO=1
# Firebase Hosting forwards /api/** here without removing the prefix; the app removes it
ENV MEZZANINE_PATH_PREFIX=/api
CMD ["sh", "-c", "exec uvicorn mezzanine.api.app:app --host 0.0.0.0 --port ${PORT:-8080}"]
