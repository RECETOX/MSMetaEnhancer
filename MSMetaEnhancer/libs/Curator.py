from matchms.filtering.filter_utils.smile_inchi_inchikey_conversions import (
    is_valid_smiles,
    is_valid_inchi,
    is_valid_inchikey,
)
from MSMetaEnhancer.libs.utils.Errors import InvalidAttributeFormat
from MSMetaEnhancer.libs.utils.Generic import (
    fix_cas_number as add_cas_dashes,
    pad_hmdb_id,
)


class Curator:
    """
    Curator makes sure that all data is curated before the actual annotation can proceed.
    Currently, fixing CAS numbers to correct format and padding five-digit HMDB IDs
    to the seven-digit accession form are supported.

    Additionally, it supports metadata validation to make sure the produced data are correct.
    """

    def curate_metadata(self, metadata_list):
        """
        Iterates over given metadata and curates individual entries.

        :param metadata_list: given metadata
        :return: curated metadata
        """
        curated_metadata_list = []
        for metadata in metadata_list:
            curated_metadata = self.curate_casno(metadata)
            curated_metadata_list.append(self.curate_hmdbid(curated_metadata))
        return curated_metadata_list

    def curate_casno(self, metadata):
        """
        Curate metadata of particular spectra.

        :param metadata: given metadata
        :return: curated metadata
        """
        if "casno" in metadata:
            metadata["casno"] = self.fix_cas_number(metadata["casno"])
        return metadata

    @staticmethod
    def fix_cas_number(cas_number):
        """
        Adds dashes to CAS number.

        :param cas_number: given CAS number
        :return: CAS number enriched by dashes (if needed)
        """
        return add_cas_dashes(cas_number)

    def curate_hmdbid(self, metadata):
        """
        Curate metadata of particular spectra.

        :param metadata: given metadata
        :return: curated metadata
        """
        if "hmdbid" in metadata:
            metadata["hmdbid"] = self.fix_hmdb_id(metadata["hmdbid"])
        return metadata

    @staticmethod
    def fix_hmdb_id(hmdb_id):
        """
        Pads five-digit HMDB ID to the seven-digit accession form.

        :param hmdb_id: given HMDB ID
        :return: HMDB ID padded to seven digits (if needed)
        """
        return pad_hmdb_id(hmdb_id)

    @staticmethod
    def filter_invalid_metadata(metadata, log, job):
        """
        Validates metadata and filters out invalid ones.

        :param metadata: metadata content
        :param log: object storing logs related to current metadata
        :param job: executed job
        :return: only valid metadata
        """
        filters = {
            "smiles": is_valid_smiles,
            "canonical_smiles": is_valid_smiles,
            "isomeric_smiles": is_valid_smiles,
            "inchi": is_valid_inchi,
            "inchikey": is_valid_inchikey,
        }

        valid_metadata = {}
        for attribute, value in metadata.items():
            if attribute in filters.keys():
                if filters[attribute](value):
                    valid_metadata[attribute] = value
                else:
                    log.update(
                        InvalidAttributeFormat(
                            f"Obtained {attribute} in invalid format: {value}"
                        ),
                        job,
                        level=2,
                    )
            else:
                valid_metadata[attribute] = value
        return valid_metadata
