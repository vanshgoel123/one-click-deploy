async function deploy() {
    let repo = document.getElementById("repo").value.trim();
    let awsKey = document.getElementById("aws_key").value.trim();
    let awsSecret = document.getElementById("aws_secret").value.trim();
    let dockerfileText = document.getElementById("dockerfile").value;
    const dockerfileUpload = document.getElementById("dockerfile_upload");
    const status = document.getElementById("status");
    const result = document.getElementById("result");

    if (!repo) {
        status.innerText = "Enter a repository URL first";
        result.innerHTML = "";
        return;
    }

    if (!repo.startsWith("https://github.com/")) {
        status.innerText = "Only GitHub repositories are supported";
        result.innerHTML = "";
        return;
    }

    if (!awsKey || !awsSecret) {
        status.innerText = "AWS credentials are required";
        result.innerHTML = "";
        return;
    }

    if (!dockerfileText && dockerfileUpload && dockerfileUpload.files.length > 0) {
        dockerfileText = await dockerfileUpload.files[0].text();
    }

    status.innerText = "Deployment queued...";
    result.innerHTML = "";

    let res = await fetch("/deploy", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            repo_url: repo,
            aws_key: awsKey,
            aws_secret: awsSecret,
            dockerfile_text: dockerfileText || null,
        }),
    });
    let data = await res.json();

    if (!data.task_id) {
        status.innerText = "Could not start deployment";
        return;
    }

    check(data.task_id);
}

async function check(id) {
    let interval = setInterval(async () => {
        try {
            let res = await fetch("/status/" + id);
            let data = await res.json();
            const status = document.getElementById("status");
            const result = document.getElementById("result");

            if (data.meta && data.meta.step) {
                status.innerText = data.meta.step;
            }

            if (data.state === "PENDING") {
                status.innerText = "Waiting for worker...";
            }

            if (data.state === "STARTED") {
                status.innerText = "Deploying on infrastructure...";
            }

            if (data.state === "SUCCESS") {
                clearInterval(interval);

                if (data.result && data.result.url) {
                    status.innerText = "Deployment successful";
                    result.innerHTML = `<a href="${data.result.url}" target="_blank" rel="noopener noreferrer">${data.result.url}</a>`;
                } else {
                    status.innerText = "Deployment failed";
                    result.innerText = data.result && data.result.error ? data.result.error : "Unknown task error";
                }
            }

            if (data.state === "FAILURE") {
                clearInterval(interval);
                status.innerText = "Deployment failed";
                result.innerText = "Task failed on worker";
            }
        } catch (error) {
            clearInterval(interval);
            document.getElementById("status").innerText = "Network error while checking status";
        }
    }, 2000);
}