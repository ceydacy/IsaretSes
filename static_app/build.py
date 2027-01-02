"""Sunucusuz İşaretSes: mevcut sayfalardan durağan bir site üretir.

python -m static_app.build --bundle <V2 paketi.zip> [--out dist/isaretses]

Çıktıda model ağırlıkları bulunur. AUTSL koşulları (akademik, ticari olmayan
kullanım) ve ekip onayı olmadan yayınlamayın, GitHub deposuna eklemeyin.
"""
import argparse
import json
import re
import shutil
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

from jinja2 import ChoiceLoader, Environment, FileSystemLoader, StrictUndefined

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
STATIC = ROOT / "frontend" / "static"
DEFAULT_OUT = ROOT / "dist" / "isaretses"

PAGES = {
    "index.html": "Ana Sayfa",
    "recognition.html": "Canlı Tanıma",
    "dictionary.html": "Sözlük",
    "education.html": "Eğitim",
    "quiz.html": "Mini Test",
}
SHARED_JS = ["dom", "camera", "speech", "landmarks", "sentence", "recognition",
             "dictionary", "education", "quiz"]
CDN = "https://cdn.jsdelivr.net"
CSP = "; ".join([
    "default-src 'self'",
    # MediaPipe tarayıcıda derlenen kod (WebAssembly) kullanır.
    f"script-src 'self' {CDN} 'unsafe-eval' blob:",
    f"style-src 'self' 'unsafe-inline' {CDN}",
    f"font-src 'self' {CDN}",
    "img-src 'self' data: https:",
    "media-src 'self' blob: https:",
    f"connect-src 'self' {CDN}",
    "worker-src 'self' blob:",
    "object-src 'none'",
    "base-uri 'none'",
    "form-action 'self'",
])


def _replace(text, old, new):
    """Kaynak sayfa değişirse sessizce yanlış çıktı üretmek yerine durur."""
    if text.count(old) != 1:
        raise ValueError(f"Kaynakta tam bir kez bulunmalıydı: {old[:70]!r}")
    return text.replace(old, new)


def _url_for(endpoint, filename=None):
    if endpoint == "static":
        return f"static/{filename}"
    return endpoint.removeprefix("main.") + ".html"


def _index(html):
    # Etkinlikler sunucudaki veritabanından gelir; bu sürümde yoktur.
    html, count = re.subn(
        r'<div class="col-lg-4">(?:(?!<div class="col-lg-4">).)*?events\.html.*?</a>\s*</div>\s*</div>',
        "", html, flags=re.DOTALL)
    if count != 1:
        raise ValueError("Etkinlik kartı bulunamadı.")
    return html.replace('<div class="col-lg-4">', '<div class="col-lg-6">')


def _recognition(html):
    return _replace(
        html,
        "Modelin çalışması için yalnızca vücut ve el koordinatları sunucuya iletilir; "
        "kalıcı olarak saklanmaz.",
        "Tanıma tamamen cihazınızda yapılır; vücut ve el koordinatları da cihazınızdan çıkmaz.")


CHANGES = {"index.html": _index, "recognition.html": _recognition}


def render_pages():
    environment = Environment(
        loader=ChoiceLoader([
            FileSystemLoader(HERE / "templates"),
            FileSystemLoader(ROOT / "frontend" / "templates"),
        ]),
        autoescape=True, undefined=StrictUndefined,
    )
    for page in PAGES:
        html = environment.get_template(page).render(
            url_for=_url_for, page=page, navigation=PAGES.items(), csp=CSP,
            request=SimpleNamespace(path=page), practice_label="",
            # Mini test bu sürümde girişsizdir; sonuçlar cihazda saklanır.
            current_user=SimpleNamespace(is_authenticated=True),
        )
        yield page, CHANGES.get(page, str)(html)


def site_data():
    """Örnek içerikten sözlük ve ders verisi. Etkinlikler gerçek olmadığı için alınmaz."""
    def text(value):
        return (value or "").replace("[DEMO] ", "")

    seed = json.loads((ROOT / "database" / "seed_data.json").read_text(encoding="utf-8"))
    alphabet = {letter: i for i, letter in enumerate("abcçdefgğhıijklmnoöprsştuüvyz")}

    def turkish(sign):
        word = sign["word"].replace("I", "ı").replace("İ", "i").lower()
        return [alphabet.get(letter, -1) for letter in word]

    signs = [{
        "id": number,  # favoriler bu numarayla saklanır; örnek veri sırası korunmalıdır
        "word": sign["word"],
        "category": sign["category"],
        "description": text(sign.get("description")),
        "media_url": sign.get("media_url"),
        "is_recognizable": bool(sign.get("model_label")),
        "model_label": sign.get("model_label"),
    } for number, sign in enumerate(seed["signs"], 1)]
    lessons, question_id = [], 0
    for number, lesson in enumerate(seed["lessons"], 1):
        questions = []
        for item in lesson["questions"]:
            question_id += 1
            questions.append({
                "id": question_id,
                "question_text": text(item["question_text"]),
                "options": {key: item[f"option_{key.lower()}"] for key in "ABCD"},
                "correct_option": item["correct_option"],
                "explanation": text(item.get("explanation")),
            })
        lessons.append({
            "id": number,
            "title": text(lesson["title"]),
            "description": text(lesson["description"]),
            "content": text(lesson["content"]),
            "difficulty": lesson["difficulty"],
            "media_url": lesson.get("media_url"),
            "questions": questions,
        })
    return {"signs": sorted(signs, key=turkish), "lessons": lessons}


def _shared_script(name):
    script = (STATIC / "js" / f"{name}.js").read_text(encoding="utf-8")
    if name == "dictionary":
        script = script.replace("`/recognition?word=", "`recognition.html?word=")
        script = _replace(script, '"/recognition"', '"recognition.html"')
    elif name == "education":
        script = _replace(script, "`/quiz?lesson=", "`quiz.html?lesson=")
    return script


MANIFEST = {
    "name": "İşaretSes – Türk İşaret Dili Tanıma",
    "short_name": "İşaretSes",
    "description": "15 temel TİD işaretini tanıyan akademik iletişim prototipi.",
    "lang": "tr",
    "id": "./",
    "start_url": "./index.html",
    "scope": "./",
    "display": "standalone",
    "background_color": "#F1F5F9",
    "theme_color": "#12384D",
    "icons": [
        {"src": f"icons/icon-{name}.png", "sizes": size, "type": "image/png", "purpose": purpose}
        for name, size, purpose in (("192", "192x192", "any"), ("512", "512x512", "any"),
                                    ("maskable-512", "512x512", "maskable"))
    ],
}


def build_site(out, manifest, weights):
    """Siteyi out klasörüne yazar. Yalnızca kendi ürettiği klasörü siler."""
    out = Path(out)
    marker = out / ".isaretses-build"
    if out.exists():
        if any(out.iterdir()) and not marker.exists():
            raise ValueError(f"{out} boş değil ve bu araç tarafından üretilmemiş.")
        shutil.rmtree(out)

    def write(name, content):
        path = out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))

    def compact(value):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))

    for page, html in render_pages():
        write(page, html)
    for name in SHARED_JS:
        write(f"static/js/{name}.js", _shared_script(name))
    for name in ("model", "api", "pwa"):
        write(f"static/js/{name}.js", (HERE / "src" / f"{name}.js").read_bytes())
    write("static/js/data.js", f"window.ISARETSES_DATA = {compact(site_data())};\n")
    for folder in ("css", "icons", "images"):
        for path in sorted((STATIC / folder).glob("*")):
            if path.is_file() and not path.name.startswith("."):
                write(f"static/{folder}/{path.name}", path.read_bytes())
    for path in sorted((HERE / "icons").glob("*.png")):
        write(f"icons/{path.name}", path.read_bytes())
    write("model/model.json", compact(manifest))
    write("model/model.bin", weights)
    write("manifest.webmanifest", json.dumps(MANIFEST, ensure_ascii=False, indent=2))

    files = sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file())
    digest = sha256()
    worker = (HERE / "src" / "sw.js").read_text(encoding="utf-8")
    digest.update(worker.encode())
    for name in files:
        digest.update(name.encode() + b"\0" + (out / name).read_bytes())
    worker = _replace(worker, "__VERSION__", digest.hexdigest()[:12])
    write("sw.js", _replace(worker, "__FILES__", compact(["./", *files])))
    write(".nojekyll", "")  # GitHub Pages dosyaları olduğu gibi sunsun
    write(marker.name, "")
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    from static_app.export_model import export_model
    files = build_site(args.out, *export_model(args.bundle))
    size = sum(path.stat().st_size for path in args.out.rglob("*") if path.is_file())
    print(f"{args.out}: {len(files)} dosya, {size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
