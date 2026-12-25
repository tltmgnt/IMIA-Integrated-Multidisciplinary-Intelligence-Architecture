from __future__ import annotations

import pytest

from imia.w27_23_dns_destination_safety import authorize_evidence_destination


def authorize(addresses, **overrides):
    args = {
        "requested_url": "https://evidence.example.org/report.pdf",
        "allowed_hosts": ["evidence.example.org"],
        "resolved_addresses": addresses,
    }
    args.update(overrides)
    return authorize_evidence_destination(**args)


@pytest.mark.parametrize("address", ["127.0.0.1", "10.0.0.1", "172.16.0.1", "192.168.1.2", "169.254.1.1", "::1", "fc00::1", "fe80::1", "224.0.0.1", "0.0.0.0"])
def test_rejects_non_global_and_special_addresses(address):
    result = authorize([address])
    assert result["valid"] is False
    assert result["pinned_addresses"] == []


def test_accepts_and_canonicalizes_public_ipv4_and_ipv6():
    result = authorize(["2606:4700:4700::1111", "8.8.8.8"])
    assert result["valid"] is True
    assert result["pinned_addresses"] == ["8.8.8.8", "2606:4700:4700::1111"]
    assert result["connection_must_use_pinned_address"] is True
    assert result["tls_must_validate_original_hostname"] is True


def test_rejects_mixed_public_and_private_answer_set_atomically():
    result = authorize(["8.8.8.8", "10.0.0.1"])
    assert result["valid"] is False
    assert result["pinned_addresses"] == []


def test_rejects_empty_answers_and_non_ip_answers():
    assert authorize([])["valid"] is False
    assert authorize(["evidence.example.org"])["valid"] is False


def test_rejects_duplicate_addresses_after_canonicalization():
    result = authorize(["8.8.8.8", "8.8.8.8"])
    assert result["valid"] is False


def test_rejects_unapproved_host_and_url_authority_bypasses():
    assert authorize(["8.8.8.8"], requested_url="https://evil.example.org/x")["valid"] is False
    assert authorize(["8.8.8.8"], requested_url="https://user@evidence.example.org/x")["valid"] is False
    assert authorize(["8.8.8.8"], requested_url="https://evidence.example.org:8443/x")["valid"] is False
    assert authorize(["8.8.8.8"], requested_url="http://evidence.example.org/x")["valid"] is False


def test_rejects_answer_count_over_limit_and_invalid_limit():
    assert authorize(["8.8.8.8", "1.1.1.1"], maximum_addresses=1)["valid"] is False
    assert authorize(["8.8.8.8"], maximum_addresses=True)["valid"] is False


def test_rejects_malformed_policy_inputs():
    assert authorize(["8.8.8.8"], allowed_hosts="evidence.example.org")["valid"] is False
    assert authorize(["8.8.8.8"], resolved_addresses="8.8.8.8")["valid"] is False
    assert authorize(["8.8.8.8"], allowed_hosts=["evidence.example.org", "EVIDENCE.example.org"])["valid"] is False


def test_result_explicitly_disclaims_dns_and_transport_execution():
    result = authorize(["8.8.8.8"])
    assert result["dns_lookup_performed"] is False
    assert result["network_access_performed"] is False
    assert result["transport_connection_performed"] is False
    assert result["dns_answer_authenticity_established"] is False
    assert result["tls_handshake_independently_verified"] is False
