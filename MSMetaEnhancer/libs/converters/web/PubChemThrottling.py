import asyncio

from MSMetaEnhancer.libs.utils.Generic import string_to_seconds
from MSMetaEnhancer.libs.utils.Errors import UnknownResponse
from MSMetaEnhancer.libs.utils.Throttler import Throttler


PUBCHEM_THROTTLER = Throttler(rate_limit=4)
"""
Throttler shared by all PubChem converters.

PubChem limits requests to 5 requests per second per client, so a single throttler
is shared to keep the combined request rate of all PubChem converters within this
limit.
"""


class PubChemThrottling:
    """
    Request handling with adjustment of throttling, shared by all PubChem converters.
    """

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
