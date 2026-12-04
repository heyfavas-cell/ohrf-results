# P0g arm P: PhasePoly at commit 03c278fe522bd509e4a3c9ba814c0e09239a4279 (github.com/ruadapt/PhasePoly), step 0.1, 2026-12-01.
# Base pinned by digest; PhasePoly's own pinned requirements.txt; no network at run time (run with --network none).
FROM python@sha256:7032841967d07aa3353905945dc186901c89b6b319c61425f4439f677a4a8a34
ENV PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /opt/phasepoly
COPY phasepoly/ /opt/phasepoly/
RUN rm -rf .git && pip install -r requirements.txt \
 && python -c "from src.phasepoly import phasepoly_synthesize; print('phasepoly ok')"
RUN useradd -m runner
USER runner
LABEL ohrf.arm="P" ohrf.phasepoly.commit="03c278fe522bd509e4a3c9ba814c0e09239a4279"
