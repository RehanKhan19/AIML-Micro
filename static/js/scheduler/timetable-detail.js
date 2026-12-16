const timetableTarget = document.getElementById("timetable-target");
if (timetableTarget) {
    timetableTarget.addEventListener("change", () => timetableTarget.form.submit());
}

const solverMessage = document.getElementById("solver-msg");
if (solverMessage) {
    setInterval(async () => {
        const response = await fetch(solverMessage.dataset.statusUrl);
        const data = await response.json();
        solverMessage.textContent = data.generation_message;
        if (data.generation_status !== "PENDING" && data.generation_status !== "RUNNING") {
            window.location.reload();
        }
    }, 2000);
}
