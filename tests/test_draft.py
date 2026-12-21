"""Markdown drafts through the CLI: the pairs the extractor finds are checked
like a claims file, excluded links are never fetched and never fail a run,
and the certificate escapes everything it did not write itself. All network
traffic goes to the local fixture server."""

from __future__ import annotations

import json

import pytest

import verify_claims as vc
from certificate import render

FILLER = " ".join(["The annual report also covers staffing, offices and product plans."] * 6)
CLAIM = "Example Corporation reported revenue of 12 million dollars in fiscal 2025."
PAGE = f"<html><body><p>{FILLER}</p><p>{CLAIM}</p><p>{FILLER}</p></body></html>"
OTHER = f"<html><body><p>{FILLER}</p><p>Nothing here about money at all.</p></body></html>"
LOCAL = ["--allow-private-addresses", "--per-host-delay", "0", "--retries", "0", "--no-wayback"]


def _draft(tmp_path, server, body: str) -> str:
    path = tmp_path / "post.md"
    path.write_text(body.replace("{base}", server.url("")), encoding="utf-8")
    return str(path)


def test_draft_claims_are_checked_and_excluded_links_are_not_fetched(tmp_path, server, capsys):
    server.add("/report", body=PAGE)
    server.add("/other", body=OTHER)
    server.add("/blog", body=PAGE)
    draft = _draft(tmp_path, server, (
        f"# Post\n\nAccording to the filing, [{CLAIM}]({{base}}/report)\n\n"
        "Example Corporation raised a $40M Series B from Sequoia in 2024. [Source]({base}/other)\n\n"
        "You can read more [here]({base}/blog) if you want.\n"))

    code = vc.main([draft, "--json", *LOCAL])
    report = json.loads(capsys.readouterr().out)

    tiers = {r["bucket"]: r["tier"] for r in report["results"]}
    assert tiers == {"checkable": "verified", "repaired": "unsupported"}
    assert all(isinstance(r["line"], int) for r in report["results"])
    assert report["draft"]["links"] == 3
    assert [x["link_text"] for x in report["draft"]["excluded"]] == ["here"]
    assert server.hits["/blog"] == 0
    assert code == vc.EXIT_BLOCKING


def test_a_draft_whose_only_links_are_excluded_is_not_a_pass(tmp_path, server, capsys):
    draft = _draft(tmp_path, server, "Read more [here]({base}/x).\n\n## Sources\n\n- [Annual report]({base}/a)\n")
    cert = tmp_path / "cert.html"
    assert vc.main([draft, "--certificate", str(cert), *LOCAL]) == vc.EXIT_NOTHING_CHECKED
    assert server.total_hits == 0
    out = capsys.readouterr().out
    assert "2 links in the draft were not checked" in out and "Nothing was checked" in out
    page = cert.read_text(encoding="utf-8")
    assert "Nothing was checked" in page and "Every claim was quoted" not in page


def test_a_numbered_citation_with_a_sources_list_is_checked_before_it_is_certified(tmp_path, server, capsys):
    # The way most generated reports cite. This draft once came back as 0 claims,
    # exit 0 and a certificate saying every claim was quoted.
    server.add("/funding", body=OTHER)
    server.add("/report", body=PAGE)
    cert = tmp_path / "cert.html"

    def run(body: str) -> tuple[int, dict, str]:
        code = vc.main([_draft(tmp_path, server, body), "--certificate", str(cert), "--json", *LOCAL])
        return code, json.loads(capsys.readouterr().out)["summary"], cert.read_text(encoding="utf-8")

    sources = "\n\n## Sources\n\n[1] {base}/funding\n[2] {base}/report\n"
    invented = "Acme Robotics raised a $12M Series A led by Sequoia in March 2025 [1]."

    code, summary, page = run(f"# Market note\n\n{invented} {CLAIM[:-1]} [2]." + sources)
    assert summary["total"] == 2
    assert summary["counts"]["unsupported"] == 1 and summary["counts"]["verified"] == 1
    assert code == vc.EXIT_BLOCKING
    assert "1 claim did not check out" in page and "Every claim was quoted" not in page

    code, summary, page = run(f"# Market note\n\n{CLAIM[:-1]} [2]." + sources)
    assert summary["total"] == summary["counts"]["verified"] == 1
    assert code == vc.EXIT_OK and "Every claim was quoted" in page


INVENTED = "Acme Robotics raised a $12M Series A led by Sequoia in March 2025"
SOURCES = "\n\n## Sources\n\n[1] {base}/funding\n[2] {base}/report\n[3] {base}/third\n"


def _certify(tmp_path, server, capsys, body: str) -> tuple[int, dict, str]:
    for path, page in (("/funding", OTHER), ("/report", PAGE), ("/third", OTHER)):
        server.add(path, body=page)
    cert = tmp_path / "cert.html"
    code = vc.main([_draft(tmp_path, server, body + SOURCES), "--certificate", str(cert), "--json", *LOCAL])
    return code, json.loads(capsys.readouterr().out), cert.read_text(encoding="utf-8")


@pytest.mark.parametrize("marker", ["[1, 2]", "[1,2]", "[1-3]", "[1–3]", "[1][2]", "[1] [2]", "[1, 2-3]"])
def test_an_invented_claim_with_a_grouped_marker_is_not_certified(tmp_path, server, capsys, marker):
    # "[1, 2]" was once left as text: the claim went unmentioned and the rest was certified.
    code, report, page = _certify(tmp_path, server, capsys, f"{INVENTED} {marker}. {CLAIM[:-1]} [2].")
    assert {r["claim"]: r["tier"] for r in report["results"]} == {INVENTED + ".": "unsupported", CLAIM: "verified"}
    assert report["summary"]["total"] == 2 and code == vc.EXIT_BLOCKING
    assert "Acme Robotics" in page and "Every claim was quoted" not in page


@pytest.mark.parametrize("marker", ["[1, 2]", "[2, 1]", "[1-3]", "[1][2]"])
def test_one_supporting_source_is_enough_for_a_grouped_marker(tmp_path, server, capsys, marker):
    code, report, page = _certify(tmp_path, server, capsys, f"{CLAIM[:-1]} {marker}.")
    [row] = report["results"]
    assert row["tier"] == "verified" and row["source_url"] == server.url("/report")
    assert server.url("/funding") + " (Not on page)" in row["note"]
    assert code == vc.EXIT_OK and "Every claim was quoted" in page


@pytest.mark.parametrize("body, tiers, code", [
    (f"{INVENTED} [9]. {CLAIM[:-1]} [2].", ["unverified", "verified"], vc.EXIT_OK),
    (f"{CLAIM[:-1]} [2, 9].", ["unverified"], vc.EXIT_OK),
    (f"{INVENTED} [1, 9].", ["unsupported"], vc.EXIT_BLOCKING),  # a missing number never improves a verdict
    (f"{INVENTED} [8, 9].", ["unverified"], vc.EXIT_NOTHING_CHECKED),
])
def test_a_marker_number_with_no_source_leaves_the_claim_unchecked(tmp_path, server, capsys, body, tiers, code):
    got, report, page = _certify(tmp_path, server, capsys, body)
    assert [r["tier"] for r in report["results"]] == tiers
    assert "9" in report["results"][0]["note"] and "Sources" in report["results"][0]["note"]
    assert got == code and "Every claim was quoted" not in page


def test_an_empty_claims_file_is_not_a_pass(tmp_path, capsys):
    claims = tmp_path / "claims.json"
    claims.write_text("[]", encoding="utf-8")
    assert vc.main([str(claims), "--json", *LOCAL]) == vc.EXIT_NOTHING_CHECKED
    assert json.loads(capsys.readouterr().out)["summary"]["exit_code"] == vc.EXIT_NOTHING_CHECKED


def test_extract_only_never_touches_the_network(tmp_path, server, capsys):
    draft = _draft(tmp_path, server, "Revenue grew 38% year over year. [Source]({base}/ir)\n")
    assert vc.main([draft, "--extract-only"]) == vc.EXIT_OK
    out = capsys.readouterr().out
    assert "REPAIR" in out and "Revenue grew 38%" in out
    assert server.total_hits == 0


def test_extract_only_refuses_a_claims_file(tmp_path, capsys):
    path = tmp_path / "claims.json"
    path.write_text("[]", encoding="utf-8")
    try:
        vc.main([str(path), "--extract-only"])
    except SystemExit as exc:
        assert exc.code == vc.EXIT_USAGE
    else:
        raise AssertionError("expected a usage error")


def test_missing_draft_is_a_usage_error(tmp_path, capsys):
    assert vc.main([str(tmp_path / "nope.md")]) == vc.EXIT_USAGE
    assert "file not found" in capsys.readouterr().err


def test_certificate_is_written_for_a_draft(tmp_path, server, capsys):
    server.add("/report", body=PAGE)
    draft = _draft(tmp_path, server, f"The filing says [{CLAIM}]({{base}}/report)\n\nSee [the docs]({{base}}/d).\n")
    cert = tmp_path / "out" / "cert.html"
    assert vc.main([draft, "--certificate", str(cert), *LOCAL]) == vc.EXIT_OK
    page = cert.read_text(encoding="utf-8")
    assert "Every claim was quoted from its cited source" in page
    assert "Links deliberately not checked (1)" in page
    assert "Certificate written" in capsys.readouterr().out


def test_certificate_works_for_a_claims_file_too(tmp_path, server, capsys):
    server.add("/other", body=OTHER)
    claims = tmp_path / "claims.json"
    claims.write_text(json.dumps([{"id": "a", "claim": CLAIM, "source_url": server.url("/other")}]), encoding="utf-8")
    cert = tmp_path / "cert.html"
    assert vc.main([str(claims), "--certificate", str(cert), *LOCAL]) == vc.EXIT_BLOCKING
    assert "did not check out" in cert.read_text(encoding="utf-8")


def test_certificate_escapes_input_and_page_text():
    row = {"tier": "unsupported", "claim": "<script>alert(1)</script>", "source_url": 'https://a.test/"><x',
           "note": "<img src=x onerror=alert(1)>", "quoted": 0.0, "topical": 0.0, "checked_against": "live"}
    excluded = [{"line": 3, "link_text": "<b>here</b>", "source_url": "https://a.test", "reason": "<i>why</i>"}]
    page = render("<doc>.md", [row], "2026-10-06T00:00:00Z", excluded=excluded, links_total=2)
    for raw in ("<script>alert", "<img src=x", '"><x', "<b>here", "<i>why", "<doc>"):
        assert raw not in page, raw
    assert "&lt;script&gt;" in page


def test_certificate_links_only_http_sources():
    row = {"tier": "broken", "claim": "c", "source_url": " JavaScript:alert(1)", "quoted": 0.0, "topical": 0.0}
    page = render("d", [row], "t")
    assert 'href="' not in page.split("<body>", 1)[1].split('class="claim"', 1)[1]
    assert "<code>JavaScript:alert(1)</code>" in page
    ok = render("d", [dict(row, source_url="https://a.test/x")], "t")
    assert '<a href="https://a.test/x">' in ok


def test_certificate_verdict_follows_cited_blocking_rules():
    review = {"tier": "low_match", "claim": "c", "source_url": "https://a.test", "quoted": 0.1, "topical": 0.5}
    assert "1 claim needs a person to check it" in render("d", [review], "t")
    unchecked = dict(review, tier="unverified")
    assert "1 claim was never checked, nothing else blocks" in render("d", [unchecked], "t")
    assert "1 claim was never checked<" in render("d", [unchecked], "t", strict=True)


def test_certificate_counts_read_as_english():
    review = {"tier": "low_match", "claim": "c", "source_url": "https://a.test", "quoted": 0.1, "topical": 0.5}
    two = render("d", [review, dict(review, claim="d")], "t", links_total=1)
    assert "2 claims need a person to check them" in two
    assert "1 link found" in two and "2 claims checked" in two
    assert "(s)" not in two.replace("http(s)", "")
