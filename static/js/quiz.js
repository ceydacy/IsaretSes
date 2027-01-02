/* Mini test: puan ve doğru cevaplar yalnızca sunucudan gelir */
document.addEventListener("DOMContentLoaded", () => {
    const { el, show, alertBox, formatDate } = window.Dom;
    const status = document.getElementById("quizStatus");
    const select = document.getElementById("quizLesson");
    const form = document.getElementById("quizForm");
    const questionsBox = document.getElementById("quizQuestions");
    const submitBtn = document.getElementById("quizSubmit");
    const historyBody = document.getElementById("attemptRows");
    if (!form) return; // giriş yapılmamış

    function questionField(question, index) {
        return el("fieldset", { class: "is-card p-4 mb-3", "data-question": question.id },
            el("legend", { class: "h6 fw-bold" }, `${index + 1}. ${question.question_text}`),
            ...Object.entries(question.options).map(([key, text]) => {
                const id = `q${question.id}${key}`;
                return el("div", { class: "form-check" },
                    el("input", { class: "form-check-input", type: "radio", name: question.id, id, value: key }),
                    el("label", { class: "form-check-label", for: id }, `${key}) ${text}`));
            }),
            el("div", { class: "small mt-2 fw-semibold", "data-result": true }));
    }

    async function loadQuestions() {
        show(form, false);
        if (!select.value) return;
        try {
            const { data } = await window.ApiClient.get(`/api/lessons/${select.value}/questions`);
            if (!data.questions.length) {
                alertBox(status, "Bu derse henüz soru eklenmedi.", "secondary");
                return;
            }
            alertBox(status, "");
            questionsBox.replaceChildren(...data.questions.map(questionField));
            submitBtn.disabled = false;
            show(form, true);
        } catch (error) {
            alertBox(status, error.message);
        }
    }

    async function loadHistory() {
        const { data } = await window.ApiClient.get("/api/attempts/me?per_page=10");
        historyBody.replaceChildren(...(data.items.length
            ? data.items.map((item) => el("tr", {},
                el("td", {}, item.lesson_title),
                el("td", {}, `${item.correct_answers} / ${item.total_questions}`),
                el("td", {}, String(item.score)),
                el("td", {}, formatDate(item.completed_at))))
            : [el("tr", {}, el("td", { colspan: 4 }, "Henüz test çözmediniz."))]));
    }

    function showResults(data) {
        data.results.forEach((result) => {
            const field = questionsBox.querySelector(`[data-question="${result.question_id}"]`);
            field.disabled = true;
            const box = field.querySelector("[data-result]");
            box.classList.add(result.is_correct ? "text-success" : "text-danger");
            box.textContent = `${result.is_correct ? "Doğru" : `Yanlış. Doğru cevap: ${result.correct_option}`}. ${result.explanation}`;
        });
        alertBox(status, `Puanınız: ${data.score} (${data.correct_answers} / ${data.total_questions} doğru)`,
            data.score >= 50 ? "success" : "warning");
        status.scrollIntoView({ block: "center" });
    }

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        submitBtn.disabled = true; // çift tıklamada iki sonuç kaydedilmesin
        const answers = Object.fromEntries(new FormData(form).entries());
        try {
            const { data } = await window.ApiClient.post(`/api/lessons/${select.value}/submit`, { answers });
            showResults(data);
            await loadHistory();
        } catch (error) {
            submitBtn.disabled = false;
            alertBox(status, error.message);
        }
    });
    select.addEventListener("change", loadQuestions);

    (async () => {
        try {
            const { data } = await window.ApiClient.get("/api/lessons");
            select.append(...data.lessons.map((lesson) => el("option", { value: lesson.id }, lesson.title)));
            if (!data.lessons.length) alertBox(status, "Henüz yayınlanmış test yok.", "secondary");
            const wanted = new URLSearchParams(window.location.search).get("lesson");
            if (data.lessons.some((lesson) => String(lesson.id) === wanted)) {
                select.value = wanted;
                await loadQuestions();
            }
            await loadHistory();
        } catch (error) {
            alertBox(status, error.message);
        }
    })();
});
