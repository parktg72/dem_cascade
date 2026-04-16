import pytest
from pydantic import ValidationError
from backend.api.routes_db import ConnectRequest
from backend.api.routes_extract import CohortRequest
from backend.api.routes_analysis import AnalysisRequest


class TestConnectRequest:
    def test_empty_host_rejected(self):
        with pytest.raises(ValidationError, match="호스트"):
            ConnectRequest(host="  ", port=30015, user="u", password="p")

    def test_port_zero_rejected(self):
        with pytest.raises(ValidationError, match="포트"):
            ConnectRequest(host="10.0.0.1", port=0, user="u", password="p")

    def test_port_too_large_rejected(self):
        with pytest.raises(ValidationError, match="포트"):
            ConnectRequest(host="10.0.0.1", port=70000, user="u", password="p")

    def test_empty_user_rejected(self):
        with pytest.raises(ValidationError, match="사용자"):
            ConnectRequest(host="10.0.0.1", port=30015, user="", password="p")

    def test_valid_request_accepted(self):
        req = ConnectRequest(host="10.0.0.1", port=30015, user="NHIS", password="pw")
        assert req.host == "10.0.0.1"


class TestCohortRequest:
    def test_age_min_greater_than_max_rejected(self):
        with pytest.raises(ValidationError, match="최소 연령"):
            CohortRequest(age_min=80, age_max=65)

    def test_age_out_of_range_rejected(self):
        with pytest.raises(ValidationError, match="연령"):
            CohortRequest(age_min=-1)

    def test_invalid_yyyymm_rejected(self):
        with pytest.raises(ValidationError, match="날짜"):
            CohortRequest(start_yyyymm="abc123")

    def test_yyyymm_invalid_month_rejected(self):
        with pytest.raises(ValidationError, match="날짜"):
            CohortRequest(start_yyyymm="200913")

    def test_start_after_end_rejected(self):
        with pytest.raises(ValidationError, match="시작일"):
            CohortRequest(start_yyyymm="202312", end_yyyymm="200901")

    def test_invalid_icd_code_rejected(self):
        with pytest.raises(ValidationError, match="ICD"):
            CohortRequest(icd_codes=["ZZZZ"])

    def test_valid_request_accepted(self):
        req = CohortRequest(age_min=65, age_max=99, icd_codes=["F00", "G300"])
        assert req.age_min == 65


class TestAnalysisRequest:
    def test_year_out_of_range_rejected(self):
        with pytest.raises(ValidationError, match="연도"):
            AnalysisRequest(year=1990)

    def test_cutoff_out_of_range_rejected(self):
        with pytest.raises(ValidationError, match="KDSQ"):
            AnalysisRequest(kdsq_cutoff=0)

    def test_valid_request_accepted(self):
        req = AnalysisRequest(year=2022, kdsq_cutoff=6)
        assert req.year == 2022
