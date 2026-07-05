import os
from ipaddress import ip_network


REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
DOCKER_USERNAME = os.getenv("DOCKER_USERNAME", "")

AWS_ACCESS_KEY = os.getenv("AWS_ACCESS_KEY", "").strip()
AWS_SECRET_KEY = os.getenv("AWS_SECRET_KEY", "").strip()
REGION = os.getenv("AWS_REGION", "us-east-1")

DEPLOY_API_TOKEN = os.getenv("DEPLOY_API_TOKEN", "").strip()
ALLOWED_REPO_HOSTS = tuple(
	host.strip().lower()
	for host in os.getenv("ALLOWED_REPO_HOSTS", "github.com").split(",")
	if host.strip()
)

SSH_ALLOWED_CIDR = os.getenv("SSH_ALLOWED_CIDR", "0.0.0.0/0").strip()
APP_ALLOWED_CIDR = os.getenv("APP_ALLOWED_CIDR", "0.0.0.0/0").strip()

DEPLOY_RATE_LIMIT_PER_MINUTE = int(os.getenv("DEPLOY_RATE_LIMIT_PER_MINUTE", "5"))
DELETE_RATE_LIMIT_PER_MINUTE = int(os.getenv("DELETE_RATE_LIMIT_PER_MINUTE", "10"))

AMI_ID = os.getenv("AMI_ID", "ami-0ec10929233384c7f")  # Ubuntu
INSTANCE_TYPE = os.getenv("INSTANCE_TYPE", "t3.micro")
ROOT_VOLUME_SIZE_GB = int(os.getenv("ROOT_VOLUME_SIZE_GB", "30"))


# Fail fast for malformed networking configuration.
ip_network(SSH_ALLOWED_CIDR)
ip_network(APP_ALLOWED_CIDR)
