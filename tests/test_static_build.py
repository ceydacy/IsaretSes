"""Sunucusuz sürümün üretimi. Gerçek model gerekmez."""
import json
import re

import pytest

from static_app.build import CDN, PAGES, build_site, site_data


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site") / "app"
    build_site(out, {"labels": [], "threshold": 0.65, "tensors": []}, b"agirlik")
    return out


@pytest.mark.parametrize("page", PAGES)
def test_every_local_link_exists_and_is_relative(site, page):
    html = (site / page).read_text(encoding="utf-8")
    links = re.findall(r'(?:href|src)="([^"]+)"', html)
    for link in links:
        if link.startswith("https://"):
            continue
        assert not link.startswith("/"), link  # alt klasörde de (GitHub Pages) çalışmalı
        name = re.split(r"[?#]", link)[0]
        assert not name or (site / name).is_file(), link
    for source in re.findall(r'<script[^>]*src="(https://[^"]+)"', html):
        assert source.startswith(CDN)
    assert "{{" not in html and "{%" not in html
    assert "csrf" not in html


def test_server_only_parts_are_removed(site):
    pages = "".join((site / page).read_text(encoding="utf-8") for page in PAGES)
    for gone in ("events.html", "feedback.html", "login.html", "register.html", "admin.html"):
        assert gone not in pages
    assert "sunucuya iletilir" not in pages
    assert "cihazınızdan çıkmaz" in (site / "recognition.html").read_text(encoding="utf-8")
    assert 'id="quizForm"' in (site / "quiz.html").read_text(encoding="utf-8")


def test_scripts_use_relative_page_links(site):
    for path in (site / "static" / "js").glob("*.js"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r'[`"\']/(recognition|quiz|dictionary|education)\b', text), path.name


def test_offline_list_matches_the_files(site):
    worker = (site / "sw.js").read_text(encoding="utf-8")
    files = json.loads(re.search(r"const FILES = (\[.*?\]);", worker).group(1))
    assert {"./", "index.html", "recognition.html", "model/model.bin"} <= set(files)
    assert all((site / name).exists() for name in files)
    assert "sw.js" not in files and "__" not in re.search(r"const VERSION = .*", worker).group()


def test_version_changes_with_the_content(tmp_path):
    def version(weights):
        build_site(tmp_path / "app", {"labels": []}, weights)
        return re.search(r'VERSION = "(\w+)"', (tmp_path / "app/sw.js").read_text()).group(1)
    first = version(b"1")
    assert version(b"1") == first
    assert version(b"2") != first


def test_manifest_icons_exist(site):
    manifest = json.loads((site / "manifest.webmanifest").read_text(encoding="utf-8"))
    assert manifest["display"] == "standalone"
    assert all((site / icon["src"]).is_file() for icon in manifest["icons"])


def test_content_comes_from_the_seed():
    data = site_data()
    assert len(data["signs"]) == 23
    assert sum(sign["is_recognizable"] for sign in data["signs"]) == 15
    words = [sign["word"] for sign in data["signs"]]
    assert words[0] == "Anlamadım" and words.index("İçmek") < words.index("Kötü")
    assert len({sign["id"] for sign in data["signs"]}) == 23
    assert len(data["lessons"][0]["questions"]) == 3
    assert "DEMO" not in json.dumps(data)


def test_foreign_folder_is_never_deleted(tmp_path):
    (tmp_path / "onemli.txt").write_text("x")
    with pytest.raises(ValueError):
        build_site(tmp_path, {}, b"")
    assert (tmp_path / "onemli.txt").exists()


def test_hidden_parts_are_not_forced_visible(site):
    """Bootstrap'in d-* sınıfları hidden özelliğini geçersiz kılar."""
    for page in PAGES:
        for tag in re.findall(r"<[^>]*\shidden>", (site / page).read_text(encoding="utf-8")):
            assert not re.search(r"\bd-(block|flex|inline|grid)", tag), tag
