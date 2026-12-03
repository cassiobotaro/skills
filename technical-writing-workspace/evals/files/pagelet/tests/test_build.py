import pagelet


def test_build_writes_one_file_per_page(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert pagelet.main(["new", "site"]) == 0
    monkeypatch.chdir(tmp_path / "site")
    assert pagelet.main(["build"]) == 0
    assert (tmp_path / "site" / "_site" / "index.html").is_file()
    assert capsys.readouterr().out.endswith("built 1 page\n")


def test_page_without_title_stops_the_build(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    pagelet.main(["new", "site"])
    (tmp_path / "site" / "pages" / "about.md").write_text("# About\n")
    assert pagelet.main(["build", "--site", "site"]) == 1
    assert "no title in front matter" in capsys.readouterr().err


def test_link_to_a_page_points_to_the_html_file():
    assert pagelet.inline("[About](about.md)") == '<a href="about.html">About</a>'
