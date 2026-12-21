document.addEventListener("DOMContentLoaded", () => {

    const camera = document.getElementById("focus-camera");

    if (!camera) return;

    const video = document.getElementById("study-camera-video");
    const placeholder = document.getElementById("camera-placeholder");
    const enableButton = document.getElementById("enable-camera");
    const disableButton = document.getElementById("disable-camera");
    const cameraStatus = document.getElementById("camera-status");
    const awarenessMessage = document.getElementById("focus-awareness-message");
    const sessionStatus = document.getElementById("focus-status");

    const autoEnableCheckbox = document.getElementById(
        "camera-auto-enable"
    );

    const quizAttempt = document.getElementById("quiz-attempt");

    const cameraMode = camera.dataset.cameraMode
        || (quizAttempt ? "quiz" : "study");

    const standaloneMode = (
        cameraMode === "quiz"
        || cameraMode === "reading"
    );

    if (!sessionStatus && !standaloneMode) {

        enableButton.disabled = true;

        return;

    }

    let stream = null;
    let requestingCamera = false;
    let requestVersion = 0;
    let hiddenSince = null;
    let reminderInterval = null;
    let previousStatus = "";
    let nextReminderIndex = 0;
    let pageActive = true;

    const reminders = [

        "Stay focused on your current learning topic.",

        "Keep unnecessary distractions aside.",

        "Take a moment to check your understanding.",

        "Continue working toward your study goal."

    ];


    // =====================================================
    // AUTOMATIC CAMERA PREFERENCE
    // =====================================================

    function loadCameraPreference() {

        try {

            return sessionStorage.getItem(
                "studyai_auto_camera"
            ) !== "false";

        } catch (error) {

            return false;

        }

    }

    let autoCameraEnabled = loadCameraPreference();

    function setAutoCameraEnabled(enabled) {

        autoCameraEnabled = enabled;

        if (autoEnableCheckbox) {

            autoEnableCheckbox.checked = enabled;

        }

        try {

            sessionStorage.setItem(

                "studyai_auto_camera",

                String(enabled)

            );

        } catch (error) {

            console.warn(
                "Could not save camera preference."
            );

        }

    }

    if (autoEnableCheckbox) {

        autoEnableCheckbox.checked = autoCameraEnabled;

    }


    // =====================================================
    // SESSION STATUS
    // =====================================================

    function getSessionStatus() {

        if (!sessionStatus && standaloneMode) {

            return "in_progress";

        }

        return sessionStatus.textContent

            .trim()

            .toLowerCase()

            .replace(/\s+/g, "_");

    }

    function isStudying() {

        return (

            pageActive

            && getSessionStatus() === "in_progress"

        );

    }


    // =====================================================
    // CAMERA MESSAGES
    // =====================================================

    function showMessage(text, warning = false) {

        awarenessMessage.textContent = text;

        awarenessMessage.classList.toggle(

            "warning",

            warning

        );

    }

    function setCameraStatus(text, type = "") {

        cameraStatus.textContent = text;

        cameraStatus.className = "camera-status";

        if (type) {

            cameraStatus.classList.add(type);

        }

    }


    // =====================================================
    // CAMERA BUTTON CONTROLS
    // =====================================================

    function updateButtons() {

        enableButton.disabled = (

            !isStudying()

            || stream !== null

            || requestingCamera

        );

        disableButton.disabled = (

            stream === null

            && !requestingCamera

        );

    }


    // =====================================================
    // STOP CAMERA
    // =====================================================

    function stopCamera() {

        requestVersion++;

        requestingCamera = false;

        if (stream) {

            stream.getTracks().forEach(track => {

                track.stop();

            });

        }

        stream = null;

        video.srcObject = null;

        video.hidden = true;

        placeholder.hidden = false;

        setCameraStatus("Camera Off");

        updateButtons();

    }


    // =====================================================
    // START CAMERA AUTOMATICALLY
    // =====================================================

    async function startCamera() {

        if (

            !isStudying()

            || stream

            || requestingCamera

        ) {

            return;

        }

        if (

            !navigator.mediaDevices

            || !navigator.mediaDevices.getUserMedia

        ) {

            setCameraStatus(
                "Camera Unavailable",
                "error"
            );

            showMessage(

                "Camera access requires localhost " +

                "or a secure HTTPS connection.",

                true

            );

            return;

        }

        requestingCamera = true;

        const version = ++requestVersion;

        setCameraStatus("Requesting Permission");

        updateButtons();

        try {

            const newStream = await navigator.mediaDevices

                .getUserMedia({

                    video: {

                        width: { ideal: 640 },

                        height: { ideal: 480 },

                        facingMode: "user"

                    },

                    audio: false

                });

            // Prevent delayed permission requests from
            // activating the camera after completion.

            if (

                version !== requestVersion

                || !isStudying()

            ) {

                newStream.getTracks().forEach(track => {

                    track.stop();

                });

                if (version === requestVersion) {

                    stopCamera();

                }

                return;

            }

            stream = newStream;

            video.srcObject = stream;

            video.hidden = false;

            placeholder.hidden = true;


            // Handle unexpected camera disconnection.

            stream.getVideoTracks().forEach(track => {

                track.addEventListener("ended", () => {

                    if (version !== requestVersion) {

                        return;

                    }

                    stopCamera();

                    showMessage(

                        "Camera disconnected. " +

                        "You may continue without it.",

                        true

                    );

                });

            });

            await video.play();

            if (version !== requestVersion) {

                return;

            }

            setCameraStatus(

                "Camera Active",

                "active"

            );

            showMessage(

                "Camera enabled automatically. Stay focused!"

            );

        } catch (error) {

            if (version !== requestVersion) {

                return;

            }

            stopCamera();

            setCameraStatus(

                "Camera Unavailable",

                "error"

            );

            let errorMessage = (

                "Unable to access the camera. " +

                "You may continue studying."

            );

            if (error.name === "NotAllowedError") {

                errorMessage = (

                    "Camera permission was denied. " +

                    "Check your browser permissions."

                );

            } else if (error.name === "NotFoundError") {

                errorMessage = (

                    "No camera was detected on this device."

                );

            } else if (error.name === "NotReadableError") {

                errorMessage = (

                    "The camera may be in use by another application."

                );

            }

            showMessage(errorMessage, true);

            console.error("Camera error:", error);

        } finally {

            if (version === requestVersion) {

                requestingCamera = false;

                updateButtons();

            }

        }

    }


    // =====================================================
    // FOCUS REMINDERS
    // =====================================================

    function startReminders() {

        if (reminderInterval !== null) return;

        reminderInterval = setInterval(() => {

            if (

                !isStudying()

                || document.hidden

            ) {

                return;

            }

            showMessage(

                reminders[nextReminderIndex]

            );

            nextReminderIndex = (

                nextReminderIndex + 1

            ) % reminders.length;

        }, 300000);

    }

    function stopReminders() {

        if (reminderInterval !== null) {

            clearInterval(reminderInterval);

            reminderInterval = null;

        }

    }


    // =====================================================
    // AUTOMATIC CAMERA SYNCHRONIZATION
    // =====================================================

    function handleSessionChange() {

        const currentStatus = getSessionStatus();

        if (currentStatus === previousStatus) {

            return;

        }

        previousStatus = currentStatus;

        hiddenSince = null;

        if (currentStatus === "in_progress") {

            startReminders();

            showMessage(

                "Your learning session is active. Stay focused!"

            );

            // Automatically start the webcam with the timer.

            if (autoCameraEnabled) {

                startCamera();

            }

        } else {

            stopCamera();

            stopReminders();

            if (currentStatus === "paused") {

                showMessage(

                    "Session paused. Camera turned off."

                );

            } else if (currentStatus === "completed") {

                showMessage(

                    "Session completed. Camera turned off."

                );

            } else {

                showMessage(

                    "Start your study session to enable the camera."

                );

            }

        }

        updateButtons();

    }


    // =====================================================
    // OBSERVE STUDY TIMER STATUS
    // =====================================================

    if (sessionStatus) {

        const observer = new MutationObserver(

            handleSessionChange

        );

        observer.observe(sessionStatus, {

            childList: true,

            characterData: true,

            subtree: true

        });

    }


    // =====================================================
    // BROWSER TAB AWARENESS
    // =====================================================

    document.addEventListener("visibilitychange", () => {

        if (!isStudying()) {

            hiddenSince = null;

            return;

        }

        if (document.hidden) {

            hiddenSince = Date.now();

            return;

        }

        if (hiddenSince === null) {

            return;

        }

        const awaySeconds = Math.floor(

            (Date.now() - hiddenSince) / 1000

        );

        hiddenSince = null;

        if (awaySeconds >= 15) {

            showMessage(

                `Welcome back! This tab was hidden for ` +

                `${awaySeconds} seconds. ` +

                "Continue studying when you are ready.",

                true

            );

        }

    });


    // =====================================================
    // MANUAL CAMERA CONTROLS
    // =====================================================

    enableButton.addEventListener("click", () => {

        startCamera();

    });

    disableButton.addEventListener("click", () => {

        // Respect manual camera deactivation.

        setAutoCameraEnabled(false);

        stopCamera();

        showMessage(

            "Camera disabled. You can continue studying."

        );

    });

    if (autoEnableCheckbox) {

        autoEnableCheckbox.addEventListener("change", () => {

            setAutoCameraEnabled(

                autoEnableCheckbox.checked

            );

            if (autoCameraEnabled && isStudying()) {

                startCamera();

            } else if (!autoCameraEnabled) {

                stopCamera();

            }

        });

    }


    // =====================================================
    // RELEASE CAMERA WHEN LEAVING THE PAGE
    // =====================================================

    window.addEventListener("pagehide", () => {

        pageActive = false;

        stopCamera();

        stopReminders();

        previousStatus = "";

    });

    window.addEventListener("pageshow", () => {

        pageActive = true;

        handleSessionChange();

    });


    // =====================================================
    // INITIALIZE
    // =====================================================

    handleSessionChange();

});