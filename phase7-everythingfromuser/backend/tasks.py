import base64
import logging
import shlex
import traceback
import uuid
from urllib.parse import urlparse

from worker import celery_app
from aws import create_ec2
from ssh import run_command
from models import save_app
from cleanup import full_cleanup
from config import ALLOWED_REPO_HOSTS, AWS_ACCESS_KEY, AWS_SECRET_KEY


logger = logging.getLogger(__name__)


def _validate_repo_url(repo_url: str) -> None:
    parsed = urlparse(repo_url)
    if parsed.scheme != "https":
        raise ValueError("Repository URL must use HTTPS")
    if (parsed.hostname or "").lower() not in ALLOWED_REPO_HOSTS:
        raise ValueError("Repository host is not allowed")
    if "/" not in parsed.path.strip("/"):
        raise ValueError("Repository URL must include owner/repository")


def _b64(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode("ascii")

@celery_app.task(bind=True)
def deploy_app(self, repo_url, aws_key, aws_secret, b_port, f_port, b_df, f_df):
    instance_id = None
    key_name = None
    sg_id = None
    key_path = None
    effective_aws_key = aws_key or AWS_ACCESS_KEY
    effective_aws_secret = aws_secret or AWS_SECRET_KEY

    try:
        _validate_repo_url(repo_url)

        if not effective_aws_key or not effective_aws_secret:
            return {"error": "AWS credentials are required"}

        app_id = str(uuid.uuid4())[:6]
        logger.info("[DEPLOY %s] Deployment started for repo=%s", app_id, repo_url)

        b_df = (b_df or "").strip()
        f_df = (f_df or "").strip()
        logger.info("[DEPLOY %s] Backend requested=%s Frontend requested=%s", app_id, bool(b_df), bool(f_df))

        if not b_df and not f_df:
            return {"error": "Please provide at least one Dockerfile"}

        backend_port_for_sg = None
        if b_df:
            if not b_port:
                return {"error": "Backend port is required when backend Dockerfile is provided"}
            backend_port_for_sg = int(b_port)
            if backend_port_for_sg < 1 or backend_port_for_sg > 65535:
                return {"error": "Backend port must be in range 1-65535"}

        self.update_state(state="PROGRESS", meta={"step": "Creating EC2"})
        ip, key_path, instance_id, key_name, sg_id = create_ec2(
            app_id,
            effective_aws_key,
            effective_aws_secret,
            backend_port=backend_port_for_sg,
        )
        logger.info("[DEPLOY %s] EC2 ready instance_id=%s ip=%s", app_id, instance_id, ip)
        
        run_command(ip, key_path, "sudo apt update -y && sudo apt install -y docker.io git && sudo systemctl start docker && sudo systemctl enable docker && sudo usermod -aG docker ubuntu")
        
        self.update_state(state="PROGRESS", meta={"step": "Cloning repo and setting up"})
        cmd_lines = [
            "set -euo pipefail",
            f"git clone --depth 1 {shlex.quote(repo_url)} app",
            "cd app",
        ]
        
        if b_df:
            cmd_lines.append(
                f"printf %s {shlex.quote(_b64(b_df))} | base64 -d > Dockerfile.backend"
            )
            cmd_lines.append(
                "if [ -d backend ]; then APP_PATH=backend; "
                "elif [ -d Backend ]; then APP_PATH=Backend; "
                "else APP_PATH=.; fi"
            )
            cmd_lines.append(
                f"sudo docker build -t backend-{app_id} \"$APP_PATH\" -f Dockerfile.backend"
            )
            cmd_lines.append(
                f"sudo docker run -d --restart unless-stopped -p {backend_port_for_sg}:{backend_port_for_sg} backend-{app_id}"
            )
        
        if f_df:
            cmd_lines.append(
                f"printf %s {shlex.quote(_b64(f_df))} | base64 -d > Dockerfile.frontend"
            )
            cmd_lines.append(
                "if [ -d frontend ]; then WEB_PATH=frontend; "
                "elif [ -d Frontend ]; then WEB_PATH=Frontend; "
                "else WEB_PATH=.; fi"
            )
            cmd_lines.append(
                f"sudo docker build -t frontend-{app_id} \"$WEB_PATH\" -f Dockerfile.frontend"
            )
            cmd_lines.append(
                f"sudo docker run -d --restart unless-stopped -p 80:80 frontend-{app_id}"
            )

        self.update_state(state="PROGRESS", meta={"step": "Deploying app"})
        run_command(ip, key_path, "\n".join(cmd_lines))
        logger.info("[DEPLOY %s] Remote deployment completed", app_id)

        backend_url = f"http://{ip}:{backend_port_for_sg}" if b_df and backend_port_for_sg else None
        frontend_url = f"http://{ip}:80" if f_df else None
        url = frontend_url or backend_url or f"http://{ip}"
        logger.info("[DEPLOY %s] URLs backend=%s frontend=%s", app_id, backend_url, frontend_url)
        
        save_app(app_id, repo_url, url, instance_id)
        return {
            "app_id": app_id,
            "url": url,
            "backend_url": backend_url,
            "frontend_url": frontend_url,
            "instance_id": instance_id,
        }
    
    except Exception as e:
        logger.exception("Deployment failed")
        traceback.print_exc()
        if instance_id or key_name or sg_id or key_path:
            full_cleanup(instance_id, key_name, sg_id, key_path, effective_aws_key, effective_aws_secret)
        return {"error": str(e)}
        
        