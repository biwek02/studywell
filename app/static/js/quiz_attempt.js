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
        // =====================================================
    // QUIZ SUBMISSION
    // =====================================================

    const submitButton = document.getElementById(
        "submit-quiz"
    );

    const submitStatus = document.getElementById(
        "quiz-submit-status"
    );

    const submitUrl = quiz.dataset.submitUrl;


    function setSubmissionStatus(message, type = "") {

        submitStatus.textContent = message;

        submitStatus.className = "answer-save-status";

        if (type) {

            submitStatus.classList.add(type);

        }

    }


    function lockQuiz(locked) {

        answers.forEach(answer => {

            answer.disabled = locked;

        });

        submitButton.disabled = locked;

        retryButton.disabled = locked;

        saveExit.setAttribute(
            "aria-disabled",
            String(locked)
        );

        saveExit.style.pointerEvents = locked
            ? "none"
            : "";

        document.querySelectorAll(
            ".quiz-attempt-footer form button"
        ).forEach(button => {

            button.disabled = locked;

        });

    }


    function countUnansweredQuestions() {

        return questions.filter(

            question => !getQuestionAnswer(question)

        ).length;

    }


    async function submitQuiz() {

        if (exiting) return;

        const unanswered = countUnansweredQuestions();

        const confirmation = unanswered > 0

            ? `You have ${unanswered} unanswered question(s). ` +

              "Unanswered questions receive zero points. " +

              "Submit anyway?"

            : "Submit your quiz? You cannot change your " +

              "answers after submission.";

        if (!window.confirm(confirmation)) {

            return;

        }

        exiting = true;

        lockQuiz(true);

        submitButton.textContent = "Submitting...";

        try {

            // Capture any answer changes not yet queued.

            questions.forEach(question => {

                const questionId = question.dataset.questionId;

                const answer = getQuestionAnswer(question);

                if (

                    savedAnswers.get(questionId) !== answer ||

                    pendingAnswers.has(questionId)

                ) {

                    pendingAnswers.set(questionId, answer);

                }

            });


            // Save all pending answers.

            setSubmissionStatus(

                "Saving your remaining answers...",

                "saving"

            );

            const saved = await flushAnswers();

            if (!saved || pendingAnswers.size > 0) {

                throw new Error(

                    "Some answers could not be saved. " +

                    "Please retry."

                );

            }


            // Submit answers to Flask for grading.

            setSubmissionStatus(

                "Evaluating your answers...",

                "saving"

            );

            const response = await fetch(

                submitUrl,

                {

                    method: "POST",

                    credentials: "same-origin",

                    headers: {

                        "Content-Type": "application/json",

                        "Accept": "application/json",

                        "X-CSRFToken": csrfToken

                    },

                    body: JSON.stringify({})

                }

            );

            const result = await response.json()
                .catch(() => null);

            if (

                !response.ok ||

                !result ||

                !result.success

            ) {

                throw new Error(

                    result?.message ||

                    result?.error ||

                    `Quiz submission failed (${response.status}).`

                );

            }


            if (!result.redirect_url) {

                throw new Error(

                    "Quiz submitted, but the results " +

                    "page could not be opened."

                );

            }


            const destination = new URL(
                result.redirect_url,
                window.location.origin
            );

            if (destination.origin !== window.location.origin) {

                throw new Error(
                    "Invalid quiz results URL."
                );

            }


            // Stop camera after successful submission.

            document.dispatchEvent(

                new Event("studywell:session-ended")

            );


            setSubmissionStatus(

                "Quiz graded successfully!",

                "saved"

            );

            submitButton.textContent = "Completed";


            // Open results page.

            window.location.assign(

                destination.href

            );

        } catch (error) {

            console.error(

                "Quiz submission error:",

                error

            );

            setSubmissionStatus(

                error.message,

                "error"

            );

            exiting = false;

            lockQuiz(false);

            submitButton.textContent = "Submit Quiz";

        }

    }


    // Connect the Submit Quiz button.

    if (submitButton && submitStatus && submitUrl) {

        submitButton.addEventListener(

            "click",

            submitQuiz

        );

    } else {

        console.error(

            "Quiz submission configuration is missing."

        );

    }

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