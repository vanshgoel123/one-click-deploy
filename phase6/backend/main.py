from fastapi import FastAPI
from fastapi import HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from celery.result import AsyncResult
from pydantic import BaseModel
from worker import celery_app
from tasks import deploy_app
from models import get_apps , init_db, update_status
from cleanup import delete_instance


app = FastAPI()

init_db()
app.mount("/static", StaticFiles(directory="../frontend"), name="static")


class DeployRequest(BaseModel):
    repo_url: str
    aws_key: str
    aws_secret: str
    dockerfile_text: str | None = None


@app.get("/")
def home():
    return FileResponse("../frontend/index.html")

@app.get("/dashboard")
def dashboard():
    return FileResponse("../frontend/dashboard.html")

@app.post("/deploy")
def deploy(payload: DeployRequest):
    task = deploy_app.delay(
        payload.repo_url,
        payload.aws_key,
        payload.aws_secret,
        payload.dockerfile_text,
    )
    return {"task_id": task.id}

@app.get("/status/{task_id}")
def status(task_id: str):
    res = AsyncResult(task_id, app=celery_app)
    return {
        "state": res.state,
        "result": res.result,
        "meta": res.info
    }


@app.get("/apps")
def apps():
    return {"apps": get_apps()}

@app.delete("/delete/{instance_id}")
def delete(instance_id: str):
    if not instance_id.startswith("i-"):
        raise HTTPException(status_code=400, detail="Invalid EC2 instance ID")
    delete_instance(instance_id)
    update_status(instance_id, "DELETED")
    return {"message": f"Instance {instance_id} deletion initiated."}