"""
SRM1950 data (https://srm1950-data.wishartlab.com) reports the metabolite
concentration values measured in NIST SRM 1950, the widely used human plasma
standard reference material. The concentrations were determined with several
analytical platforms (NMR, DI-MS/MS, LC-MS/MS and ICP-MS) and complemented by
concentrations mined from the literature, see the SRM1950 paper of the Wishart
research group (https://srm1950-data.wishartlab.com/about).
"""

import json
from urllib.parse import quote_plus

from MSMetaEnhancer.libs.converters.web.WebConverter import WebConverter
from MSMetaEnhancer.libs.utils.Generic import pad_hmdb_id


class SRM1950data(WebConverter):
    """
    SRM1950 data is a database of quantitative metabolite concentrations in
    human plasma reported by the Wishart research group.

    SRM1950 data service: https://srm1950-data.wishartlab.com/

    The service offers no dedicated API, but its compound search also serves
    JSON when requested with the `.json` extension, which is used here. The
    search matches the searched term as a substring of the reported name or
    HMDB accession only, so results always contain related compounds (e.g.
    conjugates) and a compound is accepted only on an exact match.

    Note that the `hmdb_id` column of the records uses the legacy HMDB
    numbering (e.g. `HMDB0000003` for lithocholic acid), which neither the
    site search nor the current `hmdbid` values of MSMetaEnhancer use. The
    current accession is reported as `actual_hmdb_id` and is used for matching
    and reporting alike. Compounds that the service reports without a HMDB
    entry, mostly lipid names, carry the placeholder `NA` instead and are
    returned without `hmdbid`.

    Clients often hold the five-digit HMDB IDs of the pre-2013 numbering,
    which are the current accessions without the zero padding. Those IDs are
    padded to seven digits before querying, so `HMDB00761` is searched as
    `HMDB0000761` like in the rest of the library.
    """

    UNIT = "µM"
    """Unit of the reported concentrations, displayed by the service."""

    MISSING_ACCESSION = "NA"
    """Placeholder reported by the service instead of a HMDB accession."""

    def __init__(self, session):
        super().__init__(session)
        # service URLs
        self.endpoints = {
            "SRM1950": "https://srm1950-data.wishartlab.com/",
        }

        # generate top level methods defining allowed conversions
        conversions = [
            ("hmdbid", "concentration", "concentration_from_hmdbid"),
            ("compound_name", "concentration", "concentration_from_name"),
        ]
        self.create_top_level_conversion_methods(conversions)

    async def concentration_from_name(self, compound_name):
        """
        Convert compound name to its concentration using SRM1950 data.

        Only compounds reported under the given name by the service are
        accepted, substrings and related compound names are rejected.

        :param compound_name: given compound name
        :return: concentration together with compound name and HMDB ID
        """
        return await self._from_search(compound_name)

    async def concentration_from_hmdbid(self, hmdbid):
        """
        Convert HMDB ID to the compound concentration using SRM1950 data.

        Five-digit IDs are padded to the seven-digit form before querying.
        The service searches its records by their current HMDB accession
        (`actual_hmdb_id`), legacy accessions (its `hmdb_id` column) are not
        found and are reported as no data.

        :param hmdbid: given HMDB ID (e.g. 'HMDB0000761')
        :return: concentration together with compound name and HMDB ID
        """
        return await self._from_search(pad_hmdb_id(hmdbid), by_hmdbid=True)

    async def _from_search(self, term, by_hmdbid=False):
        """
        Search SRM1950 data for the given term and return the attributes of
        the matching compound.

        :param term: search term (compound name or HMDB ID)
        :param by_hmdbid: whether the term is a HMDB ID instead of a name
        :return: all found data or None
        """
        args = f"search/compounds.json?query={quote_plus(term)}&commit=Search"
        response = await self.query_the_service("SRM1950", args)
        record = self.extract_record(self.parse_search(response), term, by_hmdbid)
        if record is None:
            return None
        return self.format_record(record)

    @staticmethod
    def parse_search(response):
        """
        Parse the compound records of a SRM1950 data search response.

        :param response: JSON string from the /search/compounds.json endpoint
        :return: list of compound records (empty when nothing matches)
        """
        return json.loads(response)

    @staticmethod
    def extract_record(records, term, by_hmdbid=False):
        """
        Obtain the record corresponding to the searched term.

        The search matches substrings of the reported names and HMDB
        accessions, so related compounds (e.g. 'Lithocholic acid-3-sulfate'
        for 'Lithocholic acid') are returned as well and only the record
        reporting the searched term exactly is accepted.

        :param records: compound records of a search response
        :param term: term that was used for the search
        :param by_hmdbid: whether the term is a HMDB ID instead of a name
        :return: matching record or None
        """
        searched = term.strip().casefold()
        if by_hmdbid and searched == SRM1950data.MISSING_ACCESSION.casefold():
            return None
        for record in records:
            field = "actual_hmdb_id" if by_hmdbid else "name"
            value = record.get(field)
            if isinstance(value, str) and value.strip().casefold() == searched:
                return record
        return None

    @classmethod
    def format_record(cls, record):
        """
        Format a SRM1950 data record into the converter attributes.

        The JSON search response reports the concentration as a
        'mean ± sd' string without a unit, which the service displays as µM
        for every analytical platform. Records reporting the 'NA' placeholder
        instead of a HMDB accession are returned without `hmdbid`.

        :param record: dict representing a single compound record
        :return: dict of parsed attributes or None if no concentration is reported
        """
        concentration = (record.get("concentration") or "").strip()
        if not concentration:
            return None
        attrs = {
            "concentration": f"{concentration} {cls.UNIT}",
            "compound_name": record.get("name"),
        }
        hmdbid = (record.get("actual_hmdb_id") or "").strip()
        if hmdbid and hmdbid.casefold() != cls.MISSING_ACCESSION.casefold():
            attrs["hmdbid"] = hmdbid
        return attrs
