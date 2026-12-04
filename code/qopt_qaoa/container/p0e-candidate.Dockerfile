# P0g arm C: the P0e candidate's environment, pinned as in spikes/qopt_qaoa/frozen.py TOOL_PINS (mqt.qcec is not needed:
# outputs are checked outside the container by the QSymb re-test grader).
# Built once with network; every run uses --network none and mounts the repository read-only at /repo.
#   docker build -t ohrf-p0g-armc:p0e-pins -f spikes/qopt_qaoa/container/p0e-candidate.Dockerfile spikes/qopt_qaoa/container
FROM python:3.12-slim
RUN pip install --no-cache-dir qiskit==2.5.2 pytket==2.18.4 pyzx==0.10.7 networkx==3.7 psutil==7.2.2 numpy \
 && pip freeze > /pip-freeze.txt
WORKDIR /repo
