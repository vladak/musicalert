"""
Configuration parsing and handling
"""

import logging
from typing import Dict, Optional, Tuple


class ConfigException(Exception):
    """
    For passing information about configparser related errors.
    """


def load_mp3_config(config: Dict, config_file: str) -> Dict:
    """
    Load configuration file. Will exit the program on error.
    :return: dictionary with mp3 file mappings
    """

    logger = logging.getLogger()

    mp3config_section_name = "mp3match"
    if mp3config_section_name not in config.keys():
        raise ConfigException(
            f"Config file {config_file} does not include "
            f"the {mp3config_section_name} section"
        )

    #
    # Check that all mp3 files in the configuration are readable.
    # Of course, this is TOCTOU.
    #
    mp3suffix = ".mp3"
    for file, _ in config[mp3config_section_name].items():
        logger.debug(f"Checking file '{file}'")

        if not file.endswith(mp3suffix):
            raise ConfigException(f"File '{file}' does not end with {mp3suffix}")

        try:
            with open(file, "r", encoding="utf-8"):
                pass
        except IOError as exc:
            raise ConfigException(
                f"File '{file}' cannot be opened for reading"
            ) from exc

    logger.debug(f"File mappings: {dict(config[mp3config_section_name].items())}")

    return config[mp3config_section_name]


def load_hr_config(config: Dict) -> Tuple[Optional[int], Optional[int]]:
    """
    Load start and end hour from configuration file or return None, None.
    :param config: dictionary representing loaded configuration file
    :return: tuple of start and end hour
    """

    logger = logging.getLogger()

    start_hr = None
    end_hr = None

    section_name = "start_end"
    if section_name in config.keys():
        start_hr_config = config[section_name].get("start_hr")
        if start_hr_config:
            logger.debug(f"Using start hr from config: {start_hr_config}")
            start_hr = start_hr_config

        end_hr_config = config[section_name].get("end_hr")
        if end_hr_config:
            logger.debug(f"Using end hr from config: {end_hr_config}")
            end_hr = end_hr_config

    return start_hr, end_hr
