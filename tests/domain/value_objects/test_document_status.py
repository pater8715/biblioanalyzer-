"""
Unit Tests for DocumentStatus Value Object
"""
import pytest
from domain.value_objects.document_status import DocumentStatus, Status


class TestStatusEnum:

    def test_all_status_values(self):
        assert Status.RAW.value == "raw"
        assert Status.INCLUDED.value == "included"
        assert Status.EXCLUDED_YEAR.value == "excluded_year"
        assert Status.EXCLUDED_DUPLICATE.value == "excluded_duplicate"
        assert Status.EXCLUDED_TITLE_KEY.value == "excluded_title_key"
        assert Status.EXCLUDED_ABSTRACT.value == "excluded_abstract"
        assert Status.EXCLUDED_FULLTEXT.value == "excluded_fulltext"

    def test_status_is_string_enum(self):
        assert Status.RAW == "raw"
        assert Status.INCLUDED == "included"


class TestDocumentStatus:

    def test_raw_status(self):
        status = DocumentStatus.raw()
        assert status.is_raw is True
        assert status.is_included is False
        assert status.is_excluded is False
        assert status.is_pending is True
        assert status.is_final is False

    def test_included_status(self):
        status = DocumentStatus.included()
        assert status.is_included is True
        assert status.is_raw is False
        assert status.is_excluded is False
        assert status.is_final is True

    def test_excluded_statuses(self):
        for s in ["excluded_year", "excluded_duplicate", "excluded_title_key",
                  "excluded_abstract", "excluded_fulltext"]:
            status = DocumentStatus(s)
            assert status.is_excluded is True
            assert status.is_final is True

    def test_transition_from_raw(self):
        status = DocumentStatus.raw()
        assert status.can_transition_to("included") is True
        assert status.can_transition_to("excluded_year") is True
        assert status.can_transition_to("excluded_duplicate") is True

    def test_transition_blocked_from_included(self):
        status = DocumentStatus.included()
        assert status.can_transition_to("raw") is False
        assert status.can_transition_to("excluded_year") is False

    def test_transition_blocked_from_excluded(self):
        status = DocumentStatus("excluded_year")
        assert status.can_transition_to("included") is False

    def test_transition_to_creates_new_instance(self):
        raw = DocumentStatus.raw()
        included = raw.transition_to("included")
        assert included.is_included is True
        assert raw.is_raw is True  # original unchanged

    def test_transition_to_raises_on_invalid(self):
        status = DocumentStatus.included()
        with pytest.raises(ValueError):
            status.transition_to("raw")

    def test_exclusion_reason(self):
        assert DocumentStatus("excluded_year").exclusion_reason() != ""
        assert DocumentStatus("excluded_duplicate").exclusion_reason() != ""
        assert DocumentStatus.included().exclusion_reason() == ""
        assert DocumentStatus.raw().exclusion_reason() == ""

    def test_from_string(self):
        status = DocumentStatus.from_string("included")
        assert status.is_included is True

    def test_equality_with_string(self):
        status = DocumentStatus.raw()
        assert status == "raw"
        assert status != "included"

    def test_equality_with_other_instance(self):
        s1 = DocumentStatus.raw()
        s2 = DocumentStatus("raw")
        assert s1 == s2

    def test_hash_usable_in_set(self):
        s1 = DocumentStatus.raw()
        s2 = DocumentStatus("raw")
        s3 = DocumentStatus.included()
        result = {s1, s2, s3}
        assert len(result) == 2

    def test_immutability(self):
        status = DocumentStatus.raw()
        with pytest.raises(Exception):
            status.value = "included"

    def test_str_representation(self):
        assert str(DocumentStatus.raw()) == "raw"
        assert str(DocumentStatus.included()) == "included"

    def test_repr(self):
        assert repr(DocumentStatus.raw()) == "DocumentStatus('raw')"

    def test_to_dict(self):
        status = DocumentStatus("excluded_year")
        d = status.to_dict()
        assert d["status"] == "excluded_year"
        assert d["is_excluded"] is True
        assert d["is_final"] is True
        assert d["exclusion_reason"] != ""

    def test_to_dict_raw(self):
        d = DocumentStatus.raw().to_dict()
        assert d["is_raw"] is True
        assert d["exclusion_reason"] is None
