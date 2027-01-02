/* frontend/static/js/api.js yerine geçer: aynı adreslere, sunucu olmadan
   tarayıcının içinde yanıt verir. İçerik data.js, model ise model/ klasöründedir. */
window.ApiClient = (() => {
    const data = window.ISARETSES_DATA;
    const ATTEMPTS_KEY = "isaretses_attempts";
    const lower = (text) => String(text || "").toLocaleLowerCase("tr-TR");
    let model = null;

    function fail(message, status) {
        return Object.assign(new Error(message), { status, payload: {} });
    }

    async function download(url) {
        const response = await fetch(url);
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response;
    }

    function loadModel() {
        if (!model) {
            model = Promise.all([
                download("model/model.json").then((r) => r.json()),
                download("model/model.bin").then((r) => r.arrayBuffer())
            ]).then(([manifest, weights]) => window.SignModel.create(manifest, weights))
                .catch((error) => { model = null; throw error; }); // sonraki deneme yeniden indirir
        }
        return model;
    }

    async function modelStatus() {
        try {
            await loadModel();
            return { data: { ready: true }, message: "Model hazır." };
        } catch (_) {
            return { data: { ready: false }, message: "Model indirilemedi. Bağlantınızı kontrol edip sayfayı yenileyin." };
        }
    }

    function signs(query) {
        const search = lower(query.get("search")).trim();
        const category = query.get("category") || "all";
        const size = Number(query.get("per_page")) || 100, page = Number(query.get("page")) || 1;
        const found = data.signs.filter((sign) =>
            (category === "all" || sign.category === category) &&
            (lower(sign.word).includes(search) || lower(sign.description).includes(search)));
        const items = found.slice((page - 1) * size, page * size)
            .map(({ model_label, ...sign }) => sign);
        return {
            items, count: items.length, total: found.length, page,
            pages: Math.ceil(found.length / size),
            categories: [...new Set(data.signs.map((sign) => sign.category))].sort()
        };
    }

    function lesson(id) {
        const found = data.lessons.find((item) => String(item.id) === id);
        if (!found) throw fail("Ders bulunamadı.", 404);
        return found;
    }

    function attempts() {
        try {
            const saved = JSON.parse(window.localStorage.getItem(ATTEMPTS_KEY) || "[]");
            return Array.isArray(saved) ? saved : [];
        } catch (_) {
            return [];
        }
    }

    function submitQuiz(id, answers) {
        const { title, questions } = lesson(id);
        const results = questions.map((question) => ({
            question_id: question.id,
            selected: answers[question.id] || null,
            correct_option: question.correct_option,
            is_correct: answers[question.id] === question.correct_option,
            explanation: question.explanation
        }));
        const correct = results.filter((result) => result.is_correct).length;
        const attempt = {
            lesson_title: title, total_questions: questions.length, correct_answers: correct,
            score: Math.round(correct * 10000 / questions.length) / 100,
            completed_at: new Date().toISOString()
        };
        try {
            window.localStorage.setItem(ATTEMPTS_KEY, JSON.stringify([attempt, ...attempts()].slice(0, 50)));
        } catch (_) {
            // Depolama kapalıysa sonuç yine gösterilir, yalnızca saklanmaz
        }
        return { ...attempt, results };
    }

    async function get(url) {
        const { pathname, searchParams } = new URL(url, "https://yerel.invalid");
        if (pathname === "/api/model/status") return modelStatus();
        if (pathname === "/api/signs") return { data: signs(searchParams) };
        if (pathname === "/api/attempts/me") {
            return { data: { items: attempts().slice(0, Number(searchParams.get("per_page")) || 20) } };
        }
        if (pathname === "/api/lessons") {
            return { data: { lessons: data.lessons.map(({ content, questions, ...item }) => item) } };
        }
        const [, id, part] = pathname.match(/^\/api\/lessons\/(\d+)(\/questions)?$/) || [];
        if (id && !part) {
            const { questions, ...item } = lesson(id);
            return { data: { lesson: item } };
        }
        if (id) {
            return { data: { questions: lesson(id).questions.map(({ correct_option, explanation, ...item }) => item) } };
        }
        throw fail("Bu özellik sunucusuz sürümde bulunmuyor.", 404);
    }

    async function post(url, body) {
        if (url === "/api/predict") return { data: (await loadModel()).predict(body) };
        const [, id] = url.match(/^\/api\/lessons\/(\d+)\/submit$/) || [];
        if (id) return { data: submitQuiz(id, body.answers) };
        throw fail("Bu özellik sunucusuz sürümde bulunmuyor.", 404);
    }

    // Pratik modu: sunucunun şablona yazdığı model etiketi burada bulunur
    // (Teşekkürler -> Teşekkür). recognition.js'ten önce çalışmalıdır.
    document.addEventListener("DOMContentLoaded", () => {
        const target = document.getElementById("practiceTargetWord");
        if (!target) return;
        const word = new URLSearchParams(window.location.search).get("word");
        target.dataset.modelLabel = data.signs.find((sign) => sign.word === word)?.model_label || "";
    });

    return { get, post };
})();
