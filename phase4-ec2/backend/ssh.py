import paramiko


def run_command(ip, key_path, command):
    key = paramiko.RSAKey.from_private_key_file(key_path)

    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(hostname=ip, username="ubuntu", pkey=key)

    stdin, stdout, stderr = ssh.exec_command(command)
    exit_code = stdout.channel.recv_exit_status()

    out = stdout.read().decode()
    err = stderr.read().decode()

    ssh.close()

    if exit_code != 0:
        err = f"exit_code={exit_code} | {err}"

    return out, err