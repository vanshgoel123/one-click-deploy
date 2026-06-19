import os 
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__),"../../phase1-basic-deployment"))
REDIS_URL = "redis://localhost:6379/0"
DOCKER_IMAGE = "railway:latest"