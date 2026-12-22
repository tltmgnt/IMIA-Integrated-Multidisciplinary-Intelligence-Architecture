from io import BytesIO

import pytest

from scripts.ingest_millennium_official_statements import (
    OFFICIAL_STATEMENTS,
    _download_official_pdf,
)


class FakeResponse(BytesIO):
    def __init__(self, payload, *, url, headers=None):
        super().__init__(payload)
        self._url = url
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def geturl(self):
        return self._url


def test_download_accepts_allowlisted_pdf_and_hashes_bytes(tmp_path, monkeypatch):
    url = OFFICIAL_STATEMENTS["riemann-hypothesis"]
    payload = b"%PDF-1.7\nminimal test pdf"
    monkeypatch.setattr(
        "urllib.request.urlopen",
        lambda request, timeout: FakeResponse(
            payload,
            url=url,
            headers={"Content-Type": "application/pdf", "ETag": '"abc"'},
        ),
    )
    result = _download_official_pdf(url, tmp_path / "riemann.pdf")
    assert result["byte_count"] == len(payload)
    assert result["sha256"]
    assert (tmp_path / "riemann.pdf").read_bytes() == payload


def test_download_rejects_non_allowlisted_url(tmp_path):
    with pytest.raises(ValueError, match="allowlist"):
        _download_official_pdf("https://example.org/riemann.pdf", tmp_path / "x.pdf")


def test_download_rejects_redirect_outside_clay_domain(tmp_path, monkeypatch):
    url = OFFICIAL_STATEMENTS["p-vs-np"]
    monkeypatch.setattr(
        "urllib.request.urlopen",
        lambda request, timeout: FakeResponse(
            b"%PDF-1.7\n",
            url="https://attacker.example/payload.pdf",
            headers={"Content-Type": "application/pdf"},
        ),
    )
    with pytest.raises(ValueError, match="redirect destination"):
        _download_official_pdf(url, tmp_path / "pvsnp.pdf")


def test_download_rejects_html_or_non_pdf_payload(tmp_path, monkeypatch):
    url = OFFICIAL_STATEMENTS["hodge-conjecture"]
    monkeypatch.setattr(
        "urllib.request.urlopen",
        lambda request, timeout: FakeResponse(
            b"<html>not a PDF</html>",
            url=url,
            headers={"Content-Type": "text/html"},
        ),
    )
    with pytest.raises(ValueError, match="not a PDF"):
        _download_official_pdf(url, tmp_path / "hodge.pdf")
