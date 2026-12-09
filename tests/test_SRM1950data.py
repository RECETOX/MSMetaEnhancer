import asyncio
import json
import pytest

from urllib.parse import quote_plus

from MSMetaEnhancer.libs.converters.web import SRM1950data
from tests.utils import wrap_with_session


COMPOUND_NAME = "Lithocholic acid"
HMDB_ID = "HMDB0000761"
# the pre-2013 five-digit form of HMDB0000761, as clients commonly hold it
FIVE_DIGIT_HMDB_ID = "HMDB00761"
LEGACY_HMDB_ID = "HMDB0000003"
CONCENTRATION = "0.0176 ± 0.0007 µM"

RESULT = {
    "concentration": CONCENTRATION,
    "compound_name": COMPOUND_NAME,
    "hmdbid": HMDB_ID,
}

LITHOCHOLIC_ACID_RECORD = {
    "id": 1470,
    "name": "Lithocholic acid",
    "hmdb_id": "HMDB0000003",
    "actual_hmdb_id": "HMDB0000761",
    "description": "LC-MS/MS",
    "concentration": "0.0176 ± 0.0007",
}

# the site reports the 'NA' placeholder instead of a HMDB accession for
# compounds without a HMDB entry
DIOXOLITHOCHOLIC_ACID_RECORD = {
    "id": 1480,
    "name": "Dioxolithocholic acid",
    "hmdb_id": "HMDB0000013",
    "actual_hmdb_id": "NA",
    "description": "LC-MS/MS",
    "concentration": "0.0066 ± 0.0009",
}


# Responses below were recorded from the SRM1950 data search on 2026-11-30 and
# shortened to the fields the converter reads, the reported keys and values were
# not altered.

# searching 'Lithocholic acid' matches substrings, so the site reports the
# compound itself (first) along with related compounds carrying the term as a
# substring; only five of the eleven returned records are kept
SEARCH_NAME_RESPONSE = json.dumps(
    [
        LITHOCHOLIC_ACID_RECORD,
        {
            "id": 1474,
            "name": "12-Ketolithocholic acid",
            "hmdb_id": "HMDB0000007",
            "actual_hmdb_id": "HMDB0000328",
            "description": "LC-MS/MS",
            "concentration": "0.0156 ± 0.0015",
        },
        DIOXOLITHOCHOLIC_ACID_RECORD,
        {
            "id": 1504,
            "name": "Lithocholic acid-3-sulfate",
            "hmdb_id": "HMDB0000037",
            "actual_hmdb_id": "HMDB0000907",
            "description": "LC-MS/MS",
            "concentration": "0.0083 ± 0.001",
        },
        {
            "id": 1512,
            "name": "TauroLithocholic acid-3-sulfate",
            "hmdb_id": "HMDB0000045",
            "actual_hmdb_id": "HMDB0002580",
            "description": "LC-MS/MS",
            "concentration": "0.0735 ± 0.0057",
        },
    ]
)

# searching the current accession 'HMDB0000761' returns a single record, the
# legacy accession 'HMDB0000003' (the 'hmdb_id' column) returns an empty list
SEARCH_HMDBID_RESPONSE = json.dumps([LITHOCHOLIC_ACID_RECORD])
SEARCH_UNKNOWN_RESPONSE = json.dumps([])


@pytest.mark.dependency()
def test_service_available():
    asyncio.run(wrap_with_session(SRM1950data, "hmdbid_to_concentration", [HMDB_ID]))


@pytest.mark.dependency(depends=["test_service_available"])
def test_hmdbid_to_concentration():
    result = asyncio.run(
        wrap_with_session(SRM1950data, "hmdbid_to_concentration", [HMDB_ID])
    )
    assert result == RESULT


@pytest.mark.dependency(depends=["test_service_available"])
def test_five_digit_hmdbid_to_concentration():
    # the site searches the padded accessions only, so the converter pads
    # the five-digit form before querying
    result = asyncio.run(
        wrap_with_session(SRM1950data, "hmdbid_to_concentration", [FIVE_DIGIT_HMDB_ID])
    )
    assert result == RESULT


def test_concentration_from_hmdbid_pads_five_digit_ids(monkeypatch):
    searched = []
    converter = SRM1950data(None)

    async def fake_from_search(term, by_hmdbid=False):
        searched.append((term, by_hmdbid))
        return None

    monkeypatch.setattr(converter, "_from_search", fake_from_search)
    asyncio.run(converter.concentration_from_hmdbid(FIVE_DIGIT_HMDB_ID))
    assert searched == [(HMDB_ID, True)]


@pytest.mark.dependency(depends=["test_service_available"])
def test_compound_name_to_concentration():
    result = asyncio.run(
        wrap_with_session(
            SRM1950data, "compound_name_to_concentration", [COMPOUND_NAME]
        )
    )
    assert result == RESULT


@pytest.mark.dependency(depends=["test_service_available"])
def test_unknown_name_returns_none():
    result = asyncio.run(
        wrap_with_session(
            SRM1950data,
            "compound_name_to_concentration",
            ["not-a-compound-name-msmetaenhancer"],
        )
    )
    assert result is None


@pytest.mark.dependency(depends=["test_service_available"])
def test_legacy_hmdbid_returns_none():
    # the site searches current accessions only, its 'hmdb_id' column holds
    # the legacy HMDB numbering which is not found
    result = asyncio.run(
        wrap_with_session(SRM1950data, "hmdbid_to_concentration", [LEGACY_HMDB_ID])
    )
    assert result is None


@pytest.mark.dependency(depends=["test_service_available"])
def test_compound_name_to_concentration_without_hmdbid():
    # the service reports dioxolithocholic acid without a HMDB entry
    result = asyncio.run(
        wrap_with_session(
            SRM1950data,
            "compound_name_to_concentration",
            [DIOXOLITHOCHOLIC_ACID_RECORD["name"]],
        )
    )
    assert result == {
        "concentration": "0.0066 ± 0.0009 µM",
        "compound_name": "Dioxolithocholic acid",
    }


@pytest.mark.dependency(depends=["test_service_available"])
def test_format_search_response():
    args = f"search/compounds.json?query={quote_plus(HMDB_ID)}&commit=Search"
    response = asyncio.run(
        wrap_with_session(SRM1950data, "query_the_service", ["SRM1950", args])
    )

    assert isinstance(response, str)
    records = json.loads(response)
    assert isinstance(records, list)
    assert {"name", "actual_hmdb_id", "concentration"} <= records[0].keys()


def test_parse_search_returns_records():
    records = SRM1950data(None).parse_search(SEARCH_NAME_RESPONSE)
    assert isinstance(records, list)
    assert len(records) == 5


def test_parse_search_without_results():
    assert SRM1950data(None).parse_search(SEARCH_UNKNOWN_RESPONSE) == []


def test_extract_record_selects_exact_match():
    # the substring search returns the searched compound first only by site
    # order, the exact match here is the last of the returned records
    record = SRM1950data(None).extract_record(
        json.loads(SEARCH_NAME_RESPONSE), "TauroLithocholic acid-3-sulfate"
    )
    assert record["id"] == 1512


def test_extract_record_matches_name_case_insensitively():
    record = SRM1950data(None).extract_record(
        json.loads(SEARCH_NAME_RESPONSE), "lithocholic acid"
    )
    assert record == LITHOCHOLIC_ACID_RECORD


def test_extract_record_rejects_substring_only_matches():
    # several records contain 'cholic acid' as a substring, none reports it
    assert (
        SRM1950data(None).extract_record(
            json.loads(SEARCH_NAME_RESPONSE), "cholic acid"
        )
        is None
    )


def test_extract_record_by_hmdbid():
    record = SRM1950data(None).extract_record(
        json.loads(SEARCH_HMDBID_RESPONSE), HMDB_ID, by_hmdbid=True
    )
    assert record == LITHOCHOLIC_ACID_RECORD


def test_extract_record_by_hmdbid_rejects_legacy_id():
    # 'HMDB0000003' is only reported in the legacy 'hmdb_id' column
    assert (
        SRM1950data(None).extract_record(
            json.loads(SEARCH_NAME_RESPONSE), LEGACY_HMDB_ID, by_hmdbid=True
        )
        is None
    )


def test_extract_record_by_hmdbid_rejects_missing_accession():
    # 'NA' is the service placeholder for compounds without a HMDB entry and
    # is never a valid accession to search for
    assert (
        SRM1950data(None).extract_record(
            json.loads(SEARCH_NAME_RESPONSE), "NA", by_hmdbid=True
        )
        is None
    )


def test_extract_record_without_results():
    assert (
        SRM1950data(None).extract_record(
            json.loads(SEARCH_UNKNOWN_RESPONSE), COMPOUND_NAME
        )
        is None
    )


def test_format_record():
    assert SRM1950data(None).format_record(LITHOCHOLIC_ACID_RECORD) == RESULT


def test_format_record_strips_whitespace():
    # a few records report their concentration with stray whitespace around it
    record = {
        "id": 1,
        "name": "some metabolite",
        "hmdb_id": "HMDB0000001",
        "actual_hmdb_id": "HMDB0000123",
        "description": "NMR",
        "concentration": "  0.133 ± 0.038",
    }
    assert SRM1950data(None).format_record(record) == {
        "concentration": "0.133 ± 0.038 µM",
        "compound_name": "some metabolite",
        "hmdbid": "HMDB0000123",
    }


def test_format_record_omits_missing_accession():
    # records reporting the 'NA' placeholder are returned without hmdbid
    assert SRM1950data(None).format_record(DIOXOLITHOCHOLIC_ACID_RECORD) == {
        "concentration": "0.0066 ± 0.0009 µM",
        "compound_name": "Dioxolithocholic acid",
    }


def test_format_record_without_concentration():
    record = {
        "id": 1,
        "name": "some metabolite",
        "hmdb_id": "HMDB0000001",
        "actual_hmdb_id": "HMDB0000123",
        "description": "NMR",
        "concentration": None,
    }
    assert SRM1950data(None).format_record(record) is None


def test_get_conversions():
    jobs = SRM1950data(None).get_conversion_functions()
    assert ("hmdbid", "concentration", "SRM1950data") in jobs
    assert ("compound_name", "concentration", "SRM1950data") in jobs
