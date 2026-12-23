# RealRobotOwners — Unitree `UniStore` / Unitree Explore App

Dockerized Unitree application following the official [`unitreerobotics/unitree-app-templates`](https://github.com/unitreerobotics/unitree-app-templates) specification for **Unitree Go2 and G1** owners.

## Why It Fits UniStore Cleanly
- **Zero hardware permissions (`permissions: []`):** Does not touch motors or cameras, making UniStore safety review fast and frictionless.
- **Zero external Python dependencies:** Uses pure Python 3 stdlib (`http.server` + `urllib.request`) inside `image/sdk2_cpp_py:latest` on **port 80**.
- **Strict opt-in guardrails:** Zero telemetry; submits to `POST https://realrobotowners.com/api/reviews/submit` (`source_agent: "UniStoreSkill"`) only when the owner checks the explicit confirmation box.

## Local Smoke Test

```bash
PORT=8099 RRO_STATE_PATH=/tmp/rro_unitree_test.json python3 ./app/server.py
# Open http://localhost:8099 in a browser
```

## Build Upload Tarball for UniStore Developer Center

```bash
./package.sh
# Produces: dist/unitree_realrobotowners_review.tar.gz
```

Upload `dist/unitree_realrobotowners_review.tar.gz` in the **Unitree UniStore Developer Center** (`unistore.unitree.com`). Once live, add `skillLink` to `unitree-g1` and `unitree-go2` in `site/src/data/site.ts`.
