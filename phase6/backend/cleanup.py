import boto3
from config import REGION


def full_cleanup(instance_id, key_name, sg_id, key_path, aws_key, aws_secret):
    ec2 = boto3.client(
        "ec2",
        region_name=REGION,
        aws_access_key_id=aws_key,
        aws_secret_access_key=aws_secret,
    )

    if instance_id:
        ec2.terminate_instances(InstanceIds=[instance_id])
    if key_name:
        ec2.delete_key_pair(KeyName=key_name)
    if sg_id:
        ec2.delete_security_group(GroupId=sg_id)

    import os
    if key_path and os.path.exists(key_path):
        os.remove(key_path)


def delete_instance(instance_id):
    ec2 = boto3.client("ec2", region_name=REGION)
    ec2.terminate_instances(InstanceIds=[instance_id])