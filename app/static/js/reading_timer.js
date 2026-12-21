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

    const rewardStatus = document.getElementById(
        "reading-reward-status"
    );

    const rewardLink = document.getElementById(
        "reading-reward-link"
    );

    const message = document.getElementById(
        "reading-api-message"
    );

    const progressTrack = document.querySelector(
        ".reader-progress-track"
    );


    // Validate required elements.

    if (
        !display ||
        !status ||
        !pauseButton ||
        !resumeButton ||
        !finishButton ||
        !reader ||
        !completionPanel ||
        !completedTime ||
        !rewardStatus ||
        !rewardLink ||
        !message
    ) {

        console.error(
            "Reading interface is incomplete."
        );

        return;

    }


    // API configuration.

    const csrfToken = panel.dataset.csrfToken;

    const startUrl = panel.dataset.startUrl;

    const progressUrl = panel.dataset.progressUrl;

    if (
        !csrfToken ||
        !startUrl ||
        !progressUrl
    ) {

        message.textContent = (

            "Reading API configuration is missing."

        );

        return;

    }


    // Reading session state.

    let sessionId = null;

    let state = null;

    let synchronizedAt = performance.now();

    let pollingInterval = null;

    let displayInterval = null;

    let busy = false;

    let completed = false;

    let leaving = false;


    // =====================================================
    // FORMAT TIME
    // =====================================================

    function formatTime(seconds) {

        seconds = Math.max(
            0,
            Math.ceil(seconds)
        );

        const minutes = Math.floor(
            seconds / 60
        );

        const remainder = seconds % 60;

        return (

            String(minutes).padStart(2, "0") +

            ":" +

            String(remainder).padStart(2, "0")

        );

    }


    // =====================================================
    // BUILD SESSION API URL
    // =====================================================

    function sessionUrl(action) {

        if (!sessionId) {

            throw new Error(
                "Reading session has not started."
            );

        }

        if (!/\/0\/progress$/.test(progressUrl)) {

            throw new Error(
                "Invalid reading progress URL."
            );

        }

        return progressUrl.replace(

            /\/0\/progress$/,

            `/${sessionId}/${action}`

        );

    }


    // =====================================================
    // SERVER REQUEST
    // =====================================================

    async function request(url, method = "GET") {

        const options = {

            method: method,

            credentials: "same-origin",

            cache: "no-store",

            headers: {

                "Accept": "application/json"

            }

        };

        if (method === "POST") {

            options.headers["Content-Type"] =
                "application/json";

            options.headers["X-CSRFToken"] =
                csrfToken;

            options.body = JSON.stringify({});

        }

        const response = await fetch(

            url,

            options

        );

        const result = await response.json().catch(

            () => null

        );

        if (

            !response.ok ||

            !result ||

            !result.success ||

            !result.progress

        ) {

            throw new Error(

                result?.error ||

                `Reading request failed (${response.status}).`

            );

        }

        return result.progress;

    }


    // =====================================================
    // DISPLAY STATUS MESSAGE
    // =====================================================

    function showMessage(text, error = false) {

        message.textContent = text;

        message.style.color = error

            ? "#dc2626"

            : "#64748b";

    }


    // =====================================================
    // SESSION STATUS
    // =====================================================

    function setSessionStatus(text) {

        if (status.textContent.trim() !== text) {

            status.textContent = text;

        }

    }


    // =====================================================
    // CALCULATE DISPLAY REMAINING TIME
    // =====================================================

    function getDisplayRemaining() {

        if (!state) return null;

        let remaining = state.remaining_seconds;

        if (state.status === "in_progress") {

            remaining -= (

                performance.now() - synchronizedAt

            ) / 1000;

        }

        return Math.max(

            0,

            remaining

        );

    }


    // =====================================================
    // UPDATE TIMER DISPLAY
    // =====================================================

    function renderTimer() {

        const remaining = getDisplayRemaining();

        if (remaining !== null) {

            display.textContent = formatTime(

                remaining

            );

        }

    }


    // =====================================================
    // UPDATE BUTTONS
    // =====================================================

    function updateButtons() {

        const active = state?.status === "in_progress";

        const paused = state?.status === "paused";

        pauseButton.hidden = !active || completed;

        resumeButton.hidden = completed || (

            sessionId !== null && !paused

        );

        resumeButton.textContent = sessionId

            ? "Resume"

            : "Retry Start";

        pauseButton.disabled = busy || completed;

        resumeButton.disabled = busy || completed;

        finishButton.disabled = (

            busy ||

            completed ||

            (!active && !paused)

        );

    }


    // =====================================================
    // STOP TIMER AND POLLING
    // =====================================================

    function stopIntervals() {

        if (pollingInterval !== null) {

            clearInterval(pollingInterval);

            pollingInterval = null;

        }

        if (displayInterval !== null) {

            clearInterval(displayInterval);

            displayInterval = null;

        }

    }


    // =====================================================
    // READING COMPLETION AND REWARD DISPLAY
    // =====================================================

    function showCompletion(progress) {

        if (completed) return;

        completed = true;

        stopIntervals();

        setSessionStatus("Completed");

        updateButtons();


        // Stop camera.

        document.dispatchEvent(

            new Event("studywell:session-ended")

        );


        // Exit full-screen reading mode.

        reader.classList.remove(
            "focus-reading"
        );

        document.body.classList.remove(
            "reader-open"
        );


        // Hide reading interface.

        reader.hidden = true;

        reader.style.display = "none";

        if (progressTrack) {

            progressTrack.hidden = true;

        }


        // Display actual server-recorded reading time.

        completedTime.textContent = formatTime(

            progress.studied_seconds

        );


        // Connect reward button to completed session.

        const rewardUrl = rewardLink.dataset.rewardUrl;

        const rewardConfigured = Boolean(

            rewardUrl &&

            /\/0$/.test(rewardUrl) &&

            progress.session_id

        );

        if (rewardConfigured) {

            rewardLink.href = rewardUrl.replace(

                /\/0$/,

                `/${progress.session_id}`

            );

        } else {

            console.error(

                "Reading reward URL is missing or invalid."

            );

        }


        // Always show the reward option.

        rewardLink.hidden = false;

        rewardLink.style.display = "";


        // Reward already claimed.

        if (progress.reward_claimed) {

            rewardStatus.textContent = (

                "You have already claimed your reward " +

                "for this reading session."

            );

            rewardStatus.style.color = "#64748b";

            rewardLink.textContent = "View Reward Status";

        }


        // Reward available.

        else if (progress.reward_available) {

            rewardStatus.textContent = (

                "Reward Unlocked! You completed " +

                "your required study time."

            );

            rewardStatus.style.color = "#15803d";

            rewardLink.textContent = rewardConfigured

                ? "Claim Study Reward"

                : "View Study Rewards";

        }


        // Reward locked.

        else {

            const remaining = Math.max(

                0,

                progress.target_seconds -
                progress.studied_seconds

            );

            rewardStatus.textContent = remaining > 0

                ? "Reward Locked. Required time remaining: " +

                  formatTime(remaining)

                : "Reward unavailable. Check your reward status.";

            rewardStatus.style.color = "#b45309";

            rewardLink.textContent = "View Reward Status";

        }


        // Print server response for debugging.

        console.log(

            "Reading completion:",

            progress

        );


        // Display completion interface.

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
    // APPLY SERVER PROGRESS
    // =====================================================

    function applyProgress(progress) {

        sessionId = progress.session_id;

        state = progress;

        synchronizedAt = performance.now();

        renderTimer();

        if (progress.status === "completed") {

            showCompletion(progress);

            return;

        }

        if (progress.status === "abandoned") {

            stopIntervals();

            setSessionStatus("Abandoned");

            showMessage(

                "This reading session has ended. " +

                "Reload to start again.",

                true

            );

        } else if (progress.status === "paused") {

            setSessionStatus("Paused");

        } else if (progress.status === "in_progress") {

            setSessionStatus("In Progress");

        } else {

            setSessionStatus("Unavailable");

        }

        updateButtons();

    }


    // =====================================================
    // PERFORM READING ACTION
    // =====================================================

    async function performAction(action) {

        if (

            busy ||

            completed ||

            leaving

        ) {

            return;

        }

        if (

            action !== "start" && !sessionId

        ) {

            return;

        }

        busy = true;

        updateButtons();

        let shouldComplete = false;

        try {

            let progress;

            if (action === "start") {

                setSessionStatus("Starting");

                showMessage(

                    "Starting reading session..."

                );

                progress = await request(

                    startUrl,

                    "POST"

                );

            } else if (action === "progress") {

                progress = await request(

                    sessionUrl("progress")

                );

            } else {

                if (action === "complete") {

                    showMessage(

                        "Saving reading progress..."

                    );

                }

                progress = await request(

                    sessionUrl(action),

                    "POST"

                );

            }

            if (leaving) return;

            applyProgress(progress);

            if (

                !completed &&

                progress.status !== "abandoned"

            ) {

                showMessage(

                    "Reading progress synchronized."

                );

            }


            // Automatically complete only after the server
            // confirms the required study duration.

            shouldComplete = (

                !completed &&

                progress.status === "in_progress" &&

                progress.remaining_seconds <= 0

            );

        } catch (error) {

            console.error(

                "Reading session error:",

                error

            );

            showMessage(

                error.message,

                true

            );

            if (!sessionId) {

                setSessionStatus("Unable to Start");

            }

        } finally {

            busy = false;

            updateButtons();

        }

        if (shouldComplete) {

            await performAction("complete");

        }

    }


    // =====================================================
    // AUTOMATIC SYNCHRONIZATION
    // =====================================================

    function startIntervals() {

        if (completed || leaving) return;

        if (pollingInterval === null) {

            pollingInterval = setInterval(() => {

                if (sessionId && !completed) {

                    performAction("progress");

                }

            }, 2000);

        }

        if (displayInterval === null) {

            displayInterval = setInterval(

                renderTimer,

                250

            );

        }

    }


    // =====================================================
    // BUTTON CONTROLS
    // =====================================================

    pauseButton.addEventListener("click", () => {

        performAction("pause");

    });


    resumeButton.addEventListener("click", () => {

        if (!sessionId) {

            performAction("start");

        } else {

            performAction("resume");

        }

    });


    finishButton.addEventListener("click", () => {

        performAction("complete");

    });


    // =====================================================
    // SYNCHRONIZE WHEN RETURNING TO TAB
    // =====================================================

    document.addEventListener("visibilitychange", () => {

        if (

            !document.hidden &&

            sessionId &&

            !completed

        ) {

            performAction("progress");

        }

    });


    // =====================================================
    // LEAVING THE PAGE
    // =====================================================

    window.addEventListener("pagehide", event => {

        leaving = true;

        stopIntervals();

        if (

            event.persisted ||

            !sessionId ||

            completed ||

            busy

        ) {

            return;

        }

        if (

            state?.status !== "in_progress" &&

            state?.status !== "paused"

        ) {

            return;

        }

        fetch(

            sessionUrl("abandon"),

            {

                method: "POST",

                credentials: "same-origin",

                keepalive: true,

                headers: {

                    "Content-Type": "application/json",

                    "X-CSRFToken": csrfToken

                },

                body: JSON.stringify({})

            }

        ).catch(() => {});

    });


    // =====================================================
    // RESTORE PAGE FROM BROWSER CACHE
    // =====================================================

    window.addEventListener("pageshow", event => {

        if (event.persisted && !completed) {

            leaving = false;

            startIntervals();

            if (sessionId) {

                performAction("progress");

            }

        }

    });


    // =====================================================
    // AUTOMATIC START
    // =====================================================

    updateButtons();

    startIntervals();

    performAction("start");

});