document.addEventListener("DOMContentLoaded", () => {

    const panel = document.getElementById("reading-timer");

    if (!panel) return;

    const display = document.getElementById("reading-time-display");
    const status = document.getElementById("reading-timer-status");

    const pauseButton = document.getElementById("pause-reading");
    const resumeButton = document.getElementById("resume-reading");
    const finishButton = document.getElementById("finish-reading");

    const reader = document.getElementById("reader-container");

    const completionPanel = document.getElementById(
        "reading-completion"
    );

    const completedTime = document.getElementById(
        "completed-reading-time"
    );

    const progressTrack = document.querySelector(
        ".reader-progress-track"
    );

    if (
        !display ||
        !status ||
        !pauseButton ||
        !resumeButton ||
        !finishButton ||
        !reader ||
        !completionPanel ||
        !completedTime
    ) {
        console.error("Reading interface is incomplete.");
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

    const totalMilliseconds = Math.ceil(minutes * 60 * 1000);

    let remainingMilliseconds = totalMilliseconds;

    let deadline = 0;

    let interval = null;

    let running = false;

    let completed = false;


    // =====================================================
    // FORMAT TIME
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
    // RENDER TIMER
    // =====================================================

    function render() {

        display.textContent = formatTime(
            Math.ceil(remainingMilliseconds / 1000)
        );

        pauseButton.hidden = !running || completed;

        resumeButton.hidden = running || completed;

        finishButton.disabled = completed;

        const currentStatus = completed
            ? "Completed"
            : running
                ? "In Progress"
                : "Paused";

        if (status.textContent !== currentStatus) {

            status.textContent = currentStatus;

        }

    }


    // =====================================================
    // STOP COUNTDOWN
    // =====================================================

    function stopInterval() {

        if (interval !== null) {

            clearInterval(interval);

            interval = null;

        }

    }


    // =====================================================
    // CALCULATE REMAINING TIME
    // =====================================================

    function refreshRemainingTime() {

        if (!running) return;

        remainingMilliseconds = Math.max(
            0,
            deadline - performance.now()
        );

    }


    // =====================================================
    // COMPLETE READING SESSION
    // =====================================================

    function finishReading() {

        if (completed) return;

        refreshRemainingTime();

        stopInterval();

        running = false;

        completed = true;

        const studiedSeconds = Math.floor(
            (totalMilliseconds - remainingMilliseconds) / 1000
        );

        render();


        // Stop the camera.

        document.dispatchEvent(
            new Event("studywell:session-ended")
        );


        // Leave full-screen reading mode.

        reader.classList.remove("focus-reading");

        document.body.classList.remove("reader-open");


        // Hide reading interface.

        reader.hidden = true;

        reader.style.display = "none";

        if (progressTrack) {

            progressTrack.hidden = true;

        }


        // Display completed reading time.

        completedTime.textContent = formatTime(
            studiedSeconds
        );


        // Show completion interface.

        completionPanel.hidden = false;

        completionPanel.scrollIntoView({

            behavior: "smooth",

            block: "start"

        });

        completionPanel.focus({
            preventScroll: true
        });

    }


    // =====================================================
    // COUNTDOWN
    // =====================================================

    function updateCountdown() {

        if (!running || completed) return;

        refreshRemainingTime();

        if (remainingMilliseconds <= 0) {

            finishReading();

            return;

        }

        render();

    }


    // =====================================================
    // START OR RESUME
    // =====================================================

    function startReading() {

        if (completed || running) return;

        deadline = performance.now() + remainingMilliseconds;

        running = true;

        render();

        interval = setInterval(
            updateCountdown,
            250
        );

    }


    // =====================================================
    // PAUSE READING
    // =====================================================

    function pauseReading() {

        if (!running || completed) return;

        refreshRemainingTime();

        if (remainingMilliseconds <= 0) {

            finishReading();

            return;

        }

        running = false;

        stopInterval();

        render();

    }


    // =====================================================
    // CONTROLS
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


    document.addEventListener(
        "visibilitychange",
        () => {

            if (!document.hidden) {

                updateCountdown();

            }

        }
    );


    window.addEventListener(
        "pagehide",
        stopInterval
    );

    window.addEventListener(
        "pageshow",
        event => {

            if (event.persisted && running && !completed) {

                updateCountdown();

                if (!completed && interval === null) {

                    interval = setInterval(
                        updateCountdown,
                        250
                    );

                }

            }

        }
    );


    // Automatically start reading.

    startReading();

});