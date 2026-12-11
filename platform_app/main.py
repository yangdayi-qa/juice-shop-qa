from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from platform_app.db import DEFAULT_DB_PATH, create_run, get_run, init_db, list_runs
from platform_app.runner import ALLOWED_MARKERS, execute_pytest_run
from utils.ai_diagnose import diagnose_test_log

STATIC_DIR = Path(__file__).resolve().parent / "static"

# 可在单元测试中被 monkeypatch 替换为临时 SQLite 路径
DB_PATH: Path = DEFAULT_DB_PATH


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    init_db(DB_PATH)
    yield


app = FastAPI(
    title="juice-shop-qa 测试执行与质量看板平台",
    version="1.0.0",
    lifespan=lifespan,
)


class TriggerRunRequest(BaseModel):
    marker: str = "all"


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return (STATIC_DIR / "index.html").read_text(encoding="utf-8")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "juice-shop-qa-platform"}


@app.get("/api/runs")
def api_list_runs(limit: int = 20) -> dict[str, Any]:
    return {"runs": list_runs(limit=limit, db_path=DB_PATH)}


@app.get("/api/runs/{run_id}")
def api_get_run(run_id: int) -> dict[str, Any]:
    record = get_run(run_id, db_path=DB_PATH)
    if not record:
        raise HTTPException(status_code=404, detail=f"执行记录 #{run_id} 不存在")
    return record


@app.post("/api/runs/{run_id}/diagnose")
def api_diagnose_run(run_id: int) -> dict[str, Any]:
    """AI + 规则双引擎一键诊断某次构建的日志根因"""
    record = get_run(run_id, db_path=DB_PATH)
    if not record:
        raise HTTPException(status_code=404, detail=f"执行记录 #{run_id} 不存在")
    diagnosis = diagnose_test_log(record.get("log_output", ""))
    return {"run_id": run_id, "diagnosis": diagnosis}


@app.post("/api/runs", status_code=202)
def api_trigger_run(req: TriggerRunRequest, background_tasks: BackgroundTasks) -> dict[str, Any]:
    if req.marker not in ALLOWED_MARKERS:
        raise HTTPException(
            status_code=400,
            detail=f"非法测试标签 '{req.marker}'，仅允许: {sorted(ALLOWED_MARKERS)}",
        )

    run_id = create_run(marker=req.marker, db_path=DB_PATH)
    background_tasks.add_task(execute_pytest_run, run_id, req.marker, DB_PATH)
    return {"run_id": run_id, "marker": req.marker, "status": "running"}
