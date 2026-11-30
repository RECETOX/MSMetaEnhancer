import json
from frozendict import frozendict

from MSMetaEnhancer.libs.converters.web.PubChemThrottling import (
    PUBCHEM_THROTTLER,
    PubChemThrottling,
)
from MSMetaEnhancer.libs.converters.web.WebConverter import WebConverter


class PubChemChemicalClasses(PubChemThrottling, WebConverter):
    """
    PubChem is the world's largest collection of freely accessible chemical information.

    PubChem service: https://pubchem.ncbi.nlm.nih.gov/
    PUG-View documentation: https://pubchemdocs.ncbi.nlm.nih.gov/pug-view
    PUG-REST documentation: https://pubchemdocs.ncbi.nlm.nih.gov/pug-rest

    This converter retrieves the "Chemical Classes" section of a PubChem compound record
    from the PUG-View service, shown on the compound pages under
    https://pubchem.ncbi.nlm.nih.gov/compound/{cid}#section=Chemical-Classes.

    PUG-View serves this section only for records identified by a PubChem CID, so other
    identifiers (compound name, CAS number, InChI, InChIKey, SMILES) are first resolved
    to the CID via the PUG-REST service.

    All entries reported in the section and in its nested subsections (deduplicated, in
    document order) are joined with ";" into the single attribute `chemical_classes`.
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

        # generate top level methods defining allowed conversions
        conversions = [
            ("casno", "chemical_classes", "from_casno"),
            ("compound_name", "chemical_classes", "from_name"),
            ("inchi", "chemical_classes", "from_inchi"),
            ("inchikey", "chemical_classes", "from_inchikey"),
            ("smiles", "chemical_classes", "from_smiles"),
            ("pubchemid", "chemical_classes", "from_pubchemid"),
        ]
        self.create_top_level_conversion_methods(conversions)

        # shared throttler, PubChem is limited to 5 requests per second in total
        self.throttler = PUBCHEM_THROTTLER

    async def from_pubchemid(self, pubchemid):
        """
        Obtain chemical classes based on given PubChem ID using PubChem PUG-View service
        More info: https://pubchemdocs.ncbi.nlm.nih.gov/pug-view

        :param pubchemid: given PubChem ID
        :return: all found data
        """
        return await self.chemical_classes_of_cid(pubchemid)

    async def from_name(self, name):
        """
        Convert Chemical name to chemical classes using PubChem services.
        The name is resolved to a PubChem CID by PUG-REST, the section is obtained from PUG-View.
        More info: https://pubchemdocs.ncbi.nlm.nih.gov/pug-rest
        More info: https://pubchemdocs.ncbi.nlm.nih.gov/pug-view

        :param name: given Chemical name
        :return: all found data
        """
        pubchemid = await self._resolve_pubchemid(f"name/{name}/JSON")
        return await self._chemical_classes_of_resolved_id(pubchemid)

    async def from_casno(self, cas_number):
        """
        Convert CAS number to chemical classes using PubChem services.
        CAS numbers are resolved by the name search, which includes synonyms.
        The CID is obtained from PUG-REST, the section from PUG-View.
        More info: https://pubchemdocs.ncbi.nlm.nih.gov/pug-rest
        More info: https://pubchemdocs.ncbi.nlm.nih.gov/pug-view

        :param cas_number: given CAS number
        :return: all found data
        """
        pubchemid = await self._resolve_pubchemid(f"name/{cas_number}/JSON")
        return await self._chemical_classes_of_resolved_id(pubchemid)

    async def from_inchi(self, inchi):
        """
        Convert InChI to chemical classes using PubChem services.
        The InChI is resolved to a PubChem CID by PUG-REST, the section is obtained from PUG-View.
        More info: https://pubchemdocs.ncbi.nlm.nih.gov/pug-rest
        More info: https://pubchemdocs.ncbi.nlm.nih.gov/pug-view

        :param inchi: given InChI
        :return: all found data
        """
        pubchemid = await self._resolve_pubchemid(
            "inchi/JSON", method="POST", data=frozendict({"inchi": inchi})
        )
        return await self._chemical_classes_of_resolved_id(pubchemid)

    async def from_inchikey(self, inchikey):
        """
        Convert InChiKey to chemical classes using PubChem services.
        The InChIKey is resolved to a PubChem CID by PUG-REST, the section is obtained from PUG-View.
        More info: https://pubchemdocs.ncbi.nlm.nih.gov/pug-rest
        More info: https://pubchemdocs.ncbi.nlm.nih.gov/pug-view

        :param inchikey: given InChiKey
        :return: all found data
        """
        pubchemid = await self._resolve_pubchemid(
            "inchikey/JSON", method="POST", data=frozendict({"inchikey": inchikey})
        )
        return await self._chemical_classes_of_resolved_id(pubchemid)

    async def from_smiles(self, smiles):
        """
        Convert SMILES to chemical classes using PubChem services.
        The SMILES is resolved to a PubChem CID by PUG-REST, the section is obtained from PUG-View.
        More info: https://pubchemdocs.ncbi.nlm.nih.gov/pug-rest
        More info: https://pubchemdocs.ncbi.nlm.nih.gov/pug-view

        :param smiles: given SMILES
        :return: all found data
        """
        pubchemid = await self._resolve_pubchemid(
            "smiles/JSON", method="POST", data=frozendict({"smiles": smiles})
        )
        return await self._chemical_classes_of_resolved_id(pubchemid)

    async def _resolve_pubchemid(self, args, method="GET", data=None):
        """
        Resolve the PubChem CID of the compound identified by the given PUG-REST query.

        Uses a throttler to control maximal number of simultaneous requests being processed per second.
        Limited to 5 requests per second, can be dynamically lowered at times of excessive load.

        More info: https://pubchemdocs.ncbi.nlm.nih.gov/programmatic-access$_requestvolumelimitations

        :param args: additional url suffix
        :param method: POST of GET
        :param data: source data for POST request
        :return: PubChem CID of the first matching compound or None
        """
        async with self.throttler:
            response = await self.query_the_service(
                "PubChem", args, method=method, data=data
            )
        if response:
            return self.extract_pubchemid(response)

    @staticmethod
    def extract_pubchemid(response):
        """
        Extract the PubChem CID of the first compound reported by a PUG-REST response.

        :param response: JSON string from the PUG-REST service
        :return: PubChem CID of the first matching compound or None
        """
        response_json = json.loads(response)
        compounds = response_json.get("PC_Compounds", [])
        if not compounds:
            return None
        return compounds[0].get("id", {}).get("id", {}).get("cid", None)

    async def _chemical_classes_of_resolved_id(self, pubchemid):
        """
        Obtain the chemical classes of a compound identified by a resolved PubChem CID.

        :param pubchemid: resolved PubChem CID or None
        :return: all found data
        """
        if pubchemid is None:
            return None
        return await self.chemical_classes_of_cid(pubchemid)

    async def chemical_classes_of_cid(self, pubchemid):
        """
        Obtain the chemical classes of the compound with given PubChem CID from PUG-View.

        :param pubchemid: given PubChem CID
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

    async def process_request(self, response, url, method):
        """
        Redefined parent method treating missing records as no data instead of an error.

        PubChem answers unknown compounds and records without the requested section with
        a 'not found' response, which means there is no data rather than an error.

        :param response: given async response
        :param url: service URL
        :param method: GET/POST
        :return: processed response
        """
        if response.status == 404:
            return None
        return await super().process_request(response, url, method)
