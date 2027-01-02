const {test} = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");
const read = name => fs.readFileSync(path.join(__dirname, "../frontend/static/js/", name), "utf8");

function setup({voice = {lang: "tr-TR"}, clipboardFails = false} = {}) {
    const els = new Map(), spoken = [], copied = [];
    const document = {
        activeElement: null,
        getElementById(id) {
            if (!els.has(id)) els.set(id, {
                disabled: false, textContent: "", handlers: {}, classList: {toggle() {}},
                addEventListener(type, fn) { this.handlers[type] = fn; },
                focus() { document.activeElement = this; }
            });
            return els.get(id);
        },
        addEventListener(type, cb) { cb(); }
    };
    const $ = id => document.getElementById(id);
    const window = {SpeechService: {
        pickTurkishVoice: () => voice,
        speak(text) { spoken.push(text); return true; }
    }};
    const navigator = {clipboard: {async writeText(text) {
        if (clipboardFails) throw new Error("denied");
        copied.push(text);
    }}};
    vm.runInNewContext(read("sentence.js"), {document, window, navigator});
    return {$, spoken, copied, document, add: window.SentenceBar.add,
        text: () => $("sentenceText").textContent,
        status: () => $("sentenceStatus").textContent,
        click(id) {
            assert.equal($(id).disabled, false, id + " should be enabled");
            $(id).focus();
            return $(id).handlers.click();
        }};
}
const BUTTONS = ["speakSentenceBtn", "copySentenceBtn", "undoWordBtn", "clearSentenceBtn"];

test("words are collected in order with Turkish casing, then spoken and copied", async () => {
    const a = setup();
    for (const id of BUTTONS) assert.equal(a.$(id).disabled, true);
    ["Ben", "", null, "İçmek", "Hayır", "Hayır"].forEach(a.add);
    assert.equal(a.text(), "Ben içmek hayır hayır");
    a.click("speakSentenceBtn");
    await a.click("copySentenceBtn");
    assert.deepEqual(a.spoken, ["Ben içmek hayır hayır"]);
    assert.deepEqual(a.copied, ["Ben içmek hayır hayır"]);
    assert.equal(a.status(), "Cümle kopyalandı.");
});

test("undo and clear keep keyboard focus when the sentence becomes empty", () => {
    const a = setup();
    ["Ben", "Yemek", "Evet"].forEach(a.add);
    a.click("undoWordBtn");
    assert.equal(a.text(), "Ben yemek");
    assert.match(a.status(), /Evet/);
    assert.equal(a.document.activeElement, a.$("undoWordBtn"));
    a.click("clearSentenceBtn");
    assert.equal(a.text(), "Henüz kelime yok.");
    assert.equal(a.document.activeElement, a.$("sentenceText"));
    for (const id of BUTTONS) assert.equal(a.$(id).disabled, true);
    a.add("Selam"); // starts over, without moving focus
    assert.equal(a.text(), "Selam");
});

test("missing voice or clipboard is explained and the sentence is kept", async () => {
    const a = setup({voice: null, clipboardFails: true});
    a.add("Yardım");
    a.click("speakSentenceBtn");
    assert.deepEqual(a.spoken, []);
    assert.match(a.status(), /seslendirme bulunamadı/);
    await a.click("copySentenceBtn");
    assert.match(a.status(), /Kopyalanamadı/);
    assert.equal(a.text(), "Yardım");
});

test("interrupting speech is not reported as a missing voice", () => {
    let last, fallbacks = 0;
    const speechSynthesis = {getVoices: () => [{lang: "tr-TR"}], cancel() {}, speak(u) { last = u; }};
    class SpeechSynthesisUtterance {}
    const window = {speechSynthesis, SpeechSynthesisUtterance};
    vm.runInNewContext(read("speech.js"), {window, SpeechSynthesisUtterance});
    window.SpeechService.speak("Ben", {onFallback: () => fallbacks++});
    last.onerror({error: "interrupted"});
    last.onerror({error: "canceled"});
    assert.equal(fallbacks, 0);
    last.onerror({error: "synthesis-failed"});
    assert.equal(fallbacks, 1);
});
