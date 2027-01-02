/* Eğitim içerikleri */
document.addEventListener("DOMContentLoaded", async () => {
    const { el, show, alertBox } = window.Dom;
    const LEVELS = { beginner: "Başlangıç", intermediate: "Orta", advanced: "İleri" };
    const status = document.getElementById("lessonStatus");
    const list = document.getElementById("lessonList");
    const detail = document.getElementById("lessonDetail");

    async function openLesson(id) {
        try {
            const { data } = await window.ApiClient.get(`/api/lessons/${id}`);
            const { lesson } = data;
            const mediaNode = lesson.media_url && window.Dom.mediaPreview
                ? window.Dom.mediaPreview(lesson.media_url, `${lesson.title} eğitim medyası`)
                : null;
            detail.replaceChildren(
                el("h2", { class: "h4 fw-bold", tabindex: "-1" }, lesson.title),
                ...(mediaNode ? [mediaNode] : []),
                el("p", { style: "white-space: pre-line;" }, lesson.content),
                el("a", { class: "btn btn-accent", href: `quiz.html?lesson=${lesson.id}` }, "Mini teste geç"));
            show(detail, true);
            detail.querySelector("h2").focus();
        } catch (error) {
            alertBox(status, error.message);
        }
    }

    try {
        const { data } = await window.ApiClient.get("/api/lessons");
        if (!data.lessons.length) {
            alertBox(status, "Henüz yayınlanmış eğitim içeriği yok.", "secondary");
            return;
        }
        alertBox(status, "");
        list.replaceChildren(...data.lessons.map((lesson) =>
            el("div", { class: "col-md-6 col-lg-4" },
                el("article", { class: "is-card p-4 h-100 d-flex flex-column" },
                    el("span", { class: "badge text-bg-light border align-self-start mb-2" }, LEVELS[lesson.difficulty]),
                    el("h2", { class: "h5 fw-bold" }, lesson.title),
                    el("p", { class: "text-secondary" }, lesson.description),
                    el("button", {
                        type: "button", class: "btn btn-accent mt-auto align-self-start",
                        "aria-label": `${lesson.title}: eğitimi aç`,
                        onclick: () => openLesson(lesson.id)
                    }, "Eğitimi aç")))));
    } catch (error) {
        alertBox(status, error.message);
    }
});
