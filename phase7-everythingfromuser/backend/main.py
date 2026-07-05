import logging
from pathlib import Path
from time import time
from typing import Optional
from urllib.parse import urlparse

from celery.result import AsyncResult
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from cleanup import delete_instance
from config import (
    ALLOWED_REPO_HOSTS,
    DELETE_RATE_LIMIT_PER_MINUTE,
    DEPLOY_API_TOKEN,
    DEPLOY_RATE_LIMIT_PER_MINUTE,
)
from models import get_apps, init_db, update_status
from tasks import deploy_app
from worker import celery_app


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR.parent / "frontend"
_REQUEST_LOG: dict[str, list[float]] = {}

init_db()
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


class DeployRequest(BaseModel):
    repo_url: str = Field(min_length=20, max_length=300)
    aws_key: Optional[str] = Field(default=None, max_length=128)
    aws_secret: Optional[str] = Field(default=None, max_length=128)
    backend_port: Optional[int] = Field(default=None, ge=1, le=65535)
    frontend_port: Optional[int] = Field(default=None, ge=1, le=65535)
    backend_dockerfile: Optional[str] = Field(default=None, max_length=20000)
    frontend_dockerfile: Optional[str] = Field(default=None, max_length=20000)

    @field_validator("repo_url")
    @classmethod
    def validate_repo_url(cls, value: str) -> str:
        parsed = urlparse(value)
        host = (parsed.hostname or "").lower()
        if parsed.scheme != "https":
            raise ValueError("Repository URL must use HTTPS")
        if host not in ALLOWED_REPO_HOSTS:
            raise ValueError("Repository host is not allowed")
        if "/" not in parsed.path.strip("/"):
            raise ValueError("Repository URL must include owner and repository")
        return value


class DeleteRequest(BaseModel):
    aws_key: Optional[str] = Field(default=None, max_length=128)
    aws_secret: Optional[str] = Field(default=None, max_length=128)


def _enforce_rate_limit(client_ip: str, limit_per_minute: int) -> None:
    now = time()
    timestamps = _REQUEST_LOG.get(client_ip, [])
    timestamps = [ts for ts in timestamps if now - ts < 60]
    if len(timestamps) >= limit_per_minute:
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Please retry in a minute.")
    timestamps.append(now)
    _REQUEST_LOG[client_ip] = timestamps


def require_api_token(x_api_token: Optional[str] = Header(default=None)) -> None:
    if DEPLOY_API_TOKEN and x_api_token != DEPLOY_API_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid API token")

@app.get("/")
def home():
    return FileResponse(FRONTEND_DIR / "index.html")

@app.get("/dashboard")
def dashboard():
    return FileResponse(FRONTEND_DIR / "dashboard.html")


@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/deploy")
def deploy(payload: DeployRequest, request: Request, _: None = Depends(require_api_token)):
    _enforce_rate_limit(request.client.host if request.client else "unknown", DEPLOY_RATE_LIMIT_PER_MINUTE)

    backend_df = (payload.backend_dockerfile or "").strip()
    frontend_df = (payload.frontend_dockerfile or "").strip()

    if not backend_df and not frontend_df:
        raise HTTPException(status_code=400, detail="Provide at least one Dockerfile")

    if backend_df and payload.backend_port is None:
        raise HTTPException(status_code=400, detail="Backend port is required when backend Dockerfile is provided")

    if frontend_df:
        if payload.frontend_port is not None and payload.frontend_port != 80:
            raise HTTPException(status_code=400, detail="Frontend port must be 80")
        frontend_port = 80
    else:
        frontend_port = None

    task = deploy_app.delay(
        payload.repo_url,
        payload.aws_key,
        payload.aws_secret,
        payload.backend_port,
        frontend_port,
        backend_df,
        frontend_df
    )
    return {"task_id": task.id}

@app.get("/status/{task_id}")
def status(task_id: str):
    res = AsyncResult(task_id, app=celery_app)
    result = res.result
    if isinstance(result, Exception):
        result = str(result)
    return {
        "state": res.state,
        "result": result,
        "meta": res.info
    }


@app.get("/apps")
def apps():
    return {"apps": get_apps()}

@app.delete("/delete/{instance_id}")
def delete(
    instance_id: str,
    request: Request,
    payload: Optional[DeleteRequest] = None,
    _: None = Depends(require_api_token),
):
    _enforce_rate_limit(request.client.host if request.client else "unknown", DELETE_RATE_LIMIT_PER_MINUTE)

    if not instance_id.startswith("i-"):
        raise HTTPException(status_code=400, detail="Invalid EC2 instance ID")

    aws_key = payload.aws_key if payload else None
    aws_secret = payload.aws_secret if payload else None

    try:
        delete_instance(instance_id, aws_key=aws_key, aws_secret=aws_secret)
    except Exception as e:
        logger.exception("Instance cleanup failed for %s", instance_id)
        raise HTTPException(status_code=500, detail=f"Cleanup failed: {str(e)}")
    update_status(instance_id, "DELETED")
    return {"message": f"Instance {instance_id} deletion initiated."}