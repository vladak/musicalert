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


def load_mqtt_config(
    config: Dict,
) -> Tuple[Optional[str], Optional[int], Optional[str]]:
    """
    Load MQTT broker, port and topic from configuration.
    :param config: dictionary representing loaded configuration file
    :return: tuple of broker address, broker port, topic
    """

    logger = logging.getLogger()

    broker = None
    port = None
    topic = None

    section_name = "mqtt"
    if section_name in config.keys():
        broker_config = config[section_name].get("broker")
        if broker_config:
            logger.debug(f"Using broker address from config: {broker_config}")
            broker = broker_config

        port_config = config[section_name].get("port")
        if port_config:
            port = int(port_config)
            if port < 0 or port > 65535:
                raise ValueError(f"invalid port number: {port}")
            logger.debug(f"Using broker port from config: {port_config}")

        topic_config = config[section_name].get("topic")
        if topic_config:
            logger.debug(f"Using topic from config: {topic_config}")
            topic = topic_config

    return broker, port, topic
