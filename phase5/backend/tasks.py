from worker import celery_app
from aws import create_ec2
from ssh import run_command
from config import DOCKER_USERNAME
from models import save_app
import subprocess, uuid

@celery_app.task(bind=True)
def deploy_app(self, repo_url):
    try:
        app_id = str(uuid.uuid4())[:6]
        folder = f"/tmp/app-{app_id}"
        # CLone the repo
        self.update_state(state="PROGRESS", meta={"step": "Cloning repo..."})
        subprocess.run(["git", "clone", repo_url, folder], check=True)
        
        # Check Dockerfile
        import os
        if not os.path.exists(f"{folder}/Dockerfile"):
            self.update_state(state="PROGRESS", meta={"step": "Dockerfile missing in repo"})
            return {"error": "Dockerfile missing in repo"}
        # Build the image
        image = f"{DOCKER_USERNAME}/railway:{app_id}"
        
        self.update_state(state="PROGRESS", meta={"step": "Building Docker image"})
        subprocess.run(["docker", "build", "-t", image, folder], check=True)
        # Push the image
        self.update_state(state="PROGRESS", meta={"step": "Pushing Docker image"})
        subprocess.run(["docker", "push", image], check=True)
        
        # create ec2
        self.update_state(state="PROGRESS", meta={"step": "Creating EC2"})
        ip, key_path, instance_id = create_ec2(app_id)
        
        # Setup EC2 
        run_command(ip, key_path, "sudo apt update -y && sudo apt install docker.io -y && sudo systemctl start docker && sudo systemctl enable docker && sudo usermod -aG docker ubuntu")
        
        # Deploy app
        cmd = f"""
        docker pull {image} &&
        docker run -d -p 80:5000 --name app-{app_id} {image}
        """
        self.update_state(state="PROGRESS", meta={"step": "Deploying app"})
        run_command(ip, key_path, cmd)
        
        url = f"http://{ip}"
        
        # Save to DB
        save_app(app_id, repo_url, url, instance_id)
        return {"app_id": app_id, "url": url}
    
    except Exception as e:
        print(f"Error: {e}")
        return {"error": str(e)}
        
        