/*
 * İşaretSes — Backend API İstemcisi Ön Hazırlığı (api.js)
 * Bu dosya yalnızca Faz 3'e hazırlık amacıyla oluşturulmuş temel fetch sarmalayıcısıdır.
 * Faz 2 boyunca aktif bir backend bağlantısı veya veritabanı çağrısı yapılmaz.
 *
 * Aşağıdaki uç nokta (endpoint) yolları taslaktır; Faz 3'te Ali Sadi Akkuş ile
 * ortak API sözleşmesi kesinleştirildiğinde güncellenecektir.
 */

(function () {
    "use strict";

    const DEFAULT_TIMEOUT_MS = 10000;

    // Taslak uç noktalar (henüz kesinleşmedi — Faz 3'te backend ekibiyle doğrulanacak)
    const DRAFT_ENDPOINTS = {
        register: "/api/auth/register",
        login: "/api/auth/login",
        logout: "/api/auth/logout",
        signs: "/api/signs",
        lessons: "/api/lessons",
        quiz: "/api/quiz",
        events: "/api/events",
        feedback: "/api/feedback",
        predict: "/api/predict"
    };

    class ApiError extends Error {
        constructor(message, status = 0, payload = null) {
            super(message);
            this.name = "ApiError";
            this.status = status;
            this.payload = payload;
        }
    }

    function mapStatusMessage(status) {
        switch (status) {
            case 400:
                return "Gönderilen bilgilerde hata var. Lütfen alanları kontrol edin.";
            case 401:
                return "Bu işlem için oturum açmanız gerekiyor.";
            case 403:
                return "Bu işlem için yetkiniz bulunmuyor.";
            case 404:
                return "İstenen kaynak bulunamadı.";
            case 429:
                return "Çok fazla istek gönderildi. Lütfen biraz bekleyin.";
            case 500:
            case 502:
            case 503:
                return "Sunucu şu anda yanıt veremiyor. Lütfen daha sonra tekrar deneyin.";
            default:
                return "Beklenmeyen bir bağlantı hatası oluştu.";
        }
    }

    async function request(url, options = {}) {
        const {
            method = "GET",
            body = undefined,
            headers = {},
            timeoutMs = DEFAULT_TIMEOUT_MS
        } = options;

        const controller = new AbortController();
        const timerId = window.setTimeout(() => controller.abort(), timeoutMs);

        const fetchOptions = {
            method,
            headers: {
                Accept: "application/json",
                ...headers
            },
            credentials: "same-origin",
            signal: controller.signal
        };

        if (body !== undefined) {
            fetchOptions.headers["Content-Type"] = "application/json";
            fetchOptions.body = JSON.stringify(body);
        }

        try {
            const response = await window.fetch(url, fetchOptions);
            const contentType = response.headers.get("content-type") || "";
            const isJson = contentType.includes("application/json");
            const payload = isJson ? await response.json().catch(() => null) : await response.text().catch(() => null);

            if (!response.ok) {
                const serverMessage = payload && typeof payload === "object" ? payload.message || payload.error : null;
                throw new ApiError(serverMessage || mapStatusMessage(response.status), response.status, payload);
            }

            return payload;
        } catch (err) {
            if (err instanceof ApiError) {
                throw err;
            }
            if (err && err.name === "AbortError") {
                throw new ApiError("İstek zaman aşımına uğradı. Bağlantınızı kontrol edin.", 0, null);
            }
            throw new ApiError("Sunucuya bağlanılamadı. İnternet veya sunucu bağlantısını kontrol edin.", 0, null);
        } finally {
            window.clearTimeout(timerId);
        }
    }

    window.IsaretSes = {
        ...(window.IsaretSes || {}),
        api: {
            endpoints: DRAFT_ENDPOINTS,
            ApiError,
            request,
            get: (url, options = {}) => request(url, { ...options, method: "GET" }),
            post: (url, body, options = {}) => request(url, { ...options, method: "POST", body })
        }
    };
})();
