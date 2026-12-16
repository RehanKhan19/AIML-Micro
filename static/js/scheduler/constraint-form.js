const targetSelect = document.getElementById("id_target_type");
const targetFields = document.querySelectorAll(".target-field");

function updateTargets() {
    const activeId = "wrap-" + targetSelect.value.toLowerCase();
    targetFields.forEach((field) => {
        field.hidden = field.id !== activeId;
    });
}

targetSelect.addEventListener("change", updateTargets);
updateTargets();
