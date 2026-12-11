import asyncio
import json
from frozendict import frozendict

from MSMetaEnhancer.libs.converters.web.WebConverter import WebConverter
from MSMetaEnhancer.libs.utils.Generic import string_to_seconds
from MSMetaEnhancer.libs.utils.Errors import UnknownResponse
from MSMetaEnhancer.libs.utils.Throttler import Throttler


class PubChem(WebConverter):
    """
    PubChem is the world's largest collection of freely accessible chemical information.

    PubChem service: https://pubchem.ncbi.nlm.nih.gov/
    PUG-View documentation: https://pubchemdocs.ncbi.nlm.nih.gov/pug-view

    In addition to chemical identifiers, this converter reports the PubChem "Chemical
    Classes" section of a compound
    (https://pubchem.ncbi.nlm.nih.gov/compound/{cid}#section=Chemical-Classes) as the
    attribute `chemical_classes`. The section is served by the PUG-View service only by
    CID, so other identifiers are resolved by the already implemented PUG-REST
    conversions first. All entries reported in the section and in its nested subsections
    are deduplicated and joined with ";" into the attribute value.
    """

    SECTION_HEADING = "Chemical Classes"
    """TOCHeading of the section reporting the compound classes."""

    JOIN_SEPARATOR = ";"
    """Separator used to join all reported entries into the attribute value."""

    def __init__(self, session):
        super().__init__(session)
        # service URLs
        self.endpoints = {
            "PubChem": "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/",
            "PubChemView": "https://pubchem.ncbi.nlm.nih.gov/rest/pug_view/data/compound/",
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
            ("compound_name", "pubchemid", "from_name"),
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
            ("smiles", "inchi", "from_smiles"),
            ("smiles", "inchikey", "from_smiles"),
            ("smiles", "iupac_name", "from_smiles"),
            ("smiles", "formula", "from_smiles"),
            ("smiles", "canonical_smiles", "from_smiles"),
            ("smiles", "isomeric_smiles", "from_smiles"),
            ("smiles", "pubchemid", "from_smiles"),
            ("canonical_smiles", "inchi", "from_smiles"),
            ("canonical_smiles", "inchikey", "from_smiles"),
            ("canonical_smiles", "iupac_name", "from_smiles"),
            ("canonical_smiles", "formula", "from_smiles"),
            ("canonical_smiles", "isomeric_smiles", "from_smiles"),
            ("canonical_smiles", "pubchemid", "from_smiles"),
            ("isomeric_smiles", "inchi", "from_smiles"),
            ("isomeric_smiles", "inchikey", "from_smiles"),
            ("isomeric_smiles", "iupac_name", "from_smiles"),
            ("isomeric_smiles", "formula", "from_smiles"),
            ("isomeric_smiles", "canonical_smiles", "from_smiles"),
            ("isomeric_smiles", "pubchemid", "from_smiles"),
            ("casno", "chemical_classes", "chemical_classes_from_casno"),
            ("compound_name", "chemical_classes", "chemical_classes_from_name"),
            ("inchi", "chemical_classes", "chemical_classes_from_inchi"),
            ("inchikey", "chemical_classes", "chemical_classes_from_inchikey"),
            ("pubchemid", "chemical_classes", "chemical_classes_from_pubchemid"),
        ]
        self.create_top_level_conversion_methods(conversions)

        self.throttler = Throttler(rate_limit=4)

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
        return {}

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

    async def from_smiles(self, smiles):
        """
        Convert SMILES to all possible attributes using PubChem service
        The SMILES is submitted to the PUG-REST structure search, which
        standardizes it, so both the canonical and the isomeric form of a
        compound are resolved.
        More info: https://pubchemdocs.ncbi.nlm.nih.gov/pug-rest

        :param smiles: given SMILES
        :return: all found data
        """
        args = "smiles/JSON"
        return await self.call_service(args, "POST", frozendict({"smiles": smiles}))

    async def chemical_classes_from_pubchemid(self, pubchemid):
        """
        Obtain chemical classes based on given PubChem ID using PubChem PUG-View service
        More info: https://pubchemdocs.ncbi.nlm.nih.gov/pug-view

        :param pubchemid: given PubChem ID
        :return: all found data
        """
        args = f"{pubchemid}/JSON?heading=Chemical+Classes"
        async with self.throttler:
            response = await self.query_the_service("PubChemView", args)
        if response:
            entries = self.parse_chemical_classes(response)
            if entries:
                return {"chemical_classes": self.JOIN_SEPARATOR.join(entries)}
        return None

    async def chemical_classes_from_name(self, name):
        """
        Convert Chemical name to chemical classes using PubChem services.
        The name is resolved to a PubChem CID by the existing PubChem conversion,
        the section itself is obtained from the PUG-View service.
        More info: https://pubchemdocs.ncbi.nlm.nih.gov/pug-view

        :param name: given Chemical name
        :return: all found data
        """
        result = await self.from_name(name)
        pubchemid = result.get("pubchemid") if result else None
        if pubchemid is None:
            return None
        return await self.chemical_classes_from_pubchemid(pubchemid)

    async def chemical_classes_from_casno(self, cas_number):
        """
        Convert CAS number to chemical classes using PubChem services.
        The CAS number is resolved to a PubChem CID by the existing PubChem conversion,
        the section itself is obtained from the PUG-View service.
        More info: https://pubchemdocs.ncbi.nlm.nih.gov/pug-view

        :param cas_number: given CAS number
        :return: all found data
        """
        result = await self.from_casno(cas_number)
        pubchemid = result.get("pubchemid") if result else None
        if pubchemid is None:
            return None
        return await self.chemical_classes_from_pubchemid(pubchemid)

    async def chemical_classes_from_inchi(self, inchi):
        """
        Convert InChI to chemical classes using PubChem services.
        The InChI is resolved to a PubChem CID by the existing PubChem conversion,
        the section itself is obtained from the PUG-View service.
        More info: https://pubchemdocs.ncbi.nlm.nih.gov/pug-view

        :param inchi: given InChI
        :return: all found data
        """
        result = await self.from_inchi(inchi)
        pubchemid = result.get("pubchemid") if result else None
        if pubchemid is None:
            return None
        return await self.chemical_classes_from_pubchemid(pubchemid)

    async def chemical_classes_from_inchikey(self, inchikey):
        """
        Convert InChiKey to chemical classes using PubChem services.
        The InChIKey is resolved to a PubChem CID by the existing PubChem conversion,
        the section itself is obtained from the PUG-View service.
        More info: https://pubchemdocs.ncbi.nlm.nih.gov/pug-view

        :param inchikey: given InChiKey
        :return: all found data
        """
        result = await self.from_inchikey(inchikey)
        pubchemid = result.get("pubchemid") if result else None
        if pubchemid is None:
            return None
        return await self.chemical_classes_from_pubchemid(pubchemid)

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

    async def process_request(self, response, url, method):
        """
        Redefined parent method with additional adjustment of throttling.

        :param response: given async response
        :param url: service URL
        :param method: GET/POST
        :return: processed response
        """
        result = await response.text()
        if "X-Throttling-Control" in response.headers:
            sleep_time = self.adjust_throttling(
                response.headers["X-Throttling-Control"]
            )
            if sleep_time:
                await asyncio.sleep(sleep_time)
        if response.status == 404 and url.startswith(self.endpoints["PubChemView"]):
            # PUG-View reports records without the requested section (and unknown
            # compounds) as 'not found', which means there is no data rather than
            # an error
            return None
        if response.ok:
            return result
        else:
            raise UnknownResponse(
                f"Unknown response {response.status}:{result} for {method} request on {url}."
            )

    def adjust_throttling(self, throttling_header):
        """
        Adjust current requests rate based on Dynamic Request Throttling provided by PubChem.

        More info: https://pubchemdocs.ncbi.nlm.nih.gov/dynamic-request-throttling

        :param throttling_header: header containing current service load info
        """

        def parse_status(part):
            value = part.split(": ")[1]
            return int(value.split(" (")[1][:-2])

        def parse_pubchem_info(header):
            """
            Parse PubChem header regarding Dynamic Request Throttling.

            It has the following form of three indicators:
            Request Count status: Green (0%), Request Time status: Green (0%), WebConverter status: Green (20%)

            :param header: given PubChem header with Throttling info
            :return: most critical indicator value (maximum of three) with possible complete blacklist indicator
            """
            indicators = header.split(",")
            blocked = False
            sleep_time = 0
            if "too many requests per second or blacklisted" in indicators[-1]:
                blocked = True
            if "Remaining blocking time" in indicators[-1]:
                sleep_time = string_to_seconds(indicators[-1].split(": ")[1])
                blocked = True
            return {
                "load": max([parse_status(indicator) for indicator in indicators[:3]]),
                "blocked": blocked,
                "sleep_time": sleep_time,
            }

        status = parse_pubchem_info(throttling_header)
        if status["blocked"] or status["load"] > 75:
            self.throttler.decrease_limit()
        elif status["load"] < 25:
            self.throttler.increase_limit()
        return status["sleep_time"]

    def parse_attributes(self, response):
        """
        Parse all available attributes (specified in self.attributes) from given response.

        Method does not return anything, instead stores data in local cache.

        :param response: given JSON
        :return: all parsed data
        """
        response_json = json.loads(response)
        result = {}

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

    def parse_chemical_classes(self, response) -> list[str]:
        """
        Parse all chemical class entries from a given PUG-View record response.

        The entries of the "Chemical Classes" section and of all its nested subsections
        are collected in document order, duplicate entries are removed.

        :param response: given JSON
        :return: list of all reported chemical class entries
        """
        record = json.loads(response).get("Record", {})
        entries = []
        for section in record.get("Section", []):
            entries += self._collect_chemical_classes(section)
        return list(dict.fromkeys(entries))

    def _collect_chemical_classes(self, section):
        """
        Collect chemical class entries from the given section of the table of contents.

        If the section is the "Chemical Classes" section, all entries reported in it and
        in its subsections are collected, otherwise only its subsections are searched.

        :param section: given section of the table of contents
        :return: list of reported entries
        """
        if not isinstance(section, dict):
            return []
        if section.get("TOCHeading") == self.SECTION_HEADING:
            return self._collect_entries(section)
        entries = []
        for subsection in section.get("Section", []):
            entries += self._collect_chemical_classes(subsection)
        return entries

    def _collect_entries(self, section):
        """
        Collect all string entries reported in the given section and its subsections.

        :param section: given section of the table of contents
        :return: list of reported entries
        """
        entries = []
        for information in section.get("Information", []):
            if not isinstance(information, dict):
                continue
            for string_with_markup in information.get("Value", {}).get(
                "StringWithMarkup", []
            ):
                if not isinstance(string_with_markup, dict):
                    continue
                value = string_with_markup.get("String")
                if value:
                    entries.append(value)
        for subsection in section.get("Section", []):
            entries += self._collect_entries(subsection)
        return entries
