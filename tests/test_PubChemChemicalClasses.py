import asyncio
import json
import pytest

from frozendict import frozendict

from MSMetaEnhancer.libs.converters.web import PubChem, PubChemChemicalClasses
from MSMetaEnhancer.libs.converters.web.PubChemThrottling import PUBCHEM_THROTTLER
from tests.utils import wrap_with_session


PUBCHEM_ID = 1983
COMPOUND_NAME = "acetaminophen"
CAS_NUMBER = "103-90-2"
INCHIKEY = "RZVAJINKPMORJF-UHFFFAOYSA-N"
INCHI = "InChI=1S/C8H9NO2/c1-6(10)9-7-2-4-8(11)5-3-7/h2-5,11H,1H3,(H,9,10)"
SMILES = "CC(=O)NC1=CC=C(C=C1)O"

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

# The response below was recorded from the PubChem PUG-View API on 2026-11-30 and shortened
# to the fields the converter reads, the reported keys and values were not altered.
# It reports the entry 'FDA approved drugs -> Active ingredient' twice, so that the
# deduplication performed by the converter is exercised.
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

# resolution response recorded from the PubChem PUG-REST API, shortened to the CID
RESOLUTION_RESPONSE = json.dumps(
    {"PC_Compounds": [{"id": {"id": {"cid": PUBCHEM_ID}}}]}
)


@pytest.mark.dependency()
def test_service_available():
    result = asyncio.run(
        wrap_with_session(
            PubChemChemicalClasses, "pubchemid_to_chemical_classes", [PUBCHEM_ID]
        )
    )
    assert result is not None
    assert "chemical_classes" in result


@pytest.mark.dependency(depends=["test_service_available"])
def test_pubchemid_to_chemical_classes():
    result = asyncio.run(
        wrap_with_session(
            PubChemChemicalClasses, "pubchemid_to_chemical_classes", [PUBCHEM_ID]
        )
    )
    assert result is not None
    # the expected value is a live-data constant recorded from PubChem on 2026-11-30
    assert result["chemical_classes"] == ";".join(CLASS_ENTRIES)


@pytest.mark.dependency(depends=["test_service_available"])
def test_compound_name_to_chemical_classes():
    result = asyncio.run(
        wrap_with_session(
            PubChemChemicalClasses, "compound_name_to_chemical_classes", [COMPOUND_NAME]
        )
    )
    assert result is not None
    assert result["chemical_classes"] == ";".join(CLASS_ENTRIES)


@pytest.mark.dependency(depends=["test_service_available"])
def test_casno_to_chemical_classes():
    result = asyncio.run(
        wrap_with_session(
            PubChemChemicalClasses, "casno_to_chemical_classes", [CAS_NUMBER]
        )
    )
    assert result is not None
    assert result["chemical_classes"] == ";".join(CLASS_ENTRIES)


@pytest.mark.dependency(depends=["test_service_available"])
def test_inchi_to_chemical_classes():
    result = asyncio.run(
        wrap_with_session(PubChemChemicalClasses, "inchi_to_chemical_classes", [INCHI])
    )
    assert result is not None
    assert result["chemical_classes"] == ";".join(CLASS_ENTRIES)


@pytest.mark.dependency(depends=["test_service_available"])
def test_inchikey_to_chemical_classes():
    result = asyncio.run(
        wrap_with_session(
            PubChemChemicalClasses, "inchikey_to_chemical_classes", [INCHIKEY]
        )
    )
    assert result is not None
    assert result["chemical_classes"] == ";".join(CLASS_ENTRIES)


@pytest.mark.dependency(depends=["test_service_available"])
def test_smiles_to_chemical_classes():
    result = asyncio.run(
        wrap_with_session(
            PubChemChemicalClasses, "smiles_to_chemical_classes", [SMILES]
        )
    )
    assert result is not None
    assert result["chemical_classes"] == ";".join(CLASS_ENTRIES)


@pytest.mark.dependency(depends=["test_service_available"])
def test_entries_are_joined_with_separator_and_unique():
    result = asyncio.run(
        wrap_with_session(
            PubChemChemicalClasses, "pubchemid_to_chemical_classes", [PUBCHEM_ID]
        )
    )
    value = result["chemical_classes"]
    # one entry legitimately contains ';' inside its own text, so the value cannot be
    # split by the separator - instead every entry must be reported and the duplicate
    # recorded from PubChem must be reported only once
    for entry in CLASS_ENTRIES:
        assert entry in value
    assert value.count("FDA approved drugs -> Active ingredient") == 1


@pytest.mark.dependency(depends=["test_service_available"])
def test_compound_without_chemical_classes_returns_none():
    # CID 224486 is a valid compound without a 'Chemical Classes' section,
    # PUG-View reports 'no data found' for it
    result = asyncio.run(
        wrap_with_session(PubChemChemicalClasses, "from_pubchemid", [224486])
    )
    assert result is None


@pytest.mark.dependency(depends=["test_service_available"])
def test_unknown_compound_returns_none():
    # PubChem answers unknown names with 'not found', which means no data
    result = asyncio.run(
        wrap_with_session(
            PubChemChemicalClasses, "from_name", ["not-a-compound-name-msmetaenhancer"]
        )
    )
    assert result is None


@pytest.mark.dependency(depends=["test_service_available"])
def test_format_pugview_response():
    args = f"{PUBCHEM_ID}/JSON?heading=Chemical+Classes"
    response = asyncio.run(
        wrap_with_session(
            PubChemChemicalClasses, "query_the_service", ["PubChemView", args]
        )
    )

    assert isinstance(response, str)
    data = json.loads(response)
    assert data["Record"]["RecordNumber"] == PUBCHEM_ID
    assert isinstance(data["Record"]["Section"], list)
    assert len(data["Record"]["Section"]) > 0


@pytest.mark.dependency(depends=["test_service_available"])
def test_format_pugrest_inchikey_response():
    data = frozendict({"inchikey": INCHIKEY})
    response = asyncio.run(
        wrap_with_session(
            PubChemChemicalClasses,
            "query_the_service",
            ["PubChem", "inchikey/JSON", "POST", data],
        )
    )

    assert isinstance(response, str)
    parsed = json.loads(response)
    assert parsed["PC_Compounds"][0]["id"]["id"]["cid"] == PUBCHEM_ID


def test_shared_throttler():
    # both PubChem converters must share one throttler to keep their combined request
    # rate within the limit of 5 requests per second
    assert (
        PubChemChemicalClasses(None).throttler
        is PubChem(None).throttler
        is PUBCHEM_THROTTLER
    )


def test_parse_chemical_classes():
    parsed = PubChemChemicalClasses(None).parse_chemical_classes(
        CHEMICAL_CLASSES_RESPONSE
    )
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
    assert PubChemChemicalClasses(None).parse_chemical_classes(response) == []


def test_extract_pubchemid():
    assert PubChemChemicalClasses(None).extract_pubchemid(RESOLUTION_RESPONSE) == 1983


def test_extract_pubchemid_without_compounds():
    assert (
        PubChemChemicalClasses(None).extract_pubchemid(json.dumps({"PC_Compounds": []}))
        is None
    )


def test_extract_pubchemid_without_key():
    assert PubChemChemicalClasses(None).extract_pubchemid(json.dumps({})) is None


def test_get_conversions():
    jobs = PubChemChemicalClasses(None).get_conversion_functions()
    for source in (
        "casno",
        "compound_name",
        "inchi",
        "inchikey",
        "smiles",
        "pubchemid",
    ):
        assert (source, "chemical_classes", "PubChemChemicalClasses") in jobs
    assert ("compound_name", "inchi", "PubChemChemicalClasses") not in jobs
