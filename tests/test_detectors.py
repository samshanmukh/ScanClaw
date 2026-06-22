"""Tests for the deterministic detector layer."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scanclaw.detectors import luhn_valid, redact, scan_text, ssn_plausible


def test_luhn_accepts_valid_card():
    assert luhn_valid("4111 1111 1111 1111")
    assert luhn_valid("5500000000000004")


def test_luhn_rejects_invalid_card():
    assert not luhn_valid("4111 1111 1111 1112")
    assert not luhn_valid("1234")


def test_ssn_plausible_rules():
    assert ssn_plausible("123-45-6789")
    assert not ssn_plausible("000-45-6789")   # area 000
    assert not ssn_plausible("666-45-6789")   # area 666
    assert not ssn_plausible("900-45-6789")   # area 9xx
    assert not ssn_plausible("123-00-6789")   # group 00


def test_redact_keeps_shape_not_value():
    assert redact("123-45-6789", keep_last=4) == "***-**-6789"
    assert "6789" not in redact("123-45-6789", keep_last=0)


def test_scan_text_finds_ssn_and_card():
    text = "name,ssn\nJane,123-45-6789\ncard 4111 1111 1111 1111"
    cats = {f.category for f in scan_text(text)}
    assert "ssn" in cats
    assert "credit_card" in cats


def test_scan_text_clean_is_empty():
    assert scan_text("region,units\nNorth,1240\nSouth,980") == []


def test_findings_never_contain_raw_value():
    text = "ssn 123-45-6789 card 4111111111111111"
    for f in scan_text(text):
        assert "123-45-6789" not in f.preview
        assert "4111111111111111" not in f.preview


def test_aws_key_detected():
    cats = {f.category for f in scan_text("key AKIAIOSFODNN7EXAMPLE here")}
    assert "aws_access_key" in cats
