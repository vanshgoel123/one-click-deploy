from fastapi import FastAPI
from tasks import deploy_app
from celery.result import AsyncResult
from worker import celery_app

app = FastAPI()

@app.get("/")
def home():
    return {"message": "Welcome to the Auto DevOps Deployment API"}

@app.post("/deploy")
def deploy():
    task = deploy_app.delay()
    return {
        "task_id": task.id,
        "status": "Deployment initiated"
    }
    
@app.get("/status/{task_id}")
def get_status(task_id: str):
    result = AsyncResult(task_id, app=celery_app)
    return {
        "task_id": task_id,
        "state": result.state,
        "result": str(result.result) 
    }