async function deploy() {
    let repo = document.getElementById("repo").value;

    let res = await fetch("/deploy?repo_url=" + repo, { method: "POST" });
    let data = await res.json();

    check(data.task_id);
}

async function check(id) {
    let interval = setInterval(async () => {
        let res = await fetch("/status/" + id);
        let data = await res.json();

        if (data.state === "SUCCESS") {
            clearInterval(interval);

            document.getElementById("out").innerHTML =
                `<a href="${data.result.url}" target="_blank">${data.result.url}</a>`;
        }
    }, 3000);
}
document.getElementById("status").innerText = "🚀 Deploying... please wait";