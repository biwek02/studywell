document.addEventListener("DOMContentLoaded", async () => {

    const container = document.getElementById(
        "topic-automation"
    );

    if (!container) {
        return;
    }

    const importUrl = container.dataset.importUrl;

    const csrfToken = container.dataset.csrfToken;

    const statusText = document.getElementById(
        "topic-sync-status"
    );

    if (!importUrl || !csrfToken) {
        return;
    }

    try {

        if (statusText) {

            statusText.textContent =
                "Checking for new academic tasks...";

        }

        const response = await fetch(importUrl, {

            method: "POST",

            headers: {

                "Content-Type": "application/json",

                "X-CSRFToken": csrfToken,

                "Accept": "application/json"

            },

            credentials: "same-origin",

            body: JSON.stringify({})

        });

        if (!response.ok) {

            throw new Error(
                "Automatic import request failed."
            );

        }

        const result = await response.json();

        if (!result.success) {

            throw new Error(
                result.error || "Import failed."
            );

        }

        if (result.created > 0) {

            if (statusText) {

                statusText.textContent =
                    `${result.created} new topics imported.`;

                statusText.className =
                    "topic-sync-status sync-success";

            }

            window.location.reload();

            return;

        }

        if (statusText) {

            if (result.conflicts > 0) {

                statusText.textContent =
                    `${result.conflicts} topic name conflicts require review.`;

                statusText.className =
                    "topic-sync-status sync-warning";

            } else {

                statusText.textContent =
                    "All confirmed tasks are synchronized.";

                statusText.className =
                    "topic-sync-status sync-success";

            }

        }

    } catch (error) {

        console.error(
            "Topic import error:",
            error
        );

        if (statusText) {

            statusText.textContent =
                "Automatic import unavailable. Use manual import.";

            statusText.className =
                "topic-sync-status sync-warning";

        }

    }

});