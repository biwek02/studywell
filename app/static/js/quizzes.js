document.addEventListener("DOMContentLoaded", function () {

    const courseSelect = document.getElementById("course-select");
    const topicSelect = document.getElementById("topic-select");

    if (!courseSelect || !topicSelect) {
        return;
    }

    const topics = Array.from(
        topicSelect.options
    ).filter(option => option.value).map(option => ({
        id: option.value,
        title: option.textContent.trim(),
        courseId: option.dataset.course
    }));

    function updateTopics() {

        const courseId = courseSelect.value;

        topicSelect.replaceChildren();

        topicSelect.add(
            new Option("Select Topic", "")
        );

        const filteredTopics = topics.filter(topic =>
            !courseId || topic.courseId === courseId
        );

        filteredTopics.forEach(topic => {

            topicSelect.add(
                new Option(topic.title, topic.id)
            );

        });

        topicSelect.disabled = filteredTopics.length === 0;

    }

    courseSelect.addEventListener("change", updateTopics);

    updateTopics();

});