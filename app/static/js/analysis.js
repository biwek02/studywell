document.addEventListener("DOMContentLoaded", () => {

    const dataElement = document.getElementById(
        "analysis-data"
    );

    if (!dataElement) return;

    const tasks = JSON.parse(
        dataElement.textContent
    ).map(task => ({
        ...task,
        selected: true
    }));

    const categories = [
        "exam",
        "quiz",
        "homework",
        "assignment",
        "project",
        "lab",
        "reading",
        "revision",
        "study"
    ];

    const taskList = document.getElementById(
        "task-list"
    );

    function updateSummary() {

        const selected = tasks.filter(
            task => task.selected
        );

        document.getElementById(
            "task-count"
        ).textContent = selected.length;

        document.getElementById(
            "total-minutes"
        ).textContent = selected.reduce(
            (total, task) =>
                total + (
                    Number(task.estimated_minutes) || 0
                ),
            0
        );
    }

    function createField(labelText, input) {

        const wrapper = document.createElement("div");

        wrapper.className = "task-field";

        const label = document.createElement("label");

        label.textContent = labelText;

        label.appendChild(input);
        wrapper.appendChild(label);

        return wrapper;
    }

    function renderTasks() {

        taskList.replaceChildren();

        tasks.forEach((task, index) => {

            const card = document.createElement("div");

            card.className = "review-task";

            const header = document.createElement("div");

            header.className = "review-task-header";

            const checkbox = document.createElement("input");

            checkbox.type = "checkbox";
            checkbox.checked = task.selected;

            checkbox.addEventListener("change", () => {

                task.selected = checkbox.checked;

                updateSummary();

            });

            const includeLabel = document.createElement("label");

            includeLabel.append(
                checkbox,
                " Include Task"
            );

            const removeButton = document.createElement("button");

            removeButton.type = "button";
            removeButton.className = "btn btn-danger";
            removeButton.textContent = "Remove";

            removeButton.addEventListener("click", () => {

                tasks.splice(index, 1);

                renderTasks();

            });

            header.append(
                includeLabel,
                removeButton
            );

            const title = document.createElement("input");

            title.type = "text";
            title.maxLength = 200;
            title.value = task.title || "";

            title.addEventListener("input", () => {

                task.title = title.value;

            });

            const category = document.createElement("select");

            categories.forEach(type => {

                const option = document.createElement("option");

                option.value = type;

                option.textContent =
                    type.charAt(0).toUpperCase() +
                    type.slice(1);

                category.appendChild(option);

            });

            category.value = task.task_type || "study";

            category.addEventListener("change", () => {

                task.task_type = category.value;

            });

            const deadline = document.createElement("input");

            deadline.type = "date";
            deadline.value = task.due_date || "";

            deadline.addEventListener("change", () => {

                task.due_date = deadline.value;

            });

            const minutes = document.createElement("input");

            minutes.type = "number";
            minutes.min = 5;
            minutes.max = 1440;
            minutes.value = task.estimated_minutes || 45;

            minutes.addEventListener("input", () => {

                task.estimated_minutes = minutes.value;

                updateSummary();

            });

            const fields = document.createElement("div");

            fields.className = "review-fields";

            fields.append(
                createField("Task Title", title),
                createField("Category", category),
                createField("Deadline", deadline),
                createField("Study Minutes", minutes)
            );

            card.append(header, fields);

            if (task.original_date) {

                const source = document.createElement("p");

                source.className = "source-text";

                source.textContent =
                    "Detected date: " +
                    task.original_date;

                card.appendChild(source);

            }

            if (!task.due_date) {

                const warning = document.createElement("p");

                warning.className = "review-warning";

                warning.textContent =
                    "No confirmed deadline. Please review.";

                card.appendChild(warning);

            }

            taskList.appendChild(card);

        });

        updateSummary();
    }

    document.getElementById(
        "add-task"
    ).addEventListener("click", () => {

        tasks.push({
            title: "",
            task_type: "study",
            due_date: "",
            estimated_minutes: 45,
            description: "",
            selected: true
        });

        renderTasks();

    });

    document.getElementById(
        "confirmation-form"
    ).addEventListener("submit", event => {

        const selected = tasks.filter(
            task => task.selected
        );

        if (!selected.length) {

            event.preventDefault();

            alert("Select at least one task.");

            return;
        }

        for (const task of selected) {

            const minutes = Number(
                task.estimated_minutes
            );

            if (
                !task.title.trim() ||
                !Number.isInteger(minutes) ||
                minutes < 5 ||
                minutes > 1440
            ) {

                event.preventDefault();

                alert(
                    "Check all selected task titles " +
                    "and study durations."
                );

                return;
            }
        }

        document.getElementById(
            "tasks-json"
        ).value = JSON.stringify(selected);

    });

    renderTasks();

});