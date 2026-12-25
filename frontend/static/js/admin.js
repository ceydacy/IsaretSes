/* Yönetici paneli. Yetki her istekte sunucuda kontrol edilir;
   bu dosya yalnızca arayüzü çizer. */
document.addEventListener("DOMContentLoaded", () => {
    const { el, show, alertBox, formatDate } = window.Dom;
    const yesNo = (value) => (value ? "Evet" : "Hayır");
    const EVENT_STATUS = { planned: "Planlandı", completed: "Tamamlandı", cancelled: "İptal edildi" };
    const LEVELS = { beginner: "Başlangıç", intermediate: "Orta", advanced: "İleri" };
    const OPTIONS = { A: "A", B: "B", C: "C", D: "D" };

    /* columns: [başlık, değeri üreten fonksiyon]
       fields:  [ad, etiket, tür, zorunlu mu, seçenekler] */
    const RESOURCES = {
        users: {
            columns: [["Ad soyad", (r) => r.full_name], ["E-posta", (r) => r.email],
                ["Rol", (r) => (r.role === "admin" ? "Yönetici" : "Kullanıcı")], ["Aktif", (r) => yesNo(r.is_active)]],
            toggle: (r) => ({ label: r.is_active ? "Pasife al" : "Aktifleştir", body: { is_active: !r.is_active } })
        },
        signs: {
            columns: [["Kelime", (r) => r.word], ["Kategori", (r) => r.category],
                ["Model etiketi", (r) => r.model_label || "—"], ["Yayında", (r) => yesNo(r.is_active)]],
            fields: [["word", "Kelime", "text", true], ["category", "Kategori", "text", true],
                ["description", "Açıklama", "textarea"], ["media_url", "Medya adresi", "text"],
                ["model_label", "Model etiketi", "text"], ["is_recognizable", "Model tarafından tanınıyor", "checkbox"],
                ["source_url", "Kaynak adresi", "text"], ["license_info", "Lisans", "text"],
                ["is_active", "Yayında", "checkbox"]],
            defaults: { is_active: true }
        },
        lessons: {
            columns: [["No", (r) => r.id], ["Başlık", (r) => r.title], ["Seviye", (r) => LEVELS[r.difficulty]],
                ["Yayında", (r) => yesNo(r.is_published)]],
            fields: [["title", "Başlık", "text", true], ["description", "Kısa açıklama", "textarea"],
                ["content", "İçerik", "textarea", true], ["difficulty", "Seviye", "select", true, LEVELS],
                ["media_url", "Medya adresi", "text"], ["is_published", "Yayında", "checkbox"]]
        },
        questions: {
            columns: [["Ders no", (r) => r.lesson_id], ["Soru", (r) => r.question_text], ["Doğru", (r) => r.correct_option]],
            fields: [["lesson_id", "Ders no", "number", true], ["sign_id", "Kelime no (isteğe bağlı)", "number"],
                ["question_text", "Soru", "textarea", true], ["option_a", "A", "text", true],
                ["option_b", "B", "text", true], ["option_c", "C", "text", true], ["option_d", "D", "text", true],
                ["correct_option", "Doğru seçenek", "select", true, OPTIONS], ["explanation", "Açıklama", "textarea"]]
        },
        events: {
            columns: [["Etkinlik", (r) => r.title], ["Tarih", (r) => formatDate(r.event_date)],
                ["Durum", (r) => EVENT_STATUS[r.status]]],
            fields: [["title", "Etkinlik adı", "text", true], ["description", "Açıklama", "textarea"],
                ["location", "Konum", "text"], ["event_date", "Tarih ve saat", "datetime-local", true],
                ["status", "Durum", "select", true, EVENT_STATUS]]
        },
        feedback: {
            columns: [["Kullanıcı", (r) => r.user || "Anonim"], ["Puan", (r) => r.rating], ["Yorum", (r) => r.comment],
                ["Durum", (r) => (r.status === "pending" ? "Bekliyor" : "İncelendi")]],
            toggle: (r) => (r.status === "pending"
                ? { label: "İncelendi yap", body: { status: "reviewed" } }
                : { label: "Bekliyor yap", body: { status: "pending" } }),
            noSearch: true
        }
    };

    const status = document.getElementById("adminStatus");
    const tabs = document.querySelectorAll("[data-resource]");
    const headRow = document.getElementById("adminHead");
    const rows = document.getElementById("adminRows");
    const search = document.getElementById("adminSearch");
    const addBtn = document.getElementById("adminAdd");
    const pageInfo = document.getElementById("adminPage");
    const prev = document.getElementById("adminPrev");
    const next = document.getElementById("adminNext");
    const dialog = document.getElementById("adminDialog");
    const form = document.getElementById("adminForm");
    const formFields = document.getElementById("adminFields");
    const formStatus = document.getElementById("adminFormStatus");
    let resource = "users";
    let page = 1;
    let editing = null;
    let lastRequest = 0;

    const api = (method, path, body) => window.ApiClient[method](`/api/admin/${path}`, body);

    async function run(action) {
        try {
            const result = await action();
            await load();
            alertBox(status, result.message, "success");
        } catch (error) {
            alertBox(status, error.message);
        }
    }

    function actions(record) {
        const config = RESOURCES[resource];
        const path = `${resource}/${record.id}`;
        const button = (label, color, onclick) =>
            el("button", { type: "button", class: `btn btn-sm btn-outline-${color}`, onclick }, label);
        const buttons = [];
        if (config.toggle) {
            const { label, body } = config.toggle(record);
            buttons.push(button(label, "secondary", () => run(() => api("patch", path, body))));
        }
        if (config.fields) {
            buttons.push(button("Düzenle", "secondary", () => openForm(record)));
            buttons.push(button("Kaldır", "danger", () => {
                if (window.confirm("Bu kaydı kaldırmak istediğinize emin misiniz?")) {
                    run(() => api("delete", path));
                }
            }));
        }
        return el("div", { class: "d-flex flex-wrap gap-2" }, ...buttons);
    }

    async function load() {
        const requestId = ++lastRequest;
        const config = RESOURCES[resource];
        const query = new URLSearchParams({ page, search: search.value.trim() });
        const { data } = await window.ApiClient.get(`/api/admin/${resource}?${query}`);
        if (requestId !== lastRequest) return;
        headRow.replaceChildren(
            ...config.columns.map(([title]) => el("th", { scope: "col" }, title)),
            el("th", { scope: "col" }, "İşlem"));
        rows.replaceChildren(...(data.items.length
            ? data.items.map((record) => el("tr", {},
                ...config.columns.map(([, value]) => el("td", {}, String(value(record)))),
                el("td", {}, actions(record))))
            : [el("tr", {}, el("td", { colspan: config.columns.length + 1 }, "Kayıt yok."))]));
        pageInfo.textContent = `Sayfa ${data.page} / ${Math.max(data.pages, 1)} · ${data.total} kayıt`;
        prev.disabled = data.page <= 1;
        next.disabled = data.page >= data.pages;
    }

    async function refresh() {
        try {
            alertBox(status, "");
            await load();
        } catch (error) {
            alertBox(status, error.message);
        }
    }

    function toLocalInput(value) {
        const date = new Date(value);
        return new Date(date - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
    }

    function inputFor([name, label, type, required, choices], value) {
        const id = `field_${name}`;
        const common = { id, name, required };
        const error = el("div", { class: "invalid-feedback" });
        if (type === "checkbox") {
            return el("div", { class: "form-check mb-3" },
                el("input", { ...common, type, class: "form-check-input", checked: Boolean(value) }),
                el("label", { class: "form-check-label", for: id }, label), error);
        }
        let input;
        if (type === "select") {
            input = el("select", { ...common, class: "form-select" },
                ...Object.entries(choices).map(([key, text]) =>
                    el("option", { value: key, selected: key === value }, text)));
        } else if (type === "textarea") {
            input = el("textarea", { ...common, class: "form-control", rows: 3 }, value || "");
        } else {
            const shown = type === "datetime-local" && value ? toLocalInput(value) : value;
            input = el("input", { ...common, type, class: "form-control", value: shown ?? "" });
        }
        return el("div", { class: "mb-3" }, el("label", { class: "form-label", for: id }, label), input, error);
    }

    function openForm(record) {
        const config = RESOURCES[resource];
        editing = record;
        const values = record || config.defaults || {};
        document.getElementById("adminFormTitle").textContent = record ? "Kaydı düzenle" : "Yeni kayıt";
        formFields.replaceChildren(...config.fields.map((field) => inputFor(field, values[field[0]])));
        alertBox(formStatus, "");
        dialog.showModal();
    }

    function readForm() {
        return Object.fromEntries(RESOURCES[resource].fields.map(([name, , type]) => {
            const input = form.elements[name];
            if (type === "checkbox") return [name, input.checked];
            if (input.value === "") return [name, null];
            if (type === "number") return [name, Number(input.value)];
            if (type === "datetime-local") return [name, new Date(input.value).toISOString()];
            return [name, input.value];
        }));
    }

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        form.querySelectorAll(".is-invalid").forEach((input) => input.classList.remove("is-invalid"));
        try {
            const body = readForm();
            const result = editing
                ? await api("put", `${resource}/${editing.id}`, body)
                : await api("post", resource, body);
            dialog.close();
            await load();
            alertBox(status, result.message, "success");
        } catch (error) {
            alertBox(formStatus, error.message);
            Object.entries(error.payload?.data?.fields || {}).forEach(([name, message]) => {
                const input = form.elements[name];
                input.classList.add("is-invalid");
                input.parentElement.querySelector(".invalid-feedback").textContent = message;
            });
        }
    });

    function selectTab(name) {
        resource = name;
        page = 1;
        search.value = "";
        tabs.forEach((tab) => {
            const active = tab.dataset.resource === name;
            tab.classList.toggle("active", active);
            tab.setAttribute("aria-pressed", String(active));
        });
        show(addBtn, Boolean(RESOURCES[name].fields));
        show(search, !RESOURCES[name].noSearch);
        refresh();
    }

    let timer;
    search.addEventListener("input", () => {
        clearTimeout(timer);
        timer = setTimeout(() => { page = 1; refresh(); }, 250);
    });
    prev.addEventListener("click", () => { page -= 1; refresh(); });
    next.addEventListener("click", () => { page += 1; refresh(); });
    addBtn.addEventListener("click", () => openForm(null));
    document.getElementById("adminCancel").addEventListener("click", () => dialog.close());
    tabs.forEach((tab) => tab.addEventListener("click", () => selectTab(tab.dataset.resource)));
    selectTab("users");
});
