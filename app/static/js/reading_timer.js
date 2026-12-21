document.addEventListener("DOMContentLoaded", () => {

    const panel = document.getElementById("reading-timer");

    if (!panel) return;

    const display = document.getElementById("reading-time-display");
    const status = document.getElementById("reading-timer-status");
    const pauseButton = document.getElementById("pause-reading");
    const resumeButton = document.getElementById("resume-reading");
    const finishButton = document.getElementById("finish-reading");

    if (
        !display || !status ||
        !pauseButton || !resumeButton || !finishButton
    ) {
        return;
    }

    const minutes = Number(panel.dataset.readingMinutes);

    if (!Number.isFinite(minutes) || minutes <= 0) {

        status.textContent = "Invalid reading duration";

        pauseButton.disabled = true;
        resumeButton.disabled = true;
        finishButton.disabled = true;

        return;
    }

    let remainingSeconds = Math.ceil(minutes * 60);

    let deadline = Date.now() + remainingSeconds * 1000;

    let interval = null;

    let running = false;

    let completed = false;


    // =====================================================
    // FORMAT READING TIME
    // =====================================================

    function formatTime(seconds) {

        const mins = Math.floor(seconds / 60);

        const secs = seconds % 60;

        return (
            String(mins).padStart(2, "0") +
            ":" +
            String(secs).padStart(2, "0")
        );

    }


    // =====================================================
    // UPDATE INTERFACE
    // =====================================================

    function render() {

        display.textContent = formatTime(
            remainingSeconds
        );

        pauseButton.hidden = !running || completed;

        resumeButton.hidden = running || completed;

        finishButton.disabled = completed;

        status.textContent = completed
            ? "Completed"
            : running
                ? "In Progress"
                : "Paused";

    }


    // =====================================================
    // STOP INTERVAL
    // =====================================================

    function stopInterval() {

        if (interval !== null) {

            clearInterval(interval);

            interval = null;

        }

    }


    // =====================================================
    // FINISH READING
    // =====================================================

    function finishReading() {

        if (completed) return;

        stopInterval();

        running = false;

        completed = true;

        render();

        document.dispatchEvent(
            new Event("studywell:session-ended")
        );

    }


    // =====================================================
    // UPDATE COUNTDOWN
    // =====================================================

    function updateCountdown() {

        remainingSeconds = Math.max(
            0,
            Math.ceil(
                (deadline - Date.now()) / 1000
            )
        );

        if (remainingSeconds === 0) {

            finishReading();

            return;

        }

        render();

    }


    // =====================================================
    // START OR RESUME READING
    // =====================================================

    function startReading() {

        if (completed || running) return;

        deadline = Date.now() + remainingSeconds * 1000;

        running = true;

        render();

        interval = setInterval(
            updateCountdown,
            1000
        );

    }


    // =====================================================
    // PAUSE READING
    // =====================================================

    function pauseReading() {

        if (!running || completed) return;

        updateCountdown();

        if (completed) return;

        running = false;

        stopInterval();

        render();

    }


    // =====================================================
    // BUTTON CONTROLS
    // =====================================================

    pauseButton.addEventListener(
        "click",
        pauseReading
    );

    resumeButton.addEventListener(
        "click",
        startReading
    );

    finishButton.addEventListener(
        "click",
        finishReading
    );


    // =====================================================
    // START AUTOMATICALLY WHEN MATERIAL OPENS
    // =====================================================

    startReading();

});