document.addEventListener("DOMContentLoaded", () => {

    const config = document.getElementById(
        "materials-config"
    );

    if (!config) {
        return;
    }

    const topicsUrl = config.dataset.topicsUrl;

    const pdfForm = document.getElementById("pdf-form");

    const notesForm = document.getElementById("notes-form");

    const pdfFile = document.getElementById("pdf-file");

    const dropZone = document.getElementById("pdf-drop-zone");

    const selectedFile = document.getElementById("selected-file");

    const pdfMessage = document.getElementById("pdf-message");

    const notesMessage = document.getElementById("notes-message");

    const maxFileSize = 8 * 1024 * 1024;


    // ======================================================
    // SCROLL TO UPLOAD PANEL
    // ======================================================

    document.getElementById(
        "add-material-btn"
    ).addEventListener("click", () => {

        document.getElementById(
            "material-upload-panel"
        ).scrollIntoView({

            behavior: "smooth",

            block: "start"

        });

    });


    // ======================================================
    // UPLOAD TABS
    // ======================================================

    document.querySelectorAll(
        ".material-tab"
    ).forEach(button => {

        button.addEventListener("click", () => {

            document.querySelectorAll(
                ".material-tab"
            ).forEach(tab => {

                tab.classList.remove("active");

                tab.setAttribute(
                    "aria-pressed",
                    "false"
                );

            });

            button.classList.add("active");

            button.setAttribute(
                "aria-pressed",
                "true"
            );

            const selectedTab = button.dataset.tab;

            pdfForm.hidden = selectedTab !== "pdf";

            notesForm.hidden = selectedTab !== "notes";

        });

    });


    // ======================================================
    // DYNAMIC COURSE AND TOPIC SELECTION
    // ======================================================

    async function loadTopics(courseSelector) {

        const courseId = courseSelector.value;

        const targetId = courseSelector.dataset.target;

        const topicSelector = document.getElementById(
            targetId
        );

        topicSelector.replaceChildren();

        topicSelector.disabled = true;

        if (!courseId) {

            topicSelector.add(
                new Option("Select a course first", "")
            );

            return;
        }

        topicSelector.add(
            new Option("Loading topics...", "")
        );

        try {

            const url = topicsUrl.replace(
                /\/0$/,
                `/${courseId}`
            );

            const response = await fetch(url, {

                headers: {

                    "Accept": "application/json"

                },

                credentials: "same-origin"

            });

            if (!response.ok) {

                throw new Error(
                    "Unable to retrieve topics."
                );

            }

            const result = await response.json();

            // Ignore outdated responses if course changed

            if (courseSelector.value !== courseId) {

                return;
            }

            topicSelector.replaceChildren();

            if (
                !result.success ||
                !Array.isArray(result.topics) ||
                result.topics.length === 0
            ) {

                topicSelector.add(
                    new Option("No learning topics found", "")
                );

                return;
            }

            topicSelector.add(
                new Option("Choose a learning topic", "")
            );

            result.topics.forEach(topic => {

                const label = topic.completed
                    ? `${topic.title} — Completed`
                    : topic.title;

                topicSelector.add(
                    new Option(label, topic.id)
                );

            });

            topicSelector.disabled = false;

        } catch (error) {

            if (courseSelector.value !== courseId) {

                return;
            }

            console.error(error);

            topicSelector.replaceChildren();

            topicSelector.add(
                new Option("Unable to load topics", "")
            );

        }

    }


    document.querySelectorAll(
        ".course-selector"
    ).forEach(selector => {

        selector.addEventListener("change", () => {

            loadTopics(selector);

        });

        if (selector.value) {

            loadTopics(selector);

        }

    });


    // ======================================================
    // FORMAT FILE SIZE
    // ======================================================

    function formatFileSize(bytes) {

        if (bytes < 1024) {

            return `${bytes} B`;
        }

        if (bytes < 1024 * 1024) {

            return `${(bytes / 1024).toFixed(2)} KB`;
        }

        return `${
            (bytes / (1024 * 1024)).toFixed(2)
        } MB`;

    }


    // ======================================================
    // RESET SELECTED PDF
    // ======================================================

    function clearSelectedFile() {

        pdfFile.value = "";

        selectedFile.hidden = true;

        document.getElementById(
            "selected-file-name"
        ).textContent = "";

        document.getElementById(
            "selected-file-size"
        ).textContent = "";

    }


    // ======================================================
    // VALIDATE PDF
    // ======================================================

    function validateFile(file) {

        pdfMessage.textContent = "";

        if (!file) {

            clearSelectedFile();

            return false;
        }

        if (!file.name.toLowerCase().endsWith(".pdf")) {

            clearSelectedFile();

            pdfMessage.textContent =
                "Only PDF documents are accepted.";

            return false;
        }

        if (file.size === 0) {

            clearSelectedFile();

            pdfMessage.textContent =
                "The selected PDF is empty.";

            return false;
        }

        if (file.size > maxFileSize) {

            clearSelectedFile();

            pdfMessage.textContent =
                "The PDF cannot exceed 8 MB.";

            return false;
        }

        document.getElementById(
            "selected-file-name"
        ).textContent = file.name;

        document.getElementById(
            "selected-file-size"
        ).textContent = formatFileSize(file.size);

        selectedFile.hidden = false;

        const titleInput = document.getElementById(
            "pdf-title"
        );

        if (!titleInput.value.trim()) {

            titleInput.value = file.name
                .replace(/\.pdf$/i, "")
                .replace(/[_-]+/g, " ")
                .slice(0, 200);

        }

        return true;

    }


    // ======================================================
    // FILE SELECTION
    // ======================================================

    pdfFile.addEventListener("change", () => {

        validateFile(pdfFile.files[0]);

    });


    document.getElementById(
        "remove-file"
    ).addEventListener("click", () => {

        clearSelectedFile();

        pdfMessage.textContent = "";

    });


    // ======================================================
    // DRAG AND DROP
    // ======================================================

    ["dragenter", "dragover"].forEach(eventName => {

        dropZone.addEventListener(eventName, event => {

            event.preventDefault();

            dropZone.classList.add("dragging");

        });

    });


    ["dragleave", "drop"].forEach(eventName => {

        dropZone.addEventListener(eventName, event => {

            event.preventDefault();

            dropZone.classList.remove("dragging");

        });

    });


    dropZone.addEventListener("drop", event => {

        const files = event.dataTransfer.files;

        if (files.length !== 1) {

            clearSelectedFile();

            pdfMessage.textContent =
                "Please select one PDF at a time.";

            return;
        }

        const file = files[0];

        if (!validateFile(file)) {

            return;
        }

        try {

            const transfer = new DataTransfer();

            transfer.items.add(file);

            pdfFile.files = transfer.files;

        } catch (error) {

            clearSelectedFile();

            pdfMessage.textContent =
                "Please use Browse Files to select your PDF.";

        }

    });


    // ======================================================
    // LIVE WORD COUNT AND READING TIME
    // ======================================================

    const notesContent = document.getElementById(
        "notes-content"
    );

    function updateNotesStatistics() {

        const text = notesContent.value;

        const trimmed = text.trim();

        const words = trimmed
            ? trimmed.split(/\s+/).length
            : 0;

        const characters = text.length;

        const readingMinutes = Math.ceil(
            words / 200
        );

        document.getElementById(
            "notes-word-count"
        ).textContent = `${words.toLocaleString()} words`;

        document.getElementById(
            "notes-character-count"
        ).textContent =
            `${characters.toLocaleString()} characters`;

        document.getElementById(
            "notes-reading-time"
        ).textContent =
            `${readingMinutes} min reading`;

    }

    notesContent.addEventListener(
        "input",
        updateNotesStatistics
    );

    updateNotesStatistics();


    // ======================================================
    // PDF SUBMISSION
    // ======================================================

    pdfForm.addEventListener("submit", event => {

        pdfMessage.textContent = "";

        const topic = document.getElementById(
            "pdf-topic"
        );

        if (topic.disabled || !topic.value) {

            event.preventDefault();

            pdfMessage.textContent =
                "Please select a valid learning topic.";

            return;
        }

        if (!validateFile(pdfFile.files[0])) {

            event.preventDefault();

            return;
        }

        const submitButton = document.getElementById(
            "pdf-submit"
        );

        submitButton.disabled = true;

        submitButton.textContent =
            "Extracting PDF content...";

    });


    // ======================================================
    // NOTES SUBMISSION
    // ======================================================

    notesForm.addEventListener("submit", event => {

        notesMessage.textContent = "";

        const topic = document.getElementById(
            "notes-topic"
        );

        if (topic.disabled || !topic.value) {

            event.preventDefault();

            notesMessage.textContent =
                "Please select a valid learning topic.";

            return;
        }

        if (notesContent.value.trim().length < 20) {

            event.preventDefault();

            notesMessage.textContent =
                "Please enter at least 20 characters.";

            return;
        }

        const submitButton = document.getElementById(
            "notes-submit"
        );

        submitButton.disabled = true;

        submitButton.textContent = "Saving notes...";

    });


    // ======================================================
    // LIVE MATERIAL SEARCH
    // ======================================================

    const searchInput = document.getElementById(
        "material-search"
    );

    const materialCards = document.querySelectorAll(
        ".library-material-card"
    );

    const libraryCount = document.getElementById(
        "library-count"
    );

    const searchEmpty = document.getElementById(
        "search-empty"
    );

    searchInput.addEventListener("input", () => {

        const query = searchInput.value
            .trim()
            .toLowerCase();

        let visibleCount = 0;

        materialCards.forEach(card => {

            const searchableText = (
                card.dataset.search || ""
            ).toLowerCase();

            const matches = searchableText.includes(
                query
            );

            card.hidden = !matches;

            if (matches) {

                visibleCount++;

            }

        });

        libraryCount.textContent =
            `${visibleCount} materials`;

        searchEmpty.hidden = !(
            visibleCount === 0 &&
            materialCards.length > 0
        );

    });


    // ======================================================
    // COURSE FILTER
    // ======================================================

    const libraryCourse = document.getElementById(
        "library-course"
    );

    const libraryTopic = document.getElementById(
        "library-topic"
    );

    libraryCourse.addEventListener("change", () => {

        libraryTopic.value = "";

        libraryCourse.form.requestSubmit();

    });


    // ======================================================
    // DELETE CONFIRMATION
    // ======================================================

    document.querySelectorAll(
        ".delete-material-form"
    ).forEach(form => {

        form.addEventListener("submit", event => {

            const approved = window.confirm(
                "Delete this study material permanently? " +
                "This action cannot be undone."
            );

            if (!approved) {

                event.preventDefault();

            }

        });

    });


    // ======================================================
    // RESTORE BUTTONS AFTER BROWSER BACK NAVIGATION
    // ======================================================

    window.addEventListener("pageshow", () => {

        const pdfSubmit = document.getElementById(
            "pdf-submit"
        );

        const notesSubmit = document.getElementById(
            "notes-submit"
        );

        pdfSubmit.disabled = false;

        notesSubmit.disabled = false;

        pdfSubmit.textContent = "Upload and Extract";

        notesSubmit.textContent = "Save Study Notes";

    });

});