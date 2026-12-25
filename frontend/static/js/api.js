/* İşaretSes Ortak API İstemcisi */
const ApiClient = (() => {
    const DEFAULT_TIMEOUT_MS = 8000;

    /* Veri değiştiren isteklerde sunucunun beklediği güvenlik başlığı */
    function csrfHeader(method = "GET") {
        const token = document.querySelector('meta[name="csrf-token"]')?.content;
        return method === "GET" || !token ? {} : { "X-CSRFToken": token };
    }

    async function request(url, options = {}) {
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), options.timeoutMs || DEFAULT_TIMEOUT_MS);

        try {
            const response = await fetch(url, {
                ...options,
                headers: {
                    "Content-Type": "application/json",
                    ...csrfHeader(options.method),
                    ...(options.headers || {}),
                },
                signal: controller.signal,
            });

            const contentType = response.headers.get("content-type") || "";
            const payload = contentType.includes("application/json")
                ? await response.json()
                : await response.text();

            if (!response.ok) {
                const message =
                    (typeof payload === "object" && payload && (payload.message || payload.error)) ||
                    `Sunucu isteği başarısız oldu (HTTP ${response.status}).`;
                const err = new Error(message);
                err.status = response.status;
                err.payload = payload;
                throw err;
            }

            return payload;
        } catch (error) {
            if (error.name === "AbortError") {
                throw new Error("İstek zaman aşımına uğradı. Lütfen tekrar deneyin.");
            }
            throw error;
        } finally {
            clearTimeout(timeoutId);
        }
    }

    function get(url, options = {}) {
        return request(url, { ...options, method: "GET" });
    }

    function send(method) {
        return (url, body, options = {}) => request(url, {
            ...options,
            method,
            body: body === undefined ? undefined : JSON.stringify(body),
        });
    }

    return {
        get,
        post: send("POST"),
        put: send("PUT"),
        patch: send("PATCH"),
        delete: send("DELETE"),
        request,
    };
})();

window.ApiClient = ApiClient;