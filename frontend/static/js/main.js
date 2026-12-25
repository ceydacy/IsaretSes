/* Bütün sayfalarda çalışan ortak davranışlar */
document.addEventListener("DOMContentLoaded", () => {
    const logoutBtn = document.getElementById("logoutBtn");
    logoutBtn?.addEventListener("click", async () => {
        logoutBtn.disabled = true;
        try {
            await window.ApiClient.post("/api/auth/logout", {});
        } catch (error) {
            if (error.status !== 401) {
                logoutBtn.disabled = false;
                window.alert(error.message);
                return;
            }
        }
        window.location.assign("/");
    });
});
