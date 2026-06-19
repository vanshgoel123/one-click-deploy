import boto3
from config import *
import os

ec2_client = boto3.client(
    "ec2",
    region_name=REGION,
    aws_access_key_id=AWS_ACCESS_KEY,
    aws_secret_access_key=AWS_SECRET_KEY
)

ec2_resource = boto3.resource(
    "ec2",
    region_name=REGION,
    aws_access_key_id=AWS_ACCESS_KEY,
    aws_secret_access_key=AWS_SECRET_KEY
)


# 🔹 Create Key Pair
def create_key_pair():
    key_name = "autodevops-key"
    key_pair = ec2_client.create_key_pair(KeyName=key_name)
    key_path = f"{key_name}.pem"

    with open(key_path, "w") as f:
        f.write(key_pair["KeyMaterial"])

    os.chmod(key_path, 0o400)

    return key_name, key_path


# 🔹 Create Security Group
def create_security_group():
    response = ec2_client.create_security_group(
        GroupName="autodevops-sg",
        Description="Allow SSH and HTTP"
    )

    sg_id = response["GroupId"]

    ec2_client.authorize_security_group_ingress(
        GroupId=sg_id,
        IpPermissions=[
            {
                "IpProtocol": "tcp",
                "FromPort": 22,
                "ToPort": 22,
                "IpRanges": [{"CidrIp": "0.0.0.0/0"}],
            },
            {
                "IpProtocol": "tcp",
                "FromPort": 80,
                "ToPort": 80,
                "IpRanges": [{"CidrIp": "0.0.0.0/0"}],
            },
        ],
    )

    return sg_id


# 🔹 Create EC2
def create_ec2():
    key_name, key_path = create_key_pair()
    sg_id = create_security_group()

    instance = ec2_resource.create_instances(
        ImageId=AMI_ID,
        InstanceType=INSTANCE_TYPE,
        KeyName=key_name,
        SecurityGroupIds=[sg_id],
        MinCount=1,
        MaxCount=1,
    )[0]

    instance.wait_until_running()
    instance.reload()

    return instance.public_ip_address, key_path