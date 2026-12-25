/* Geri bildirim formu */
document.addEventListener("DOMContentLoaded", () => {
    const { alertBox } = window.Dom;
    const form = document.getElementById("feedbackForm");
    const status = document.getElementById("feedbackStatus");
    const button = form.querySelector("button[type=submit]");

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const data = new FormData(form);
        if (!data.get("rating")) {
            alertBox(status, "Lütfen 1 ile 5 arasında bir puan seçin.");
            return;
        }
        button.disabled = true;
        try {
            const result = await window.ApiClient.post("/api/feedback", {
                rating: Number(data.get("rating")), comment: data.get("comment")
            });
            form.reset();
            alertBox(status, result.message, "success");
        } catch (error) {
            alertBox(status, error.message);
        } finally {
            button.disabled = false;
        }
    });
});
