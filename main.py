import os
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from tensorboard.backend.event_processing.event_accumulator import EventAccumulator

app = FastAPI(title="tb-reader-service")

BASE_DIR = Path(os.environ.get("TB_BASE_DIR", "/home/work/llm_auto_verification/experiment_runs"))
TB_SUBDIR = os.environ.get("TB_SUBDIR", "tensorboard/rank_0")

_event_accumulator_cache: dict[str, EventAccumulator] = {}


def get_event_accumulator(ais_run_id: str) -> Optional[EventAccumulator]:
    if ais_run_id in _event_accumulator_cache:
        return _event_accumulator_cache[ais_run_id]

    logdir = BASE_DIR / ais_run_id / TB_SUBDIR
    if not logdir.exists():
        return None

    try:
        ea = EventAccumulator(str(logdir))
        ea.Reload()
    except Exception:
        return None

    _event_accumulator_cache[ais_run_id] = ea
    return ea


@app.get("/api/tb/{ais_run_id}/tags")
async def get_tags(ais_run_id: str):
    ea = get_event_accumulator(ais_run_id)
    if ea is None:
        raise HTTPException(status_code=404, detail=f"No tensorboard data found for run {ais_run_id}")
    return {"run_id": ais_run_id, "scalars": ea.Tags().get("scalars", [])}


@app.get("/api/tb/{ais_run_id}/scalars")
async def get_scalars(ais_run_id: str, tag: Optional[list[str]] = Query(None)):
    ea = get_event_accumulator(ais_run_id)
    if ea is None:
        raise HTTPException(status_code=404, detail=f"No tensorboard data found for run {ais_run_id}")

    all_tags = ea.Tags().get("scalars", [])
    selected = tag if tag else all_tags

    result: dict[str, list[dict]] = {}
    for t in selected:
        if t not in all_tags:
            continue
        events = ea.Scalars(t)
        result[t] = [
            {"step": e.step, "value": e.value, "wall_time": e.wall_time}
            for e in events
        ]

    return {"run_id": ais_run_id, "scalars": result}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8090, reload=False)
