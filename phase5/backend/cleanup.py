from aws import ec2_client

def delete_instance(instance_id):
    ec2_client.terminate_instances(InstanceIds=[instance_id])