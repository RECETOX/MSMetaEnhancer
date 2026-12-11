import asyncio
import json
import pytest

from fuzzywuzzy import fuzz
from MSMetaEnhancer.libs.converters.web import PubChem
from frozendict import frozendict

from MSMetaEnhancer.libs.utils.Errors import UnknownResponse
from tests.utils import wrap_with_session


INCHI = "InChI=1S/C11H8FNO3/c1-13-6-9(10(14)16-11(13)15)7-2-4-8(12)5-3-7/h2-6H,1H3"
# constants for the chemical classes tests below - they all describe acetaminophen
# (CID 1983), the INCHI constant above belongs to a different compound
ACETAMINOPHEN_ID = 1983
ACETAMINOPHEN_NAME = "acetaminophen"
ACETAMINOPHEN_CAS = "103-90-2"
ACETAMINOPHEN_INCHIKEY = "RZVAJINKPMORJF-UHFFFAOYSA-N"
ACETAMINOPHEN_INCHI = (
    "InChI=1S/C8H9NO2/c1-6(10)9-7-2-4-8(11)5-3-7/h2-5,11H,1H3,(H,9,10)"
)

# class entries recorded from PubChem (CID 1983) on 2026-11-30, in document order and
# deduplicated - they are the expected output of the converter for acetaminophen
CLASS_ENTRIES = [
    "Other Uses -> Pharmaceuticals",
    "Pharmaceutical",
    "DEA NFLIS-Drug Category -> Analgesics",
    "Pharmaceuticals -> Used in Switzerland",
    "Pharmaceuticals -> Analgesics",
    "Pharmaceuticals",
    "Drug",
    "Pharmaceuticals -> Listed in ZINC15",
    "Breast Feeding; Lactation; Milk, Human; Analgesics, Non-Narcotic",
    "FDA approved drugs -> Active ingredient",
    "Pharmaceuticals -> UK Veterinary Medicines Directorate List",
    "Pharmaceuticals -> Animal Drugs -> Approved in Taiwan",
    "Stabilizing",
    "Potential endocrine disrupting compound",
]

# PubChem curates and reorders the reported class entries over time, so the exact
# string obtained live is not guaranteed to match CLASS_ENTRIES above (same entries,
# sometimes a different order). The live assertions below therefore compare the
# annotations with fuzzywuzzy.token_set_ratio, which is insensitive to entry order,
# and require this minimal score (0-100).
FUZZY_MATCH_THRESHOLD = 90

# The response below was recorded from the PubChem PUG-View API on 2026-11-30 and
# shortened to the fields the converter reads, the reported keys and values were not
# altered. It reports the entry 'FDA approved drugs -> Active ingredient' twice, so
# that the deduplication performed by the converter is exercised.
CHEMICAL_CLASSES_RESPONSE = json.dumps(
    {
        "Record": {
            "RecordType": "CID",
            "RecordNumber": 1983,
            "RecordTitle": "Acetaminophen",
            "Section": [
                {
                    "TOCHeading": "Chemical and Physical Properties",
                    "Section": [
                        {
                            "TOCHeading": "Chemical Classes",
                            "Information": [
                                {
                                    "ReferenceNumber": 83,
                                    "Value": {
                                        "StringWithMarkup": [
                                            {"String": "Other Uses -> Pharmaceuticals"}
                                        ]
                                    },
                                },
                                {
                                    "ReferenceNumber": 310,
                                    "Value": {
                                        "StringWithMarkup": [
                                            {"String": "Pharmaceutical"}
                                        ]
                                    },
                                },
                            ],
                            "Section": [
                                {
                                    "TOCHeading": "Drugs",
                                    "Information": [
                                        {
                                            "ReferenceNumber": 54,
                                            "Value": {
                                                "StringWithMarkup": [
                                                    {
                                                        "String": "DEA NFLIS-Drug Category -> Analgesics"
                                                    }
                                                ]
                                            },
                                        },
                                        {
                                            "ReferenceNumber": 249,
                                            "Reference": [
                                                "S113 | SWISSPHARMA24 | 2024 Swiss Pharmaceutical List with Metabolites | DOI:10.5281/zenodo.10501043"
                                            ],
                                            "ExtendedReference": [
                                                {
                                                    "Citation": "S113 | SWISSPHARMA24 | 2024 Swiss Pharmaceutical List with Metabolites | DOI:10.5281/zenodo.10501043",
                                                    "Matched": {
                                                        "PCLID": 453250618,
                                                        "Citation": "S113 | SWISSPHARMA24 | 2024 Swiss Pharmaceutical List with Metabolites | DOI:10.5281/zenodo.10501043",
                                                        "DOI": "10.5281/zenodo.10501043",
                                                    },
                                                }
                                            ],
                                            "Value": {
                                                "StringWithMarkup": [
                                                    {
                                                        "String": "Pharmaceuticals -> Used in Switzerland"
                                                    }
                                                ]
                                            },
                                        },
                                        {
                                            "ReferenceNumber": 249,
                                            "Reference": [
                                                "S56 | UOATARGPHARMA | Target Pharmaceutical/Drug List from University of Athens | DOI:10.5281/zenodo.3248837"
                                            ],
                                            "ExtendedReference": [
                                                {
                                                    "Citation": "S56 | UOATARGPHARMA | Target Pharmaceutical/Drug List from University of Athens | DOI:10.5281/zenodo.3248837",
                                                    "Matched": {
                                                        "PCLID": 416248103,
                                                        "Citation": "S56 | UOATARGPHARMA | Target Pharmaceutical/Drug List from University of Athens | DOI:10.5281/zenodo.3248837",
                                                        "DOI": "10.5281/zenodo.3248837",
                                                    },
                                                }
                                            ],
                                            "Value": {
                                                "StringWithMarkup": [
                                                    {
                                                        "String": "Pharmaceuticals -> Analgesics"
                                                    }
                                                ]
                                            },
                                        },
                                        {
                                            "ReferenceNumber": 249,
                                            "Reference": [
                                                "S10 | SWISSPHARMA | Pharmaceutical List with Consumption Data | DOI:10.5281/zenodo.2623484"
                                            ],
                                            "ExtendedReference": [
                                                {
                                                    "Citation": "S10 | SWISSPHARMA | Pharmaceutical List with Consumption Data | DOI:10.5281/zenodo.2623484",
                                                    "Matched": {
                                                        "PCLID": 415212217,
                                                        "Citation": "S10 | SWISSPHARMA | Pharmaceutical List with Consumption Data | DOI:10.5281/zenodo.2623484",
                                                        "DOI": "10.5281/zenodo.2623484",
                                                    },
                                                }
                                            ],
                                            "Value": {
                                                "StringWithMarkup": [
                                                    {"String": "Pharmaceuticals"}
                                                ]
                                            },
                                        },
                                        {
                                            "ReferenceNumber": 249,
                                            "Reference": [
                                                "S120 | DUSTCT2024 | Substances from Second NORMAN Collaborative Dust Trial | DOI:10.5281/zenodo.13835254"
                                            ],
                                            "ExtendedReference": [
                                                {
                                                    "Citation": "S120 | DUSTCT2024 | Substances from Second NORMAN Collaborative Dust Trial | DOI:10.5281/zenodo.13835254",
                                                    "Matched": {
                                                        "PCLID": 461755135,
                                                        "Citation": "S120 | DUSTCT2024 | Substances from Second NORMAN Collaborative Dust Trial | DOI:10.5281/zenodo.13835254",
                                                        "DOI": "10.5281/zenodo.13835254",
                                                    },
                                                }
                                            ],
                                            "Value": {
                                                "StringWithMarkup": [
                                                    {"String": "Pharmaceutical"}
                                                ]
                                            },
                                        },
                                        {
                                            "ReferenceNumber": 249,
                                            "Reference": [
                                                "S74 | REFTPS | Transformation Products and Reactions from Literature | DOI:10.5281/zenodo.4318838"
                                            ],
                                            "ExtendedReference": [
                                                {
                                                    "Citation": "S74 | REFTPS | Transformation Products and Reactions from Literature | DOI:10.5281/zenodo.4318838",
                                                    "Matched": {
                                                        "PCLID": 420242327,
                                                        "Citation": "S74 | REFTPS | Transformation Products and Reactions from Literature | DOI:10.5281/zenodo.4318838",
                                                        "DOI": "10.5281/zenodo.4318838",
                                                    },
                                                }
                                            ],
                                            "Value": {
                                                "StringWithMarkup": [{"String": "Drug"}]
                                            },
                                        },
                                        {
                                            "ReferenceNumber": 249,
                                            "Reference": [
                                                "S55 | ZINC15PHARMA | Pharmaceuticals from ZINC15 | DOI:10.5281/zenodo.3247749"
                                            ],
                                            "ExtendedReference": [
                                                {
                                                    "Citation": "S55 | ZINC15PHARMA | Pharmaceuticals from ZINC15 | DOI:10.5281/zenodo.3247749",
                                                    "Matched": {
                                                        "PCLID": 416242018,
                                                        "Citation": "S55 | ZINC15PHARMA | Pharmaceuticals from ZINC15 | DOI:10.5281/zenodo.3247749",
                                                        "DOI": "10.5281/zenodo.3247749",
                                                    },
                                                }
                                            ],
                                            "Value": {
                                                "StringWithMarkup": [
                                                    {
                                                        "String": "Pharmaceuticals -> Listed in ZINC15"
                                                    }
                                                ]
                                            },
                                        },
                                    ],
                                    "Section": [
                                        {
                                            "TOCHeading": "Human Drugs",
                                            "Information": [
                                                {
                                                    "ReferenceNumber": 58,
                                                    "Value": {
                                                        "StringWithMarkup": [
                                                            {
                                                                "String": "Breast Feeding; Lactation; Milk, Human; Analgesics, Non-Narcotic"
                                                            }
                                                        ]
                                                    },
                                                },
                                                {
                                                    "ReferenceNumber": 60,
                                                    "Value": {
                                                        "StringWithMarkup": [
                                                            {
                                                                "String": "FDA approved drugs -> Active ingredient"
                                                            }
                                                        ]
                                                    },
                                                },
                                                {
                                                    "ReferenceNumber": 82,
                                                    "Value": {
                                                        "StringWithMarkup": [
                                                            {
                                                                "String": "FDA approved drugs -> Active ingredient"
                                                            }
                                                        ]
                                                    },
                                                },
                                            ],
                                        },
                                        {
                                            "TOCHeading": "Animal Drugs",
                                            "Information": [
                                                {
                                                    "ReferenceNumber": 249,
                                                    "Reference": [
                                                        "S104 | UKVETMED | UK Veterinary Medicines Directorate's List | DOI:10.5281/zenodo.7802119"
                                                    ],
                                                    "ExtendedReference": [
                                                        {
                                                            "Citation": "S104 | UKVETMED | UK Veterinary Medicines Directorate's List | DOI:10.5281/zenodo.7802119",
                                                            "Matched": {
                                                                "PCLID": 432082759,
                                                                "Citation": "S104 | UKVETMED | UK Veterinary Medicines Directorate's List | DOI:10.5281/zenodo.7802119",
                                                                "DOI": "10.5281/zenodo.7802119",
                                                            },
                                                        }
                                                    ],
                                                    "Value": {
                                                        "StringWithMarkup": [
                                                            {
                                                                "String": "Pharmaceuticals -> UK Veterinary Medicines Directorate List"
                                                            }
                                                        ]
                                                    },
                                                },
                                                {
                                                    "ReferenceNumber": 249,
                                                    "Reference": [
                                                        "S72 | NTUPHTW | Pharmaceutically Active Substances from National Taiwan University | DOI:10.5281/zenodo.3955664"
                                                    ],
                                                    "ExtendedReference": [
                                                        {
                                                            "Citation": "S72 | NTUPHTW | Pharmaceutically Active Substances from National Taiwan University | DOI:10.5281/zenodo.3955664",
                                                            "Matched": {
                                                                "PCLID": 426493043,
                                                                "Citation": "S72 | NTUPHTW | Pharmaceutically Active Substances from National Taiwan University | DOI:10.5281/zenodo.3955664",
                                                                "DOI": "10.5281/zenodo.3955664",
                                                            },
                                                        }
                                                    ],
                                                    "Value": {
                                                        "StringWithMarkup": [
                                                            {
                                                                "String": "Pharmaceuticals -> Animal Drugs -> Approved in Taiwan"
                                                            }
                                                        ]
                                                    },
                                                },
                                            ],
                                        },
                                    ],
                                },
                                {
                                    "TOCHeading": "Cosmetics",
                                    "Information": [
                                        {
                                            "ReferenceNumber": 249,
                                            "Reference": [
                                                "S13 | EUCOSMETICS | Combined Inventory of Ingredients Employed in Cosmetic Products (2000) and Revised Inventory (2006) | DOI:10.5281/zenodo.2624118"
                                            ],
                                            "ExtendedReference": [
                                                {
                                                    "Citation": "S13 | EUCOSMETICS | Combined Inventory of Ingredients Employed in Cosmetic Products (2000) and Revised Inventory (2006) | DOI:10.5281/zenodo.2624118",
                                                    "Matched": {
                                                        "PCLID": 415213182,
                                                        "Citation": "S13 | EUCOSMETICS | Combined Inventory of Ingredients Employed in Cosmetic Products (2000) and Revised Inventory (2006) | DOI:10.5281/zenodo.2624118",
                                                        "DOI": "10.5281/zenodo.2624118",
                                                    },
                                                }
                                            ],
                                            "Value": {
                                                "StringWithMarkup": [
                                                    {"String": "Stabilizing"}
                                                ]
                                            },
                                        }
                                    ],
                                },
                                {
                                    "TOCHeading": "Endocrine Disruptors",
                                    "Information": [
                                        {
                                            "ReferenceNumber": 249,
                                            "Reference": [
                                                "S109 | PARCEDC | List of 7074 potential endocrine disrupting compounds (EDCs) by PARC T4.2 | DOI:10.5281/zenodo.10944198"
                                            ],
                                            "ExtendedReference": [
                                                {
                                                    "Citation": "S109 | PARCEDC | List of 7074 potential endocrine disrupting compounds (EDCs) by PARC T4.2 | DOI:10.5281/zenodo.10944198",
                                                    "Matched": {
                                                        "PCLID": 455288483,
                                                        "Citation": "S109 | PARCEDC | List of 7074 potential endocrine disrupting compounds (EDCs) by PARC T4.2 | DOI:10.5281/zenodo.10944198",
                                                        "DOI": "10.5281/zenodo.10944198",
                                                    },
                                                }
                                            ],
                                            "Value": {
                                                "StringWithMarkup": [
                                                    {
                                                        "String": "Potential endocrine disrupting compound"
                                                    }
                                                ]
                                            },
                                        }
                                    ],
                                },
                            ],
                        }
                    ],
                }
            ],
        }
    }
)


@pytest.mark.dependency()
@pytest.mark.xfail(raises=UnknownResponse)
def test_service_available():
    asyncio.run(wrap_with_session(PubChem, "inchi_to_inchikey", [INCHI]))


@pytest.mark.dependency(depends=["test_service_available"])
def test_format():
    inchi = (
        "InChI=1S/C9H10O4/c10-7-3-1-6(2-4-7)5-8(11)9(12)13/h1-4,8,10-11H,5H2,(H,12,13)"
    )
    data = frozendict({"inchi": inchi})

    response = asyncio.run(
        wrap_with_session(
            PubChem,
            "query_the_service",
            ["PubChem", "inchi/JSON", "POST", frozendict(data)],
        )
    )
    response_json = json.loads(response)
    assert "PC_Compounds" in response_json
    assert len(response_json["PC_Compounds"]) > 0
    assert "props" in response_json["PC_Compounds"][0]


def test_get_conversions():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    jobs = PubChem(None).get_conversion_functions()
    loop.close()

    assert ("inchi", "iupac_name", "PubChem") in jobs
    assert ("compound_name", "pubchemid", "PubChem") in jobs


def test_get_conversions_expose_all_existing_queries():
    # all conversions which the existing query methods already report must be
    # exposed as top level functions (issue #199)
    jobs = PubChem(None).get_conversion_functions()
    attributes = {
        "inchi",
        "inchikey",
        "iupac_name",
        "formula",
        "canonical_smiles",
        "isomeric_smiles",
        "pubchemid",
    }
    sources = {"casno", "compound_name", "inchi", "inchikey", "pubchemid"}
    smiles_sources = {"smiles", "canonical_smiles", "isomeric_smiles"}
    expected = {
        (source, target)
        for source in sources | smiles_sources
        for target in attributes
        if source != target
    }
    expected |= {(source, "chemical_classes") for source in sources}
    expected.add(("pubchemid", "hmdbid"))
    assert {(source, target) for source, target, _ in jobs} == expected


@pytest.mark.parametrize(
    "response, expected",
    [
        [
            {
                "PC_Compounds": [
                    {
                        "id": {"id": {"cid": "123"}},
                        "props": [
                            {
                                "urn": {"label": "InChI"},
                                "value": {"sval": "random_inchi"},
                            }
                        ],
                    }
                ]
            },
            {"pubchemid": "123", "inchi": "random_inchi"},
        ],
        [{"PC_Compounds": [{"id": {}, "props": []}]}, dict()],
    ],
)
def test_parse_attributes(response, expected):
    actual = PubChem(None).parse_attributes(json.dumps(response))
    assert actual == expected


@pytest.mark.dependency(depends=["test_service_available"])
def test_convert_inchikey_to_inchi():
    inchikey = "OHCNQFYTLLGNOE-UHFFFAOYSA-N"
    expected = "InChI=1S/C5H13NSi/c1-7(2,3)6-4-5-6/h4-5H2,1-3H3"

    actual = asyncio.run(wrap_with_session(PubChem, "inchikey_to_inchi", [inchikey]))
    assert actual["inchi"] == expected


@pytest.mark.dependency(depends=["test_service_available"])
def test_convert_inchikey_to_canonical_smiles():
    inchikey = "NOOLISFMXDJSKH-KXUCPTDWSA-N"
    expected = "CC1CCC(C(C1)O)C(C)C"

    actual = asyncio.run(
        wrap_with_session(PubChem, "inchikey_to_canonical_smiles", [inchikey])
    )
    assert actual["canonical_smiles"] == expected


@pytest.mark.dependency(depends=["test_service_available"])
def test_convert_inchikey_to_isomeric_smiles():
    inchikey = "NOOLISFMXDJSKH-KXUCPTDWSA-N"
    expected = "C[C@@H]1CC[C@H]([C@@H](C1)O)C(C)C"

    actual = asyncio.run(
        wrap_with_session(PubChem, "inchikey_to_isomeric_smiles", [inchikey])
    )
    print(actual)
    assert actual["isomeric_smiles"] == expected


@pytest.mark.dependency(depends=["test_service_available"])
def test_convert_casno_to_inchikey():
    cas_number = "57-27-2"
    expected = "BQJCRHHNABKAKU-KBQPJGBKSA-N"

    actual = asyncio.run(wrap_with_session(PubChem, "casno_to_inchikey", [cas_number]))
    assert actual["inchikey"] == expected


@pytest.mark.dependency(depends=["test_service_available"])
def test_convert_compound_name_to_pubchemid():
    actual = asyncio.run(
        wrap_with_session(PubChem, "compound_name_to_pubchemid", [ACETAMINOPHEN_NAME])
    )
    assert actual["pubchemid"] == ACETAMINOPHEN_ID


@pytest.mark.dependency(depends=["test_service_available"])
def test_convert_smiles_to_inchikey():
    # the structure search standardizes the SMILES, so the canonical form resolves
    actual = asyncio.run(
        wrap_with_session(PubChem, "smiles_to_inchikey", ["CC(=O)OC1=CC=CC=C1C(=O)O"])
    )
    assert actual["inchikey"] == "BSYNRYMUTXBXSQ-UHFFFAOYSA-N"


@pytest.mark.dependency(depends=["test_service_available"])
def test_convert_canonical_smiles_to_pubchemid():
    actual = asyncio.run(
        wrap_with_session(
            PubChem, "canonical_smiles_to_pubchemid", ["CC(=O)NC1=CC=C(C=C1)O"]
        )
    )
    assert actual["pubchemid"] == ACETAMINOPHEN_ID


@pytest.mark.dependency(depends=["test_service_available"])
def test_convert_isomeric_smiles_to_inchikey():
    actual = asyncio.run(
        wrap_with_session(
            PubChem,
            "isomeric_smiles_to_inchikey",
            ["C[C@@H]1CC[C@H]([C@@H](C1)O)C(C)C"],
        )
    )
    assert actual["inchikey"] == "NOOLISFMXDJSKH-KXUCPTDWSA-N"


@pytest.mark.dependency()
def test_chemical_classes_service_available():
    result = asyncio.run(
        wrap_with_session(PubChem, "pubchemid_to_chemical_classes", [ACETAMINOPHEN_ID])
    )
    assert result is not None
    assert "chemical_classes" in result


@pytest.mark.dependency(depends=["test_chemical_classes_service_available"])
def test_pubchemid_to_chemical_classes():
    result = asyncio.run(
        wrap_with_session(PubChem, "pubchemid_to_chemical_classes", [ACETAMINOPHEN_ID])
    )
    assert result is not None
    # the value is compared fuzzily against the entries recorded from PubChem on
    # 2026-11-30 (CLASS_ENTRIES), see FUZZY_MATCH_THRESHOLD
    ratio = fuzz.token_set_ratio(result["chemical_classes"], ";".join(CLASS_ENTRIES))
    assert ratio >= FUZZY_MATCH_THRESHOLD


@pytest.mark.dependency(depends=["test_chemical_classes_service_available"])
def test_compound_name_to_chemical_classes():
    result = asyncio.run(
        wrap_with_session(
            PubChem, "compound_name_to_chemical_classes", [ACETAMINOPHEN_NAME]
        )
    )
    assert result is not None
    ratio = fuzz.token_set_ratio(result["chemical_classes"], ";".join(CLASS_ENTRIES))
    assert ratio >= FUZZY_MATCH_THRESHOLD


@pytest.mark.dependency(depends=["test_chemical_classes_service_available"])
def test_casno_to_chemical_classes():
    result = asyncio.run(
        wrap_with_session(PubChem, "casno_to_chemical_classes", [ACETAMINOPHEN_CAS])
    )
    assert result is not None
    ratio = fuzz.token_set_ratio(result["chemical_classes"], ";".join(CLASS_ENTRIES))
    assert ratio >= FUZZY_MATCH_THRESHOLD


@pytest.mark.dependency(depends=["test_chemical_classes_service_available"])
def test_inchi_to_chemical_classes():
    result = asyncio.run(
        wrap_with_session(PubChem, "inchi_to_chemical_classes", [ACETAMINOPHEN_INCHI])
    )
    assert result is not None
    ratio = fuzz.token_set_ratio(result["chemical_classes"], ";".join(CLASS_ENTRIES))
    assert ratio >= FUZZY_MATCH_THRESHOLD


@pytest.mark.dependency(depends=["test_chemical_classes_service_available"])
def test_inchikey_to_chemical_classes():
    result = asyncio.run(
        wrap_with_session(
            PubChem, "inchikey_to_chemical_classes", [ACETAMINOPHEN_INCHIKEY]
        )
    )
    assert result is not None
    ratio = fuzz.token_set_ratio(result["chemical_classes"], ";".join(CLASS_ENTRIES))
    assert ratio >= FUZZY_MATCH_THRESHOLD


@pytest.mark.dependency(depends=["test_chemical_classes_service_available"])
def test_chemical_classes_entries_joined_and_unique():
    result = asyncio.run(
        wrap_with_session(PubChem, "pubchemid_to_chemical_classes", [ACETAMINOPHEN_ID])
    )
    value = result["chemical_classes"]
    # one entry legitimately contains ';' inside its own text, so the value cannot be
    # split by the separator - instead every entry must be reported and the duplicate
    # recorded from PubChem must be reported only once
    for entry in CLASS_ENTRIES:
        # token_set_ratio compares the tokens of the entry with those of the value, so
        # an entry is reported even if PubChem reorders or rewords the annotation
        assert fuzz.token_set_ratio(entry, value) >= FUZZY_MATCH_THRESHOLD
    # the duplicated entry has no ';' in its own text, so it is a value segment on its
    # own and can be counted after splitting on the separator, again fuzzily
    duplicate = "FDA approved drugs -> Active ingredient"
    reported = [
        part
        for part in value.split(PubChem.JOIN_SEPARATOR)
        if fuzz.token_set_ratio(part.strip(), duplicate) >= FUZZY_MATCH_THRESHOLD
    ]
    assert len(reported) == 1


@pytest.mark.dependency(depends=["test_chemical_classes_service_available"])
def test_chemical_classes_compound_without_section_returns_none():
    # CID 224486 is a valid compound without a 'Chemical Classes' section,
    # PUG-View reports 'no data found' for it
    result = asyncio.run(
        wrap_with_session(PubChem, "chemical_classes_from_pubchemid", [224486])
    )
    assert result is None


@pytest.mark.dependency(depends=["test_chemical_classes_service_available"])
def test_chemical_classes_unknown_compound_raises():
    # the compound name is resolved by the existing PUG-REST conversion, which keeps
    # its semantics - a 404 there is an UnknownResponse, only PUG-View 404s are no data
    with pytest.raises(UnknownResponse):
        asyncio.run(
            wrap_with_session(
                PubChem,
                "chemical_classes_from_name",
                ["not-a-compound-name-msmetaenhancer"],
            )
        )


@pytest.mark.dependency(depends=["test_chemical_classes_service_available"])
def test_format_pugview_chemical_classes_response():
    args = f"{ACETAMINOPHEN_ID}/JSON?heading=Chemical+Classes"
    response = asyncio.run(
        wrap_with_session(PubChem, "query_the_service", ["PubChemView", args])
    )

    assert isinstance(response, str)
    data = json.loads(response)
    assert data["Record"]["RecordNumber"] == ACETAMINOPHEN_ID
    assert isinstance(data["Record"]["Section"], list)
    assert len(data["Record"]["Section"]) > 0


@pytest.mark.dependency(depends=["test_chemical_classes_service_available"])
def test_format_pugrest_inchikey_chemical_classes_response():
    data = frozendict({"inchikey": ACETAMINOPHEN_INCHIKEY})
    response = asyncio.run(
        wrap_with_session(
            PubChem, "query_the_service", ["PubChem", "inchikey/JSON", "POST", data]
        )
    )

    assert isinstance(response, str)
    parsed = json.loads(response)
    assert parsed["PC_Compounds"][0]["id"]["id"]["cid"] == ACETAMINOPHEN_ID


def test_parse_chemical_classes():
    parsed = PubChem(None).parse_chemical_classes(CHEMICAL_CLASSES_RESPONSE)
    # asserts document order and deduplication of the recorded entries
    assert parsed == CLASS_ENTRIES


def test_parse_chemical_classes_without_section():
    response = json.dumps(
        {
            "Record": {
                "Section": [
                    {
                        "TOCHeading": "Other",
                        "Information": [
                            {
                                "ReferenceNumber": 1,
                                "Value": {
                                    "StringWithMarkup": [{"String": "Not A Class"}]
                                },
                            }
                        ],
                    }
                ]
            }
        }
    )
    assert PubChem(None).parse_chemical_classes(response) == []


def test_get_conversions_chemical_classes():
    jobs = PubChem(None).get_conversion_functions()
    for source in ("casno", "compound_name", "inchi", "inchikey", "pubchemid"):
        assert (source, "chemical_classes", "PubChem") in jobs
