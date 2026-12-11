# F12 — Container, deployment and documentation

- Multi-stage Dockerfile (Node build, then Python 3.12 slim) running as a non-root user.
- CI builds the image and runs `scripts/smoke.sh` against the container.
- `render.yaml` for a demo with 20×20 limits. Not deployed.
- Scripts: smoke test, benchmark, enumeration cross-check, third-party licence list.
- Documentation set linked from the README.
