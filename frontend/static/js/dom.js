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

    return { el, show, alertBox, formatDate };
})();

window.Dom = Dom;
