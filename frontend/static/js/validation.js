/* İşaretSes Form Doğrulama ve Şifre Görünürlüğü Modülü */
(() => {
    function setFieldError(input, message) {
        if (!input) return;
        input.classList.add("is-invalid");
        input.classList.remove("is-valid");
        input.setAttribute("aria-invalid", "true");

        let feedback = input.parentElement?.querySelector(".invalid-feedback");
        if (!feedback) {
            feedback = document.createElement("div");
            feedback.className = "invalid-feedback";
            input.insertAdjacentElement("afterend", feedback);
        }
        feedback.textContent = message;
    }

    function clearFieldError(input) {
        if (!input) return;
        input.classList.remove("is-invalid");
        input.removeAttribute("aria-invalid");
        const feedback = input.parentElement?.querySelector(".invalid-feedback");
        if (feedback) feedback.textContent = "";
    }

    function validateForm(form) {
        let valid = true;
        const inputs = Array.from(form.querySelectorAll("input, select, textarea"));

        inputs.forEach((input) => {
            if (input.disabled || input.type === "hidden") return;
            clearFieldError(input);

            const value = (input.value || "").trim();
            const type = input.getAttribute("type");

            if (input.hasAttribute("required") && !value) {
                setFieldError(input, "Bu alanın doldurulması zorunludur.");
                valid = false;
                return;
            }

            if (value && type === "email") {
                const emailOk = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);
                if (!emailOk) {
                    setFieldError(input, "Geçerli bir e-posta adresi girin.");
                    valid = false;
                    return;
                }
            }

            const minLen = Number(input.getAttribute("minlength") || 0);
            if (value && minLen > 0 && value.length < minLen) {
                setFieldError(input, `En az ${minLen} karakter girmelisiniz.`);
                valid = false;
                return;
            }

            if (input.hasAttribute("data-password-confirm")) {
                const targetSelector = input.getAttribute("data-password-confirm");
                const source = form.querySelector(targetSelector) || document.querySelector(targetSelector);
                if (source && input.value !== source.value) {
                    setFieldError(input, "Şifreler birbiriyle eşleşmiyor.");
                    valid = false;
                }
            }
        });

        return valid;
    }

    function initPasswordToggles() {
        document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
            btn.addEventListener("click", () => {
                const selector = btn.getAttribute("data-toggle-password");
                const input = selector ? document.querySelector(selector) : btn.closest(".input-group")?.querySelector("input");
                if (!input) return;

                const nextType = input.type === "password" ? "text" : "password";
                input.type = nextType;
                btn.setAttribute("aria-pressed", String(nextType === "text"));
            });
        });
    }

    function initForms() {
        document.querySelectorAll("form[data-validate], #loginForm, #registerForm").forEach((form) => {
            form.setAttribute("novalidate", "novalidate");

            form.addEventListener("submit", async (event) => {
                const isValid = validateForm(form);
                if (!isValid) {
                    event.preventDefault();
                    const firstInvalid = form.querySelector(".is-invalid");
                    firstInvalid?.focus();
                    return;
                }

                const endpoint = form.getAttribute("data-endpoint");
                if (endpoint && window.ApiClient) {
                    event.preventDefault();
                    const formData = Object.fromEntries(new FormData(form).entries());
                    const statusEl = form.querySelector("[data-form-status]") || document.querySelector("[data-form-status]");
                    try {
                        await window.ApiClient.post(endpoint, formData);
                        if (statusEl) {
                            statusEl.className = "alert alert-success mt-3";
                            statusEl.textContent = "İşlem başarıyla tamamlandı.";
                        }
                    } catch (error) {
                        if (statusEl) {
                            statusEl.className = "alert alert-danger mt-3";
                            statusEl.textContent = error.message || "İşlem sırasında bir hata oluştu.";
                        }
                    }
                }
            });

            form.querySelectorAll("input, select, textarea").forEach((input) => {
                input.addEventListener("input", () => clearFieldError(input));
            });
        });
    }

    document.addEventListener("DOMContentLoaded", () => {
        initPasswordToggles();
        initForms();
    });
})();