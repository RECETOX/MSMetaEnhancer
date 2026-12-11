import asyncio
import json
from urllib.parse import parse_qs

import mock
import pytest

from MSMetaEnhancer.libs.converters.web import Wikidata
from MSMetaEnhancer.libs.utils.Monitor import Monitor
from tests.utils import wrap_with_session


def test_get_conversions():
    conversions = Wikidata(None).get_conversion_functions()

    assert ("compound_name", "casno", "Wikidata") in conversions
    assert ("compound_name", "inchi", "Wikidata") in conversions
    assert ("compound_name", "inchikey", "Wikidata") in conversions
    assert ("compound_name", "canonical_smiles", "Wikidata") in conversions
    assert ("compound_name", "pubchemid", "Wikidata") in conversions
    assert ("casno", "compound_name", "Wikidata") in conversions
    assert ("casno", "inchi", "Wikidata") in conversions
    assert ("casno", "inchikey", "Wikidata") in conversions
    assert ("casno", "canonical_smiles", "Wikidata") in conversions
    assert ("casno", "pubchemid", "Wikidata") in conversions
    assert ("wikidataid", "casno", "Wikidata") in conversions
    assert ("pubchemid", "inchi", "Wikidata") in conversions
    assert ("inchi", "inchikey", "Wikidata") in conversions
    assert ("inchikey", "compound_name", "Wikidata") in conversions
    assert ("canonical_smiles", "pubchemid", "Wikidata") in conversions


def test_get_conversions_expose_all_attributes_as_sources():
    # every reported attribute is also a source attribute, so all conversions
    # between the reported attributes are exposed (issue #199)
    converter = Wikidata(None)
    conversions = converter.get_conversion_functions()
    expected = {
        (source, target)
        for source in converter.attributes
        for target in converter.attributes
        if source != target
    }
    assert {(source, target) for source, target, _ in conversions} == expected


def test_from_name_queries_wikidata_and_parses_attributes():
    converter = Wikidata(None)
    converter.query_the_service = mock.AsyncMock(
        return_value=json.dumps(
            {
                "results": {
                    "bindings": [
                        {
                            "compound_name": {"value": "Aspirin"},
                            "casno": {"value": "50-78-2"},
                            "inchi": {"value": "InChI=1S/C9H8O4"},
                            "inchikey": {"value": "BSYNRYMUTXBXSQ-UHFFFAOYSA-N"},
                            "canonical_smiles": {
                                "value": "CC(=O)OC1=CC=CC=C1C(=O)O"
                            },
                            "pubchemid": {"value": "2244"},
                        }
                    ]
                }
            }
        )
    )

    result = asyncio.run(converter.from_name("aspirin"))

    converter.query_the_service.assert_called_once()
    service, args = converter.query_the_service.call_args.args[:2]
    query_params = parse_qs(args)
    assert service == "Wikidata"
    assert query_params["format"] == ["json"]
    assert 'mwapi:search "aspirin"' in query_params["query"][0]
    assert result == {
        "compound_name": "Aspirin",
        "casno": "50-78-2",
        "inchi": "InChI=1S/C9H8O4",
        "inchikey": "BSYNRYMUTXBXSQ-UHFFFAOYSA-N",
        "canonical_smiles": "CC(=O)OC1=CC=CC=C1C(=O)O",
        "pubchemid": "2244",
    }


def test_multiple_name_conversions_reuse_cached_service_request():
    converter = Wikidata(None)
    converter.loop_request = mock.AsyncMock(
        return_value=json.dumps(
            {
                "results": {
                    "bindings": [
                        {
                            "compound_name": {"value": "Aspirin"},
                            "casno": {"value": "50-78-2"},
                        }
                    ]
                }
            }
        )
    )

    async def convert_multiple_attributes():
        name_result = await converter.from_name("aspirin")
        casno_result = await converter.compound_name_to_casno("aspirin")
        return name_result, casno_result

    name_result, casno_result = asyncio.run(convert_multiple_attributes())

    converter.loop_request.assert_awaited_once()
    assert name_result["compound_name"] == "Aspirin"
    assert casno_result["casno"] == "50-78-2"


def test_from_casno_queries_cas_property():
    converter = Wikidata(None)
    converter.query_the_service = mock.AsyncMock(
        return_value=json.dumps(
            {
                "results": {
                    "bindings": [
                        {
                            "compound_name": {"value": "Aspirin"},
                            "casno": {"value": "50-78-2"},
                        }
                    ]
                }
            }
        )
    )

    result = asyncio.run(converter.from_casno("50-78-2"))

    _, args = converter.query_the_service.call_args.args[:2]
    query = parse_qs(args)["query"][0]
    assert "?item wdt:P231 ?casno ." in query
    assert 'FILTER(?casno = "50-78-2")' in query
    assert result == {"compound_name": "Aspirin", "casno": "50-78-2"}


def test_from_casno_queries_hyphenated_form_of_unhyphenated_input():
    converter = Wikidata(None)
    converter.query_the_service = mock.AsyncMock(
        return_value=json.dumps(
            {
                "results": {
                    "bindings": [
                        {
                            "compound_name": {"value": "aspirin"},
                            "casno": {"value": "50-78-2"},
                        }
                    ]
                }
            }
        )
    )

    result = asyncio.run(converter.from_casno("50782"))

    _, args = converter.query_the_service.call_args.args[:2]
    query = parse_qs(args)["query"][0]
    assert 'FILTER(?casno = "50-78-2")' in query
    assert result == {"compound_name": "aspirin", "casno": "50-78-2"}


def test_from_casno_keeps_unparsable_input_unchanged():
    converter = Wikidata(None)
    converter.query_the_service = mock.AsyncMock(
        return_value='{"results": {"bindings": []}}'
    )

    asyncio.run(converter.from_casno("not-a-cas-number"))

    _, args = converter.query_the_service.call_args.args[:2]
    query = parse_qs(args)["query"][0]
    assert 'FILTER(?casno = "not-a-cas-number")' in query


@pytest.mark.parametrize(
    "method, identifier, query_fragment",
    [
        ("from_wikidataid", "Q18216", "BIND(wd:Q18216 AS ?item)"),
        (
            "from_pubchemid",
            "2244",
            'wdt:P662 ?identifier',
        ),
        (
            "from_inchi",
            "InChI=1S/C9H8O4",
            "wdt:P234 ?identifier",
        ),
        (
            "from_inchikey",
            "BSYNRYMUTXBXSQ-UHFFFAOYSA-N",
            "wdt:P235 ?identifier",
        ),
        (
            "from_canonical_smiles",
            "CC(=O)OC1=CC=CC=C1C(=O)O",
            "wdt:P233 ?identifier",
        ),
    ],
)
def test_identifier_lookups(method, identifier, query_fragment):
    converter = Wikidata(None)
    converter.query_the_service = mock.AsyncMock(
        return_value=json.dumps(
            {
                "results": {
                    "bindings": [
                        {
                            "compound_name": {"value": "aspirin"},
                            "pubchemid": {"value": "2244"},
                            "wikidataid": {"value": "Q18216"},
                        }
                    ]
                }
            }
        )
    )

    result = asyncio.run(getattr(converter, method)(identifier))

    query = parse_qs(converter.query_the_service.call_args.args[1])["query"][0]
    assert query_fragment in query
    if method != "from_wikidataid":
        assert f'FILTER(STR(?identifier) = "{identifier}")' in query
    assert result == {
        "compound_name": "aspirin",
        "pubchemid": "2244",
        "wikidataid": "Q18216",
    }


def test_from_wikidataid_rejects_invalid_ids():
    converter = Wikidata(None)
    converter.query_the_service = mock.AsyncMock()

    result = asyncio.run(converter.from_wikidataid("Q1 } SERVICE"))

    assert result == {}
    converter.query_the_service.assert_not_called()


@pytest.mark.dependency()
def test_service_available():
    assert Monitor.check_service(Monitor.get_base_url(Wikidata(None)))


@pytest.mark.dependency(depends=["test_service_available"])
def test_aspirin_name_lookup_live():
    result = asyncio.run(wrap_with_session(Wikidata, "from_name", ["aspirin"]))

    assert result["casno"] == "50-78-2"
    assert result["canonical_smiles"] == "CC(=O)OC1=CC=CC=C1C(=O)O"
    assert result["pubchemid"] == "2244"


@pytest.mark.dependency(depends=["test_aspirin_name_lookup_live"])
def test_aspirin_cas_lookup_live():
    result = asyncio.run(wrap_with_session(Wikidata, "from_casno", ["50-78-2"]))

    assert result["compound_name"].casefold() == "aspirin"


@pytest.mark.dependency(depends=["test_aspirin_name_lookup_live"])
@pytest.mark.parametrize(
    "method, identifier",
    [
        ("from_wikidataid", "Q18216"),
        ("from_pubchemid", "2244"),
        (
            "from_inchi",
            "InChI=1S/C9H8O4/c1-6(10)13-8-5-3-2-4-7(8)9(11)12/h2-5H,1H3,(H,11,12)",
        ),
        ("from_inchikey", "BSYNRYMUTXBXSQ-UHFFFAOYSA-N"),
        ("from_canonical_smiles", "CC(=O)OC1=CC=CC=C1C(=O)O"),
    ],
)
def test_aspirin_identifier_lookup_live(method, identifier):
    result = asyncio.run(wrap_with_session(Wikidata, method, [identifier]))

    assert result["casno"] == "50-78-2"
    assert result["canonical_smiles"] == "CC(=O)OC1=CC=CC=C1C(=O)O"
    assert result["wikidataid"] == "Q18216"


@pytest.mark.dependency(depends=["test_aspirin_name_lookup_live"])
def test_aspirin_unhyphenated_cas_lookup_live():
    """
    Wikidata stores CAS numbers hyphenated only, so the unhyphenated form has to
    be normalised before querying - without it this lookup returns no item.
    """
    result = asyncio.run(wrap_with_session(Wikidata, "from_casno", ["50782"]))

    assert result["wikidataid"] == "Q18216"
    assert result["casno"] == "50-78-2"
    assert result["compound_name"].casefold() == "aspirin"
