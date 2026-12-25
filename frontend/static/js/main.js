/*
 * İşaretSes — Ortak Frontend Yardımcıları (main.js)
 * Tüm sayfalarda base.html üzerinden yüklenir.
 * İçerik:
 *   1. Aktif navigasyon bağlantısı ve aria-current
 *   2. Toast bildirim sistemi (IsaretSes.showToast)
 *   3. Buton loading göstergesi (IsaretSes.setLoading)
 *   4. Klavye erişilebilirliği (Escape ile mobil menü, skip-link odağı)
 *   5. Güvenli HTML kaçış yardımcısı (IsaretSes.escapeHtml)
 */

(function () {
    "use strict";

    const TOAST_CONTAINER_ID = "isToastContainer";

    const TOAST_TYPES = {
        success: { bg: "text-bg-success", role: "status", live: "polite", label: "Başarılı" },
        info: { bg: "text-bg-primary", role: "status", live: "polite", label: "Bilgi" },
        warning: { bg: "text-bg-warning", role: "status", live: "polite", label: "Uyarı" },
        danger: { bg: "text-bg-danger", role: "alert", live: "assertive", label: "Hata" }
    };

    function escapeHtml(text) {
        const div = document.createElement("div");
        div.textContent = text == null ? "" : String(text);
        return div.innerHTML;
    }

    function ensureToastContainer() {
        let container = document.getElementById(TOAST_CONTAINER_ID);
        if (container) {
            return container;
        }

        container = document.createElement("div");
        container.id = TOAST_CONTAINER_ID;
        container.className = "toast-container position-fixed bottom-0 end-0 p-3";
        container.style.zIndex = "1080";
        document.body.appendChild(container);
        return container;
    }

    function showToast(message, type = "info", delay = 4000) {
        const config = TOAST_TYPES[type] || TOAST_TYPES.info;
        const container = ensureToastContainer();

        const toastEl = document.createElement("div");
        toastEl.className = `toast align-items-center ${config.bg} border-0`;
        toastEl.setAttribute("role", config.role);
        toastEl.setAttribute("aria-live", config.live);
        toastEl.setAttribute("aria-atomic", "true");

        const closeBtnClass = type === "warning" ? "btn-close me-2 m-auto" : "btn-close btn-close-white me-2 m-auto";
        toastEl.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">
                    <span class="visually-hidden">${escapeHtml(config.label)}: </span>${escapeHtml(message)}
                </div>
                <button type="button" class="${closeBtnClass}" data-bs-dismiss="toast" aria-label="Bildirimi kapat"></button>
            </div>
        `;

        container.appendChild(toastEl);

        if (window.bootstrap && window.bootstrap.Toast) {
            const toast = new window.bootstrap.Toast(toastEl, { delay });
            toastEl.addEventListener("hidden.bs.toast", () => toastEl.remove());
            toast.show();
            return toast;
        }

        // Bootstrap JS yüklenemezse sade görünürlük fallback'i
        toastEl.classList.add("show");
        toastEl.querySelector("[data-bs-dismiss='toast']")?.addEventListener("click", () => toastEl.remove());
        window.setTimeout(() => toastEl.remove(), delay);
        return null;
    }

    function setLoading(button, isLoading, loadingText = "Yükleniyor...") {
        if (!button) {
            return;
        }

        if (isLoading) {
            if (!button.dataset.originalHtml) {
                button.dataset.originalHtml = button.innerHTML;
            }
            button.disabled = true;
            button.setAttribute("aria-busy", "true");
            button.innerHTML = `
                <span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>${escapeHtml(loadingText)}
            `;
        } else {
            button.disabled = false;
            button.removeAttribute("aria-busy");
            if (button.dataset.originalHtml) {
                button.innerHTML = button.dataset.originalHtml;
                delete button.dataset.originalHtml;
            }
        }
    }

    function normalizePath(href) {
        if (!href) {
            return "";
        }
        const cleaned = href.split("#")[0].split("?")[0].replace(/\/+$/, "");
        const lastSegment = cleaned.split("/").pop() || "index.html";
        return lastSegment.replace(/\.html$/i, "") || "index";
    }

    function highlightActiveNavLink() {
        const currentPage = normalizePath(window.location.pathname || "index.html");
        const navLinks = document.querySelectorAll(".is-navbar .nav-link");

        navLinks.forEach((link) => {
            const linkPage = normalizePath(link.getAttribute("href"));
            const isActive = linkPage === currentPage;
            link.classList.toggle("active", isActive);
            if (isActive) {
                link.setAttribute("aria-current", "page");
            } else {
                link.removeAttribute("aria-current");
            }
        });
    }

    function setupKeyboardHelpers() {
        const skipLink = document.querySelector(".skip-link");
        const mainContent = document.getElementById("main-content");

        if (skipLink && mainContent) {
            skipLink.addEventListener("click", () => {
                mainContent.focus();
            });
        }

        document.addEventListener("keydown", (event) => {
            if (event.key !== "Escape") {
                return;
            }
            const openNav = document.getElementById("mainNav");
            if (openNav && openNav.classList.contains("show") && window.bootstrap?.Collapse) {
                window.bootstrap.Collapse.getOrCreateInstance(openNav).hide();
            }
        });
    }

    document.addEventListener("DOMContentLoaded", () => {
        highlightActiveNavLink();
        setupKeyboardHelpers();
    });

    window.IsaretSes = {
        ...(window.IsaretSes || {}),
        escapeHtml,
        showToast,
        setLoading
    };
})();
