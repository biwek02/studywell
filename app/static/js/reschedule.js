document.addEventListener("DOMContentLoaded", () => {

    const container = document.getElementById(
        "reschedule-container"
    );

    if (!container) return;

    const notification = document.getElementById(
        "reschedule-notification"
    );

    const message = document.getElementById(
        "reschedule-message"
    );

    const checkUrl = container.dataset.checkUrl;

    const rescheduleUrl = container.dataset.rescheduleUrl;

    const csrfToken = container.dataset.csrfToken;

    let processing = false;

    function showNotification(text, type) {

        notification.hidden = false;

        notification.className =
            "reschedule-notification " + type;

        message.textContent = text;

    }

    async function checkMissedSessions() {

        if (processing) return;

        processing = true;

        try {

            const response = await fetch(checkUrl, {

                method: "GET",
                credentials: "same-origin",
                cache: "no-store"

            });

            if (!response.ok) {

                throw new Error(
                    "Unable to check missed sessions."
                );

            }

            const analysis = await response.json();

            if (!analysis.requires_rescheduling) {

                return;

            }

            showNotification(
                `${analysis.total_missed_sessions} missed ` +
                `sessions detected. Updating your schedule...`,
                "processing"
            );

            await rescheduleAutomatically();

        } catch (error) {

            showNotification(
                error.message,
                "error"
            );

        } finally {

            processing = false;

        }

    }

    async function rescheduleAutomatically() {

        const response = await fetch(rescheduleUrl, {

            method: "POST",

            credentials: "same-origin",

            headers: {

                "Content-Type": "application/json",
                "X-CSRFToken": csrfToken

            },

            body: JSON.stringify({})

        });

        const result = await response.json();

        if (!response.ok || !result.success) {

            throw new Error(
                result.error || "Rescheduling failed."
            );

        }

        if (!result.rescheduled) {

            notification.hidden = true;

            return;

        }

        let text =
            `Schedule updated. ` +
            `${result.missed_sessions} missed sessions detected. ` +
            `${result.unfinished_minutes} minutes of missed work.`;

        let type = "success";

        if (result.unscheduled_minutes > 0) {

            text +=
                ` ${result.unscheduled_minutes} minutes ` +
                `of total workload remain unscheduled.`;

            type = "warning";

        }

        showNotification(text, type);

        sessionStorage.setItem(
            "studyAIRescheduleResult",
            JSON.stringify({ text, type })
        );

        setTimeout(() => {

            window.location.reload();

        }, 2000);

    }

    const previousResult = sessionStorage.getItem(
        "studyAIRescheduleResult"
    );

    if (previousResult) {

        sessionStorage.removeItem(
            "studyAIRescheduleResult"
        );

        const saved = JSON.parse(previousResult);

        showNotification(
            saved.text,
            saved.type
        );

    } else {

        checkMissedSessions();

    }

});