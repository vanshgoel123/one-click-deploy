from worker import celery_app
from config import DOCKER_IMAGE, K8S_DEPLOYMENT_FILE,K8S_SERVICE_FILE, BASE_DIR
import subprocess

@celery_app.task(bind=True)
def deploy_app(self):
    try:
        # STEP 1: Build Docker Image
        self.update_state(state="Building")
        subprocess.run(["docker","build","-t", DOCKER_IMAGE,BASE_DIR],check=True)
        # STEP 2: Apply Deployment and Service
        self.update_state(state="Deploying")
        subprocess.run(["kubectl","apply","-f", K8S_DEPLOYMENT_FILE],check=True)
        subprocess.run(["kubectl","apply","-f", K8S_SERVICE_FILE],check=True)
        
        return {"status": "success", "message": "Application deployed successfully"}
    except Exception as e:
        return {"status": "failure", "error": str(e)}