# Production forecast image: GRIB in → paraglidable_flyability OM out.
# Build from repo root: docker build -f deploy/Dockerfile -t paraglidable-forecast .

FROM tensorflow/tensorflow:2.15.0

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
  && apt-get install -y --no-install-recommends \
    libeccodes0 \
    libeccodes-dev \
    libgfortran5 \
  && rm -rf /var/lib/apt/lists/*

WORKDIR /app/neural_network

COPY neural_network/requirements-openmeteo.txt /tmp/requirements-openmeteo.txt
RUN pip install --no-cache-dir -r /tmp/requirements-openmeteo.txt \
  && pip install --no-cache-dir pygrib \
  && rm /tmp/requirements-openmeteo.txt

COPY neural_network/ /app/neural_network/

RUN python -c "\
from inc.forecast_om_core import run_cells_inference, process_forecast_day; \
from inc.grib_downloader import ensure_forecast_day_gribs; \
print('import ok')"

ENV PYTHONUNBUFFERED=1
ENV DATA_SPATIAL_DIRECTORY=/workspace/data_spatial/
ENV PARAGLIDABLE_GRIB_CACHE=/workspace/cache/grib
ENV PARAGLIDABLE_LAST_RUN_DIR=/workspace/cache/run_markers
ENV PARAGLIDABLE_BBOX=full
ENV PARAGLIDABLE_OUTPUT_MODE=minimal

CMD ["python", "forecast_om.py", "--bbox", "full", "--max-days", "10", "--output-mode", "minimal"]
