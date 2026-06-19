import os 
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__),"../../phase1-basic-deployment"))
REDIS_URL = "redis://localhost:6379/0"
DOCKER_IMAGE = "railway:latest"
K8S_DEPLOYMENT_FILE= "../k8s/deployment.yml"
K8S_SERVICE_FILE = "../k8s/service.yml"