document.addEventListener("DOMContentLoaded", () => {

    const methods = document.querySelectorAll(
        'input[name="input_method"]'
    );

    const pdfSection = document.getElementById("pdf-section");
    const textSection = document.getElementById("text-section");

    const fileInput = document.getElementById("syllabus-file");
    const textInput = document.getElementById("syllabus-text");

    const characterCount = document.getElementById(
        "character-count"
    );

    if (!pdfSection || !textSection) return;

    function updateMethod() {

        const selected = document.querySelector(
            'input[name="input_method"]:checked'
        );

        const isPDF = selected.value === "pdf";

        pdfSection.hidden = !isPDF;
        textSection.hidden = isPDF;

        fileInput.required = isPDF;
        fileInput.disabled = !isPDF;

        textInput.required = !isPDF;
        textInput.disabled = isPDF;

        methods.forEach(method => {

            method.closest(".method-option")
                .classList.toggle(
                    "selected",
                    method.checked
                );

        });
    }

    function updateCount() {

        characterCount.textContent =
            `${textInput.value.length} characters`;

    }

    methods.forEach(method => {

        method.addEventListener(
            "change",
            updateMethod
        );

    });

    textInput.addEventListener(
        "input",
        updateCount
    );

    updateMethod();
    updateCount();

});