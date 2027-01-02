/* Ortak DOM yardımcıları.
   Sunucudan gelen metinler innerHTML yerine textContent ile yazılır;
   böylece içerikteki HTML/JavaScript çalışmaz (XSS koruması). */
const Dom = (() => {
    /* el("button", { class: "btn", onclick: fn }, "Metin", başkaElement) */
    function el(tag, attributes = {}, ...children) {
        const node = document.createElement(tag);
        Object.entries(attributes).forEach(([name, value]) => {
            if (value === null || value === undefined || value === false) return;
            if (name.startsWith("on")) node.addEventListener(name.slice(2), value);
            else node.setAttribute(name, value === true ? "" : value);
        });
        node.append(...children.filter((child) => child !== null && child !== undefined));
        return node;
    }

    function show(node, visible) {
        node.classList.toggle("d-none", !visible);
    }

    /* type: success | danger | warning | info | secondary */
    function alertBox(node, message, type = "danger") {
        node.className = message ? `alert alert-${type}` : "alert d-none";
        node.textContent = message || "";
    }

    function formatDate(value) {
        return new Date(value).toLocaleString("tr-TR", { dateStyle: "long", timeStyle: "short" });
    }

    function isSafeMediaUrl(url) {
        if (typeof url !== "string") return false;
        const trimmed = url.trim();
        return /^https?:\/\//i.test(trimmed) || (trimmed.startsWith("/") && !trimmed.startsWith("//"));
    }

    /* Gömülü video (.mp4/.webm/.ogg), görsel/GIF (.gif/.webp/.png/.jpg/.svg) veya güvenli dış bağlantı üretir. */
    function mediaPreview(url, altText = "İşaret medyası") {
        if (!isSafeMediaUrl(url)) return null;
        const clean = url.trim();
        const pathOnly = clean.split("?")[0].split("#")[0].toLowerCase();

        if (/\.(mp4|webm|ogg)$/.test(pathOnly)) {
            return el("video", {
                src: clean,
                class: "w-100 rounded-3 border mb-3 bg-dark",
                style: "max-height: 320px;",
                controls: true,
                autoplay: true,
                loop: true,
                muted: true,
                playsinline: true,
                "aria-label": altText
            });
        }
        if (/\.(gif|webp|png|jpe?g|svg)$/.test(pathOnly)) {
            return el("img", {
                src: clean,
                alt: altText,
                class: "img-fluid rounded-3 border mb-3 d-block",
                style: "max-height: 320px;",
                loading: "lazy"
            });
        }
        return el("p", { class: "mb-3" },
            el("a", {
                href: clean,
                class: "btn btn-outline-primary btn-sm",
                target: "_blank",
                rel: "noopener noreferrer"
            }, "Medyayı yeni sekmede aç"));
    }

    return { el, show, alertBox, formatDate, isSafeMediaUrl, mediaPreview };
})();

window.Dom = Dom;
