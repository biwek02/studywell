document.addEventListener("DOMContentLoaded", () => {

    const reader = document.getElementById(
        "reader-container"
    );

    if (!reader) {
        return;
    }

    const content = document.getElementById(
        "reader-content"
    );

    const progressBar = document.getElementById(
        "reader-progress-bar"
    );

    const percentageText = document.getElementById(
        "reader-percentage"
    );

    const readingMode = document.getElementById(
        "reading-mode"
    );

    const exitReadingMode = document.getElementById(
        "exit-reading-mode"
    );

    let fontSize = 18;

    let originalScroll = 0;


    // ======================================================
    // FONT SIZE MANAGEMENT
    // ======================================================

    function applyFontSize() {

        content.style.fontSize = `${fontSize}px`;

        updateProgress();

    }


    document.getElementById(
        "increase-font"
    ).addEventListener("click", () => {

        fontSize = Math.min(32, fontSize + 2);

        applyFontSize();

    });


    document.getElementById(
        "decrease-font"
    ).addEventListener("click", () => {

        fontSize = Math.max(14, fontSize - 2);

        applyFontSize();

    });


    document.getElementById(
        "reset-font"
    ).addEventListener("click", () => {

        fontSize = 18;

        applyFontSize();

    });


    // ======================================================
    // READING MODE
    // ======================================================

    function enterReadingMode() {

        originalScroll = window.scrollY;

        reader.classList.add("focus-reading");

        document.body.classList.add("reader-open");

        exitReadingMode.hidden = false;

        reader.scrollTop = 0;

        exitReadingMode.focus();

        updateProgress();

    }


    function leaveReadingMode() {

        reader.classList.remove("focus-reading");

        document.body.classList.remove("reader-open");

        exitReadingMode.hidden = true;

        readingMode.focus({
            preventScroll: true
        });

        window.scrollTo(0, originalScroll);

        updateProgress();

    }


    readingMode.addEventListener(
        "click",
        enterReadingMode
    );


    exitReadingMode.addEventListener(
        "click",
        leaveReadingMode
    );


    document.addEventListener("keydown", event => {

        if (
            event.key === "Escape" &&
            reader.classList.contains("focus-reading")
        ) {

            leaveReadingMode();

        }

    });


    // ======================================================
    // READING SCROLL PROGRESS
    // ======================================================

    function updateProgress() {

        let currentScroll;

        let availableScroll;

        if (reader.classList.contains("focus-reading")) {

            currentScroll = reader.scrollTop;

            availableScroll =
                reader.scrollHeight - reader.clientHeight;

        } else {

            const rect = reader.getBoundingClientRect();

            currentScroll = Math.max(
                0,
                -rect.top
            );

            availableScroll =
                reader.offsetHeight - window.innerHeight;

        }

        let percentage = availableScroll <= 0
            ? 100
            : (currentScroll / availableScroll) * 100;

        percentage = Math.min(
            100,
            Math.max(0, percentage)
        );

        percentage = Math.round(percentage);

        progressBar.style.width = `${percentage}%`;

        percentageText.textContent =
            `${percentage}% scrolled`;

    }


    window.addEventListener(
        "scroll",
        updateProgress,
        { passive: true }
    );

    reader.addEventListener(
        "scroll",
        updateProgress,
        { passive: true }
    );

    window.addEventListener(
        "resize",
        updateProgress
    );

    updateProgress();

});