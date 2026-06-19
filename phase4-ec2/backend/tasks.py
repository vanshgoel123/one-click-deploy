from worker import celery_app
from aws import create_ec2
from ssh import run_command
from config import DOCKER_IMAGE
import subprocess
import time


@celery_app.task(bind=True)
def deploy_app(self):
    try:
        print("🚀 Step 1: Creating EC2...")
        ip, key_path = create_ec2()

        print("⏳ Step 2: Waiting for EC2 to be ready...")
        time.sleep(40)  # slightly increased for stability

        print("🐳 Step 3: Building Docker image...")
        subprocess.run(
            ["docker", "build", "-t", DOCKER_IMAGE, "../"],
            check=True
        )

        print("📦 Step 4: Pushing Docker image...")
        subprocess.run(
            ["docker", "push", DOCKER_IMAGE],
            check=True
        )

        print("⚙️ Step 5: Installing Docker on EC2...")

        setup_cmd = """
        sudo apt update -y &&
        sudo apt install docker.io -y &&
        sudo systemctl start docker &&
        sudo systemctl enable docker &&
        sudo usermod -aG docker ubuntu
        """

        out, err = run_command(ip, key_path, setup_cmd)

        if err.strip():
            raise Exception(f"Setup Error: {err}")

        print("🚀 Step 6: Deploying App...")

        deploy_cmd = f"""
        sudo docker pull {DOCKER_IMAGE} &&
        sudo docker rm -f railway || true &&
        sudo docker run -d --name railway -p 80:5000 {DOCKER_IMAGE}
        """

        out, err = run_command(ip, key_path, deploy_cmd)

        if err.strip():
            raise Exception(f"Deploy Error: {err}")

        print("✅ Deployment Successful")

        return {
            "status": "SUCCESS",
            "url": f"http://{ip}"
        }

    except Exception as e:
        print("❌ ERROR:", str(e))
        return {
            "status": "FAILED",
            "error": str(e)
        }