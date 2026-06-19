from worker import celery_app
from utils import generate_app_name, generate_files
from config import DOCKER_IMAGE, BASE_DIR
import subprocess

@celery_app.task
def deploy_app():
    try:
        subprocess.run(
            ["docker", "build", "-t", DOCKER_IMAGE, BASE_DIR],
            check=True
        )
        app_name = generate_app_name()
        files = generate_files(app_name)        
        for file in files:
            subprocess.run(["kubectl", "apply", "-f", file], check=True)
        
        return {
            "app_name": app_name,
            "status": "success",
            "url": f"http://{app_name}.127.0.0.1.nip.io"
        }
    except Exception as e:
        return {
            "status": "failure",
            "error": str(e)
        }