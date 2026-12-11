import asyncio
import pytest
import json

from MSMetaEnhancer.libs.converters.web import IDSM
from frozendict import frozendict

from tests.utils import wrap_with_session


INCHI = "InChI=1S/C11H8FNO3/c1-13-6-9(10(14)16-11(13)15)7-2-4-8(12)5-3-7/h2-6H,1H3"


@pytest.mark.dependency()
def test_service_available():
    asyncio.run(wrap_with_session(IDSM, "inchi_to_inchikey", [INCHI]))


@pytest.mark.dependency(depends=["test_service_available"])
def test_format():
    query = f"""
    SELECT DISTINCT ?value ?type
    FROM pubchem:compound FROM pubchem:inchikey FROM descriptor:compound
    WHERE
    {{
      ?compound sio:SIO_000008 [
        rdf:type ?type;
        sio:SIO_000300 ?value ].
      ?compound sio:SIO_000008 [
        rdf:type sio:CHEMINF_000396;
        sio:SIO_000300 '{INCHI}' ].
    }}
    """
    data = frozendict({"query": query})

    response = asyncio.run(
        wrap_with_session(
            IDSM,
            "query_the_service",
            [
                "IDSM",
                "",
                "POST",
                frozendict(data),
                frozendict({"Accept": "application/sparql-results+json"}),
            ],
        )
    )
    try:
        response_json = json.loads(response)  # Safely parse JSON
    except json.JSONDecodeError as e:
        pytest.fail(f"Failed to decode JSON response: {e}")

    assert "results" in response_json, "Key 'results' not found in response"
    assert "bindings" in response_json["results"], (
        "Key 'bindings' not found in 'results'"
    )
    assert len(response_json["results"]["bindings"]) > 1


def test_get_conversions():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    jobs = IDSM(None).get_conversion_functions()
    loop.close()

    assert ("inchi", "iupac_name", "IDSM") in jobs


def test_get_conversions_expose_all_existing_queries():
    # all conversions which the existing query methods already report must be
    # exposed as top level functions (issue #199); 'from_name', 'from_inchi' and
    # 'from_smiles' return all attributes and 'iupac_name_to_inchi' is itself a
    # top level method
    jobs = IDSM(None).get_conversion_functions()
    attributes = {
        "inchi",
        "iupac_name",
        "inchikey",
        "formula",
        "canonical_smiles",
        "isomeric_smiles",
    }
    expected = {("compound_name", attribute) for attribute in attributes}
    expected |= {("inchi", attribute) for attribute in attributes - {"inchi"}}
    expected |= {("iupac_name", "inchi")}
    expected |= {("smiles", attribute) for attribute in attributes}
    expected |= {
        ("canonical_smiles", attribute)
        for attribute in attributes - {"canonical_smiles"}
    }
    expected |= {
        ("isomeric_smiles", attribute) for attribute in attributes - {"isomeric_smiles"}
    }
    assert {(source, target) for source, target, _ in jobs} == expected


ASPIRIN_SMILES = "CC(=O)OC1=CC=CC=C1C(=O)O"


@pytest.mark.dependency(depends=["test_service_available"])
def test_convert_smiles_to_inchikey():
    actual = asyncio.run(
        wrap_with_session(IDSM, "smiles_to_inchikey", [ASPIRIN_SMILES])
    )
    # the canonical SMILES is also reported by isotope labelled compounds, so the
    # attributes must stem from the compound with the lowest PubChem CID
    assert actual["inchikey"] == "BSYNRYMUTXBXSQ-UHFFFAOYSA-N"


@pytest.mark.dependency(depends=["test_service_available"])
def test_convert_canonical_smiles_to_inchi():
    actual = asyncio.run(
        wrap_with_session(IDSM, "canonical_smiles_to_inchi", [ASPIRIN_SMILES])
    )
    assert actual["inchi"] == (
        "InChI=1S/C9H8O4/c1-6(10)13-8-5-3-2-4-7(8)9(11)12/h2-5H,1H3,(H,11,12)"
    )
    assert actual["formula"] == "C9H8O4"
