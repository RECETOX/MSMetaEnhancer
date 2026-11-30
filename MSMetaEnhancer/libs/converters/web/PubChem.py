import json
from frozendict import frozendict

from MSMetaEnhancer.libs.converters.web.PubChemThrottling import (
    PUBCHEM_THROTTLER,
    PubChemThrottling,
)
from MSMetaEnhancer.libs.converters.web.WebConverter import WebConverter


class PubChem(PubChemThrottling, WebConverter):
    """
    PubChem is the world's largest collection of freely accessible chemical information.

    PubChem service: https://pubchem.ncbi.nlm.nih.gov/
    """

    def __init__(self, session):
        super().__init__(session)
        # service URLs
        self.endpoints = {
            "PubChem": "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/"
        }

        self.attributes = [
            {"code": "inchi", "label": "InChI", "extra": None},
            {"code": "inchikey", "label": "InChIKey", "extra": None},
            {"code": "iupac_name", "label": "IUPAC Name", "extra": "Preferred"},
            {"code": "formula", "label": "Molecular Formula", "extra": None},
            {"code": "canonical_smiles", "label": "SMILES", "extra": "Connectivity"},
            {"code": "isomeric_smiles", "label": "SMILES", "extra": "Absolute"},
        ]

        # generate top level methods defining allowed conversions
        conversions = [
            ("casno", "inchi", "from_casno"),
            ("casno", "inchikey", "from_casno"),
            ("casno", "iupac_name", "from_casno"),
            ("casno", "formula", "from_casno"),
            ("casno", "canonical_smiles", "from_casno"),
            ("casno", "isomeric_smiles", "from_casno"),
            ("casno", "pubchemid", "from_casno"),
            ("compound_name", "inchi", "from_name"),
            ("compound_name", "inchikey", "from_name"),
            ("compound_name", "iupac_name", "from_name"),
            ("compound_name", "formula", "from_name"),
            ("compound_name", "canonical_smiles", "from_name"),
            ("compound_name", "isomeric_smiles", "from_name"),
            ("inchi", "inchikey", "from_inchi"),
            ("inchi", "iupac_name", "from_inchi"),
            ("inchi", "formula", "from_inchi"),
            ("inchi", "canonical_smiles", "from_inchi"),
            ("inchi", "isomeric_smiles", "from_inchi"),
            ("inchi", "pubchemid", "from_inchi"),
            ("inchikey", "inchi", "from_inchikey"),
            ("inchikey", "iupac_name", "from_inchikey"),
            ("inchikey", "formula", "from_inchikey"),
            ("inchikey", "canonical_smiles", "from_inchikey"),
            ("inchikey", "isomeric_smiles", "from_inchikey"),
            ("inchikey", "pubchemid", "from_inchikey"),
            ("pubchemid", "inchi", "from_pubchemid"),
            ("pubchemid", "iupac_name", "from_pubchemid"),
            ("pubchemid", "formula", "from_pubchemid"),
            ("pubchemid", "canonical_smiles", "from_pubchemid"),
            ("pubchemid", "isomeric_smiles", "from_pubchemid"),
            ("pubchemid", "inchikey", "from_pubchemid"),
        ]
        self.create_top_level_conversion_methods(conversions)

        # shared throttler, PubChem is limited to 5 requests per second in total
        self.throttler = PUBCHEM_THROTTLER

    async def pubchemid_to_hmdbid(self, pubchemid):
        """
        Obtain HMDB ID identifier based on given PubChem ID using PubChem service
        More info: https://pubchemdocs.ncbi.nlm.nih.gov/pug-rest

        :param pubchemid: given Chemical name
        :return: all found data
        """
        args = f"cid/{pubchemid}/xrefs/RegistryID/JSON"
        async with self.throttler:
            response = await self.query_the_service("PubChem", args)
        response_json = json.loads(response)

        registry_ids = response_json["InformationList"]["Information"][0]["RegistryID"]
        hmdbids = [item for item in registry_ids if item.startswith("HMDB")]

        if len(hmdbids) != 0:
            return {"hmdbid": hmdbids[0]}
        return dict()

    async def from_pubchemid(self, pubchemid):
        """
        Obtain chemical identifiers based on given PubChem ID using PubChem service
        More info: https://pubchemdocs.ncbi.nlm.nih.gov/pug-rest

        :param pubchemid: given Chemical name
        :return: all found data
        """
        args = f"cid/{pubchemid}/JSON"
        return await self.call_service(args, "GET", None)

    async def from_name(self, name):
        """
        Convert Chemical name to all possible attributes using PubChem service
        More info: https://pubchemdocs.ncbi.nlm.nih.gov/pug-rest

        :param name: given Chemical name
        :return: all found data
        """
        args = f"name/{name}/JSON"
        return await self.call_service(args, "GET", None)

    async def from_casno(self, cas_number):
        """
        Convert CAS number to all possible attributes using PubChem service
        CAS numbers are resolved by the name search, which includes synonyms.
        More info: https://pubchemdocs.ncbi.nlm.nih.gov/pug-rest

        :param cas_number: given CAS number
        :return: all found data
        """
        args = f"name/{cas_number}/JSON"
        return await self.call_service(args, "GET", None)

    async def from_inchi(self, inchi):
        """
        Convert InChi to to all possible attributes using PubChem service
        More info: https://pubchemdocs.ncbi.nlm.nih.gov/pug-rest

        :param inchi: given InChi
        :return: all found data
        """
        args = "inchi/JSON"
        return await self.call_service(args, "POST", frozendict({"inchi": inchi}))

    async def from_inchikey(self, inchikey):
        """
        Convert InChiKey to all possible attributes using PubChem service
        More info: https://pubchemdocs.ncbi.nlm.nih.gov/pug-rest

        :param inchikey: given InChiKey
        :return: all found data
        """
        args = "inchikey/JSON"
        return await self.call_service(args, "POST", frozendict({"inchikey": inchikey}))

    async def call_service(self, args, method, data):
        """
        General method to call PubChem service.

        Uses a throttler to control maximal number of simultaneous requests being processed per second.
        Limited to 5 requests per second, can be dynamically lowered at times of excessive load.

        More info: https://pubchemdocs.ncbi.nlm.nih.gov/programmatic-access$_requestvolumelimitations

        :param args: additional url suffix
        :param method: POST of GET
        :param data: source data for POST request
        :return: obtained attributes
        """
        async with self.throttler:
            response = await self.query_the_service(
                "PubChem", args, method=method, data=data
            )
        if response:
            return self.parse_attributes(response)

    def parse_attributes(self, response):
        """
        Parse all available attributes (specified in self.attributes) from given response.

        Method does not return anything, instead stores data in local cache.

        :param response: given JSON
        :return: all parsed data
        """
        response_json = json.loads(response)
        result = dict()

        if "PC_Compounds" in response_json:
            if len(response_json["PC_Compounds"]) > 0:
                first_hit = response_json["PC_Compounds"][0]

                pubchemid = first_hit.get("id", {}).get("id", {}).get("cid", None)
                if pubchemid:
                    result["pubchemid"] = pubchemid

                for prop in first_hit.get("props", {}):
                    label = prop["urn"]["label"]
                    for att in self.attributes:
                        if label == att["label"]:
                            if att["extra"]:
                                if prop["urn"]["name"] == att["extra"]:
                                    result[att["code"]] = prop["value"]["sval"]
                            else:
                                result[att["code"]] = prop["value"]["sval"]
        return result
