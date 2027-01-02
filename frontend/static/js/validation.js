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
            const missing = type === "checkbox" ? !input.checked : !value;

            if (input.hasAttribute("required") && missing) {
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
                    setFieldError(input, "Parolalar birbiriyle eşleşmiyor.");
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
                btn.setAttribute("aria-label", nextType === "text" ? "Parolayı gizle" : "Parolayı göster");
                const icon = btn.querySelector("i");
                if (icon) {
                    icon.classList.toggle("bi-eye", nextType === "password");
                    icon.classList.toggle("bi-eye-slash", nextType === "text");
                }
            });
        });
    }

    function initForms() {
        document.querySelectorAll("form[data-validate], #loginForm, #registerForm").forEach((form) => {
            form.setAttribute("novalidate", "novalidate");

            form.addEventListener("submit", async (event) => {
                // Form hiçbir durumda tarayıcı tarafından gönderilmez;
                // aksi hâlde parola adres çubuğunda görünebilirdi.
                event.preventDefault();
                if (!validateForm(form)) {
                    form.querySelector(".is-invalid")?.focus();
                    return;
                }

                const alertEl = document.querySelector("#loginFeedback, #registerFeedback, [data-form-feedback]");
                const button = form.querySelector("button[type=submit]");
                button.disabled = true;
                try {
                    const result = await window.ApiClient.post(
                        form.dataset.endpoint,
                        Object.fromEntries(new FormData(form).entries())
                    );
                    window.Dom.alertBox(alertEl, result.message, "success");
                    if (!form.dataset.redirect) {
                        button.disabled = false;
                        return;
                    }
                    const isAdmin = Boolean(result?.data?.csrf_token && result?.data?.user?.role === "admin");
                    window.location.assign(isAdmin ? "/admin" : form.dataset.redirect);
                } catch (error) {
                    button.disabled = false;
                    window.Dom.alertBox(alertEl, error.message);
                    const fields = error.payload?.data?.fields || {};
                    Object.entries(fields).forEach(([name, message]) => {
                        setFieldError(form.elements[name], message);
                    });
                }
            });

            form.querySelectorAll("input, select, textarea").forEach((input) => {
                input.addEventListener("input", () => clearFieldError(input));
            });
        });
    }

    /* E-postadaki bağlantı: /reset-password#token=... */
    function initLinkToken() {
        const input = document.querySelector("[data-token-from-link]");
        if (!input) return;
        input.value = new URLSearchParams(window.location.hash.slice(1)).get("token") || "";
        if (input.value) return;
        input.form.querySelector("button[type=submit]").disabled = true;
        window.Dom.alertBox(
            document.querySelector("[data-form-feedback]"),
            "Bağlantı eksik. E-postadaki bağlantının tamamını açın veya yeni bir bağlantı isteyin."
        );
    }

    document.addEventListener("DOMContentLoaded", () => {
        initLinkToken();
        initPasswordToggles();
        initForms();
    });
})();