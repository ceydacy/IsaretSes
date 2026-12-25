/*
 * İşaretSes — Form Doğrulama ve Parola Görünürlüğü Modülü (validation.js)
 * login.html ve register.html formlarında istemci tarafı doğrulama yapar.
 * Güvenlik Notu: Parolalar hiçbir zaman tarayıcı depolamasında (localStorage/sessionStorage)
 * veya konsol çıktılarında saklanmaz.
 * Gerçek kimlik doğrulama istekleri Faz 3'te Backend API'ye bağlanacaktır.
 */

(function () {
    "use strict";

    const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

    function setFieldValidity(input, isValid, customMessage) {
        if (!input) {
            return;
        }
        input.classList.toggle("is-valid", isValid);
        input.classList.toggle("is-invalid", !isValid);
        input.setAttribute("aria-invalid", String(!isValid));

        if (typeof customMessage === "string") {
            input.setCustomValidity(isValid ? "" : customMessage);
        }
    }

    function showFeedback(container, message, type = "info") {
        if (!container) {
            return;
        }
        const allowedTypes = ["success", "danger", "warning", "info"];
        const alertType = allowedTypes.includes(type) ? type : "info";
        container.className = `alert alert-${alertType}`;
        container.textContent = message;
    }

    function clearFeedback(container) {
        if (!container) {
            return;
        }
        container.className = "alert d-none";
        container.textContent = "";
    }

    function setupPasswordToggle(buttonId, inputId) {
        const button = document.getElementById(buttonId);
        const input = document.getElementById(inputId);
        if (!button || !input) {
            return;
        }

        button.addEventListener("click", () => {
            const isHidden = input.type === "password";
            input.type = isHidden ? "text" : "password";
            button.setAttribute("aria-pressed", String(isHidden));
            button.setAttribute("aria-label", isHidden ? "Parolayı gizle" : "Parolayı göster");

            const icon = button.querySelector("i");
            if (icon) {
                icon.classList.toggle("bi-eye", !isHidden);
                icon.classList.toggle("bi-eye-slash", isHidden);
            }
        });
    }

    function validateEmail(input) {
        const value = (input.value || "").trim();
        const ok = EMAIL_REGEX.test(value);
        setFieldValidity(input, ok, "Lütfen geçerli bir e-posta adresi girin.");
        return ok;
    }

    function validatePasswordConfirm(passwordInput, confirmInput) {
        const confirmValue = confirmInput.value || "";
        const ok = confirmValue.length > 0 && confirmValue === passwordInput.value;
        setFieldValidity(confirmInput, ok, "Parolalar birbiriyle eşleşmelidir.");
        return ok;
    }

    function focusFirstInvalid(form) {
        const firstInvalid = form.querySelector(".is-invalid");
        if (firstInvalid) {
            firstInvalid.focus();
        }
    }

    function setupLoginForm() {
        const form = document.getElementById("loginForm");
        if (!form) {
            return;
        }

        const emailInput = document.getElementById("loginEmail");
        const passwordInput = document.getElementById("loginPassword");
        const feedback = document.getElementById("loginFeedback");
        const submitBtn = form.querySelector("button[type='submit']");

        setupPasswordToggle("toggleLoginPassword", "loginPassword");

        if (emailInput) {
            emailInput.addEventListener("input", () => {
                if (emailInput.classList.contains("is-invalid") || emailInput.classList.contains("is-valid")) {
                    validateEmail(emailInput);
                }
            });
        }
        if (passwordInput) {
            passwordInput.addEventListener("input", () => {
                if (passwordInput.classList.contains("is-invalid") || passwordInput.classList.contains("is-valid")) {
                    setFieldValidity(passwordInput, passwordInput.value.length > 0);
                }
            });
        }

        form.addEventListener("submit", (event) => {
            event.preventDefault();
            clearFeedback(feedback);

            const emailOk = emailInput ? validateEmail(emailInput) : false;
            const passwordOk = passwordInput ? passwordInput.value.length > 0 : false;
            if (passwordInput) {
                setFieldValidity(passwordInput, passwordOk, "Lütfen parolanızı girin.");
            }

            if (!emailOk || !passwordOk) {
                showFeedback(feedback, "Lütfen formdaki hatalı alanları düzeltip tekrar deneyin.", "danger");
                focusFirstInvalid(form);
                return;
            }

            // Faz 2'de Backend henüz bağlı olmadığı için gerçek oturum açılmaz; açıkça demo uyarısı verilir
            window.IsaretSes?.setLoading?.(submitBtn, true, "Kontrol ediliyor...");
            window.setTimeout(() => {
                window.IsaretSes?.setLoading?.(submitBtn, false);
                showFeedback(
                    feedback,
                    "Form doğrulaması başarılı (Demo modu). Gerçek giriş işlemi Faz 3'te Backend API bağlantısı ile aktifleşecektir.",
                    "info"
                );
                window.IsaretSes?.showToast?.("Giriş formu doğrulandı (Demo modu).", "info");
            }, 350);
        });
    }

    function setupRegisterForm() {
        const form = document.getElementById("registerForm");
        if (!form) {
            return;
        }

        const nameInput = document.getElementById("registerName");
        const emailInput = document.getElementById("registerEmail");
        const passwordInput = document.getElementById("registerPassword");
        const confirmInput = document.getElementById("registerPasswordConfirm");
        const privacyCheckbox = document.getElementById("registerPrivacyAccept");
        const feedback = document.getElementById("registerFeedback");
        const submitBtn = form.querySelector("button[type='submit']");

        setupPasswordToggle("toggleRegisterPassword", "registerPassword");

        if (nameInput) {
            nameInput.addEventListener("input", () => {
                if (nameInput.classList.contains("is-invalid") || nameInput.classList.contains("is-valid")) {
                    setFieldValidity(nameInput, nameInput.value.trim().length >= 2);
                }
            });
        }
        if (emailInput) {
            emailInput.addEventListener("input", () => {
                if (emailInput.classList.contains("is-invalid") || emailInput.classList.contains("is-valid")) {
                    validateEmail(emailInput);
                }
            });
        }
        if (passwordInput && confirmInput) {
            passwordInput.addEventListener("input", () => {
                if (passwordInput.classList.contains("is-invalid") || passwordInput.classList.contains("is-valid")) {
                    setFieldValidity(passwordInput, passwordInput.value.length >= 8);
                }
                if (confirmInput.value.length > 0) {
                    validatePasswordConfirm(passwordInput, confirmInput);
                }
            });
            confirmInput.addEventListener("input", () => {
                validatePasswordConfirm(passwordInput, confirmInput);
            });
        }
        if (privacyCheckbox) {
            privacyCheckbox.addEventListener("change", () => {
                setFieldValidity(privacyCheckbox, privacyCheckbox.checked);
            });
        }

        form.addEventListener("submit", (event) => {
            event.preventDefault();
            clearFeedback(feedback);

            const nameOk = nameInput ? nameInput.value.trim().length >= 2 : false;
            const emailOk = emailInput ? validateEmail(emailInput) : false;
            const passwordOk = passwordInput ? passwordInput.value.length >= 8 : false;
            const confirmOk = passwordInput && confirmInput
                ? validatePasswordConfirm(passwordInput, confirmInput)
                : false;
            const privacyOk = privacyCheckbox ? privacyCheckbox.checked : false;

            if (nameInput) {
                setFieldValidity(nameInput, nameOk, "Lütfen adınızı ve soyadınızı girin.");
            }
            if (passwordInput) {
                setFieldValidity(passwordInput, passwordOk, "Parola en az 8 karakter olmalıdır.");
            }
            if (privacyCheckbox) {
                setFieldValidity(privacyCheckbox, privacyOk);
            }

            if (!nameOk || !emailOk || !passwordOk || !confirmOk || !privacyOk) {
                showFeedback(feedback, "Lütfen tüm zorunlu alanları doğru şekilde doldurun.", "danger");
                focusFirstInvalid(form);
                return;
            }

            // Faz 2'de Backend henüz bağlı olmadığı için parola veya kayıt bilgisi saklanmaz
            window.IsaretSes?.setLoading?.(submitBtn, true, "Kontrol ediliyor...");
            window.setTimeout(() => {
                window.IsaretSes?.setLoading?.(submitBtn, false);
                showFeedback(
                    feedback,
                    "Kayıt formu doğrulaması başarılı (Demo modu). Gerçek kullanıcı kaydı Faz 3'te Backend API bağlantısı ile aktifleşecektir.",
                    "info"
                );
                window.IsaretSes?.showToast?.("Kayıt formu doğrulandı (Demo modu).", "info");
            }, 350);
        });
    }

    function init() {
        setupLoginForm();
        setupRegisterForm();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();
