from fastapi import FastAPI
from fastapi import HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from celery.result import AsyncResult
from worker import celery_app
from tasks import deploy_app
from models import get_apps , init_db, update_status
from cleanup import delete_instance


app = FastAPI()

init_db()
app.mount("/static", StaticFiles(directory="../frontend"), name="static")


@app.get("/")
def home():
    return FileResponse("../frontend/index.html")

@app.get("/dashboard")
def dashboard():
    return FileResponse("../frontend/dashboard.html")

@app.post("/deploy")
def deploy(repo_url: str):
    task = deploy_app.delay(repo_url)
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