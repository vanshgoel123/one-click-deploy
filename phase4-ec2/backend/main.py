from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from celery.result import AsyncResult
from worker import celery_app
from tasks import deploy_app

app = FastAPI()

app.mount("/static", StaticFiles(directory="../frontend"), name="static")

@app.get("/")
def home():
    return FileResponse("../frontend/index.html")

@app.post("/deploy")
def deploy(repo_url: str):
    task = deploy_app.delay(repo_url)
    return {"task_id": task.id}

@app.get("/status/{task_id}")
def status(task_id: str):
    res = AsyncResult(task_id, app=celery_app)
    return {"state": res.state, "result": res.result}