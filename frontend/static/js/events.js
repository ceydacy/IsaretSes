/* Gönüllülük etkinlikleri */
document.addEventListener("DOMContentLoaded", () => {
    const { el, alertBox, formatDate } = window.Dom;
    const LABELS = {
        planned: ["Planlandı", "text-bg-info"],
        completed: ["Tamamlandı", "text-bg-success"],
        cancelled: ["İptal edildi", "text-bg-secondary"]
    };
    const status = document.getElementById("eventStatus");
    const list = document.getElementById("eventList");
    const filter = document.getElementById("eventFilter");

    async function load() {
        try {
            const { data } = await window.ApiClient.get(`/api/events?status=${filter.value}`);
            alertBox(status, data.events.length ? "" : "Gösterilecek etkinlik yok.", "secondary");
            list.replaceChildren(...data.events.map((event) => {
                const [label, color] = LABELS[event.status];
                return el("div", { class: "col-md-6" },
                    el("article", { class: "is-card p-4 h-100" },
                        el("span", { class: `badge ${color} mb-2` }, label),
                        el("h2", { class: "h5 fw-bold" }, event.title),
                        el("p", { class: "small text-secondary mb-2" },
                            [formatDate(event.event_date), event.location].filter(Boolean).join(" · ")),
                        el("p", { class: "mb-0" }, event.description)));
            }));
        } catch (error) {
            list.replaceChildren();
            alertBox(status, error.message);
        }
    }

    filter.addEventListener("change", load);
    load();
});
