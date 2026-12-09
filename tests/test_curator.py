import pytest

from MSMetaEnhancer.libs.Curator import Curator
from MSMetaEnhancer.libs.utils.Job import Job
from MSMetaEnhancer.libs.utils.LogRecord import LogRecord


def test_fix_cas_number():
    curator = Curator()
    assert curator.fix_cas_number("7783893") == "7783-89-3"
    assert curator.fix_cas_number("7783-89-3") == "7783-89-3"


@pytest.mark.parametrize(
    "cas_number, expected",
    [
        ("50782", "50-78-2"),
        ("7647145", "7647-14-5"),
        (" 50782 ", "50-78-2"),
        ("7783-89-3", "7783-89-3"),
        ("not-a-cas-number", "not-a-cas-number"),
        ("5078 2", "5078 2"),
        ("123", "123"),
        ("", ""),
        (50782, 50782),
        (None, None),
    ],
)
def test_fix_cas_number_leaves_non_cas_input_untouched(cas_number, expected):
    assert Curator().fix_cas_number(cas_number) == expected


def test_fix_hmdb_id():
    curator = Curator()
    assert curator.fix_hmdb_id("HMDB00925") == "HMDB0000925"
    assert curator.fix_hmdb_id("HMDB0000925") == "HMDB0000925"


@pytest.mark.parametrize(
    "hmdb_id, expected",
    [
        ("HMDB00925", "HMDB0000925"),
        ("HMDB00003", "HMDB0000003"),
        ("hmdb00925", "HMDB0000925"),
        (" HMDB00925 ", "HMDB0000925"),
        ("HMDB00009250", "HMDB00009250"),
        ("HMDB0925", "HMDB0925"),
        ("HMDB", "HMDB"),
        ("not-an-hmdb-id", "not-an-hmdb-id"),
        ("", ""),
        (925, 925),
        (None, None),
    ],
)
def test_fix_hmdb_id_leaves_other_input_untouched(hmdb_id, expected):
    assert Curator().fix_hmdb_id(hmdb_id) == expected


def test_curate_hmdbid():
    curator = Curator()
    curated = curator.curate_hmdbid({"hmdbid": "HMDB00925", "compound_name": "x"})
    assert curated == {"hmdbid": "HMDB0000925", "compound_name": "x"}
    # metadata without a HMDB ID is returned unchanged
    assert curator.curate_hmdbid({"compound_name": "x"}) == {"compound_name": "x"}


def test_curate_metadata_fixes_casno_and_hmdbid():
    curator = Curator()
    curated = curator.curate_metadata([{"casno": "50782", "hmdbid": "HMDB00925"}])
    assert curated == [{"casno": "50-78-2", "hmdbid": "HMDB0000925"}]


@pytest.mark.parametrize(
    "metadata, validated_metadata, logs_size",
    [
        [{"inchikey": "<html>random content</html>"}, {}, 1],
        [{"smiles": "CC(NC(C)=O)C#N"}, {"smiles": "CC(NC(C)=O)C#N"}, 0],
    ],
)
def test_filter_invalid_metadata(metadata, validated_metadata, logs_size):
    warning = LogRecord(dict())
    job = Job(("smiles", "inchi", "converter"))
    curator = Curator()
    assert curator.filter_invalid_metadata(metadata, warning, job) == validated_metadata
    assert len(warning.logs) == logs_size
