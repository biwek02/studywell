document.addEventListener("DOMContentLoaded", function () {

    const quiz = document.getElementById("quiz-attempt");

    if (!quiz) {
        return;
    }

    const answerUrl = quiz.dataset.answerUrl;

    const csrfToken = document.getElementById(
        "quiz-csrf-token"
    ).value;

    const questions = Array.from(
        document.querySelectorAll(".quiz-question")
    );

    const answers = document.querySelectorAll(".quiz-answer");

    const saveStatus = document.getElementById(
        "answer-save-status"
    );

    const saveExit = document.getElementById(
        "save-exit-quiz"
    );

    const retryButton = document.getElementById(
        "retry-save"
    );

    const savedAnswers = new Map();

    const pendingAnswers = new Map();

    let saveTimer = null;

    let activeSave = null;

    let exiting = false;


    // Read the current answer

    function getQuestionAnswer(question) {

        const selected = question.querySelector(
            'input[type="radio"]:checked'
        );

        if (selected) {
            return selected.value;
        }

        const textInput = question.querySelector(
            'input[type="text"]'
        );

        if (textInput) {
            return textInput.value.trim();
        }

        return "";

    }


    // Display saving status

    function setSaveStatus(message, type = "") {

        saveStatus.textContent = message;

        saveStatus.className = "answer-save-status";

        if (type) {
            saveStatus.classList.add(type);
        }

        retryButton.hidden = type !== "error";

    }


    // Highlight selected answers

    function updateSelectedOptions() {

        document.querySelectorAll(".quiz-option")
            .forEach(option => {

                const input = option.querySelector("input");

                option.classList.toggle(
                    "selected",
                    Boolean(input && input.checked)
                );

            });

    }


    // Update the progress bar

    function updateProgress() {

        let answered = 0;

        questions.forEach(question => {

            const questionId = question.dataset.questionId;

            const answer = getQuestionAnswer(question);

            const hasAnswer = answer.length > 0;

            if (hasAnswer) {
                answered++;
            }

            const navigation = document.getElementById(
                `navigation-${questionId}`
            );

            if (navigation) {

                navigation.classList.toggle(
                    "answered",
                    hasAnswer
                );

            }

        });

        const total = questions.length;

        const percentage = total
            ? Math.round(answered / total * 100)
            : 0;

        document.getElementById(
            "answered-count"
        ).textContent = `${answered} of ${total} answered`;

        document.getElementById(
            "progress-percentage"
        ).textContent = `${percentage}%`;

        document.getElementById(
            "quiz-progress-fill"
        ).style.width = `${percentage}%`;

    }


    // Send an answer to Flask

    async function saveAnswer(questionId, answer) {

        const response = await fetch(answerUrl, {

            method: "POST",

            credentials: "same-origin",

            headers: {

                "Content-Type": "application/json",

                "X-CSRFToken": csrfToken

            },

            body: JSON.stringify({

                question_id: Number(questionId),

                student_answer: answer

            })

        });

        const result = await response.json().catch(() => null);

        if (!response.ok || !result || !result.success) {

            throw new Error(
                result?.message || "Unable to save answer."
            );

        }

        return result;

    }


    // Save pending answers one at a time

    async function processPendingAnswers() {

        try {

            while (pendingAnswers.size > 0) {

                const [questionId, answer] =
                    pendingAnswers.entries().next().value;

                setSaveStatus(
                    "Saving your answers...",
                    "saving"
                );

                await saveAnswer(questionId, answer);

                savedAnswers.set(questionId, answer);

                // Preserve newer edits made during the request.

                if (pendingAnswers.get(questionId) === answer) {

                    pendingAnswers.delete(questionId);

                }

            }

            setSaveStatus(
                "All answers saved successfully.",
                "saved"
            );

            return true;

        } catch (error) {

            console.error("Quiz saving error:", error);

            setSaveStatus(
                "Unable to save answers. Please retry.",
                "error"
            );

            return false;

        }

    }


    // Prevent simultaneous save requests

    function flushAnswers() {

        clearTimeout(saveTimer);

        if (activeSave) {
            return activeSave;
        }

        activeSave = processPendingAnswers().finally(() => {

            activeSave = null;

        });

        return activeSave;

    }


    // Schedule automatic saving

    function queueAnswer(question, delay) {

        const questionId = question.dataset.questionId;

        const answer = getQuestionAnswer(question);

        if (
            !activeSave &&
            savedAnswers.get(questionId) === answer
        ) {

            pendingAnswers.delete(questionId);

        } else {

            pendingAnswers.set(questionId, answer);

        }

        clearTimeout(saveTimer);

        if (pendingAnswers.size === 0 && !activeSave) {

            setSaveStatus(
                "All answers saved.",
                "saved"
            );

            return;

        }

        setSaveStatus(
            "Unsaved changes...",
            "saving"
        );

        saveTimer = setTimeout(() => {

            flushAnswers();

        }, delay);

    }


    // Remember answers already saved in SQLite

    questions.forEach(question => {

        const questionId = question.dataset.questionId;

        savedAnswers.set(
            questionId,
            getQuestionAnswer(question)
        );

    });


    // Listen for answer changes

    answers.forEach(answer => {

        const eventName = answer.type === "text"
            ? "input"
            : "change";

        answer.addEventListener(eventName, function () {

            const question = answer.closest(".quiz-question");

            updateSelectedOptions();

            updateProgress();

            const delay = answer.type === "text"
                ? 700
                : 0;

            queueAnswer(question, delay);

        });

    });


    // Retry failed saves

    retryButton.addEventListener("click", function () {

        flushAnswers();

    });


    // Save all answers before leaving

    saveExit.addEventListener("click", async function (event) {

        event.preventDefault();

        if (exiting) {
            return;
        }

        exiting = true;

        answers.forEach(answer => {

            answer.disabled = true;

        });

        const success = await flushAnswers();

        if (success && pendingAnswers.size === 0) {

            window.location.href = saveExit.href;

        } else {

            exiting = false;

            answers.forEach(answer => {

                answer.disabled = false;

            });

            setSaveStatus(
                "Please retry saving before leaving.",
                "error"
            );

        }

    });


    // Warn before closing with unsaved answers

    window.addEventListener("beforeunload", function (event) {

        if (pendingAnswers.size > 0 || activeSave) {

            event.preventDefault();

            event.returnValue = "";

        }

    });


    // Initialize the quiz interface

    updateSelectedOptions();

    updateProgress();

    setSaveStatus(
        "Your answers are saved automatically.",
        "saved"
    );

});