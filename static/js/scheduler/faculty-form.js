const specialDesignationToggle = document.getElementById("id_has_special_designation");
const specialDesignationFields = document.querySelectorAll(".special-designation-field");

function updateSpecialDesignationFields() {
    const enabled = specialDesignationToggle.checked;
    specialDesignationFields.forEach((field) => {
        field.hidden = !enabled;
        field.querySelector("input").required = enabled;
    });
}

specialDesignationToggle.addEventListener("change", updateSpecialDesignationFields);
updateSpecialDesignationFields();
