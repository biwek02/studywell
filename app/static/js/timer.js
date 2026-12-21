document.addEventListener("DOMContentLoaded", () => {

    const app = document.getElementById("focus-app");

    if (!app) return;

    const timerDisplay = document.getElementById("timer-display");
    const timerProgress = document.getElementById("timer-progress");
    const statusDisplay = document.getElementById("focus-status");

    const pauseButton = document.getElementById("pause-btn");
    const resumeButton = document.getElementById("resume-btn");

    const focusedTime = document.getElementById("focused-time");
    const remainingTime = document.getElementById("remaining-time");
    const progressPercent = document.getElementById("progress-percent");
    const progressFill = document.getElementById("focus-progress-fill");

    const message = document.getElementById("focus-message");

    const completionPanel = document.getElementById(
        "completion-panel"
    );

    const circumference = 2 * Math.PI * 100;

    let state = JSON.parse(
        document.getElementById("initial-progress").textContent
    );

    let requestRunning = false;

    let interval = null;

    let redirecting = false;


    // Format seconds into minutes and seconds

    function formatTime(seconds) {

        seconds = Math.max(0, Math.floor(seconds));

        const minutes = Math.floor(seconds / 60);

        const remaining = seconds % 60;

        return (
            String(minutes).padStart(2, "0") +
            ":" +
            String(remaining).padStart(2, "0")
        );

    }


    // Update timer and progress interface

    function renderProgress(progress) {

        state = progress;

        timerDisplay.textContent = formatTime(
            state.remaining_seconds
        );

        focusedTime.textContent = formatTime(
            state.focused_seconds
        );

        remainingTime.textContent = formatTime(
            state.remaining_seconds
        );

        const percentage = Math.min(
            100,
            Math.max(0, state.percentage)
        );

        progressPercent.textContent =
            percentage.toFixed(1) + "%";

        progressFill.style.width =
            percentage + "%";

        timerProgress.style.strokeDashoffset =
            circumference * (1 - percentage / 100);

        statusDisplay.textContent = state.status

            .replaceAll("_", " ")

            .replace(/\b\w/g, letter => letter.toUpperCase());

        pauseButton.hidden =
            state.status !== "in_progress";

        resumeButton.hidden =
            state.status !== "paused";

        if (state.status === "completed") {

            showCompletion();

        }

    }


    // Display completed session information

    function showCompletion() {

        if (interval !== null) {

            clearInterval(interval);

            interval = null;

        }

        pauseButton.hidden = true;

        resumeButton.hidden = true;

        completionPanel.hidden = false;

        message.textContent =
            "Your study session has been saved automatically.";

        timerProgress.style.stroke = "#16a34a";

        progressFill.style.background = "#16a34a";

    }


    // Open completed session and AI quiz recommendation

    function openCompletedSession(redirectUrl = null) {

        if (redirecting) return;

        if (state.status !== "completed") return;

        redirecting = true;

        message.textContent =
            "Study session completed. Loading recommendations...";

        if (redirectUrl) {

            window.location.assign(redirectUrl);

        } else {

            window.location.reload();

        }

    }


    // Send secure POST requests to Flask

    async function postRequest(url) {

        const response = await fetch(url, {

            method: "POST",

            credentials: "same-origin",

            headers: {

                "Content-Type": "application/json",

                "X-CSRFToken": app.dataset.csrfToken

            },

            body: JSON.stringify({})

        });

        const data = await response.json().catch(() => null);

        if (!response.ok || !data || !data.success) {

            if (data && data.progress) {

                renderProgress(data.progress);

            }

            throw new Error(

                data?.error || "Request failed."

            );

        }

        return data;

    }


    // Automatically complete the session at zero

    async function completeAutomatically() {

        if (
            state.status === "completed" ||
            redirecting
        ) {

            return;

        }

        message.textContent =
            "Saving your completed study session...";

        const data = await postRequest(

            app.dataset.completeUrl

        );

        renderProgress(data.progress);


        // Only navigate after successful server completion.

        if (
            data.success &&
            state.status === "completed"
        ) {

            openCompletedSession(

                data.redirect_url

            );

        }

    }


    // Synchronize the timer with Flask

    async function synchronizeProgress() {

        if (
            requestRunning ||
            redirecting ||
            state.status === "completed"
        ) {

            return;

        }

        requestRunning = true;

        try {

            const response = await fetch(

                app.dataset.progressUrl,

                {

                    cache: "no-store",

                    credentials: "same-origin"

                }

            );

            if (!response.ok) {

                throw new Error(

                    "Unable to synchronize study progress."

                );

            }

            const progress = await response.json();

            renderProgress(progress);


            // Handle completion detected from another request.

            if (state.status === "completed") {

                openCompletedSession();

                return;

            }


            // Automatically complete when study time expires.

            if (

                state.status === "in_progress" &&

                state.remaining_seconds <= 0

            ) {

                await completeAutomatically();

            }

        } catch (error) {

            message.textContent = error.message;

        } finally {

            requestRunning = false;

        }

    }


    // Pause or resume the session

    async function changeSessionStatus(

        url,

        successMessage

    ) {

        if (
            requestRunning ||
            redirecting ||
            state.status === "completed"
        ) {

            return;

        }

        requestRunning = true;

        pauseButton.disabled = true;

        resumeButton.disabled = true;

        try {

            const data = await postRequest(url);

            renderProgress(data.progress);

            if (state.status === "completed") {

                openCompletedSession(data.redirect_url);

                return;

            }

            message.textContent = successMessage;

        } catch (error) {

            message.textContent = error.message;

        } finally {

            requestRunning = false;

            pauseButton.disabled = false;

            resumeButton.disabled = false;

        }

    }


    // Pause button

    pauseButton.addEventListener("click", () => {

        changeSessionStatus(

            app.dataset.pauseUrl,

            "Study session paused."

        );

    });


    // Resume button

    resumeButton.addEventListener("click", () => {

        changeSessionStatus(

            app.dataset.resumeUrl,

            "Study session resumed. Stay focused!"

        );

    });


    // Initialize timer interface

    renderProgress(state);


    // Only synchronize active or paused sessions

    if (

        state.status === "in_progress" ||

        state.status === "paused"

    ) {

        interval = setInterval(

            synchronizeProgress,

            1000

        );

        synchronizeProgress();

    }


    // Synchronize when returning to the browser tab

    document.addEventListener(

        "visibilitychange",

        () => {

            if (!document.hidden && !redirecting) {

                synchronizeProgress();

            }

        }

    );

});