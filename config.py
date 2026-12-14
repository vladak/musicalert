"""
Configuration parsing and handling
"""

try:
    import logging
except ImportError:
    import adafruit_logging as logging  # type: ignore

try:
    from typing import Dict, Optional, Tuple
except ImportError:
    pass

from logutil import get_log_level

FILE_PATH = "file_path"
ALERT_NAME = "alert_name"
ALERT_VALUE = "alert_value"
LOOP_COUNT = "loop_count"
TIMEOUT = "timeout"


class ConfigError(Exception):
    """
    For passing information about configparser related errors.
    """


def load_log_level(config: Dict) -> Optional[int]:
    """
    :return log level or None
    """
    config_log_level = None

    global_config = config["global"]
    if global_config:
        config_log_level_str = global_config.get("loglevel")
        if config_log_level_str:
            config_log_level = get_log_level(config_log_level_str)

    return config_log_level


def load_wifi_config(config: Dict) -> Tuple[Optional[str], Optional[str]]:
    """
    Load Wi-Fi config
    :param config: dictionary representing loaded configuration file
    :return: tuple of SSID and password
    """

    logger = logging.getLogger("")

    ssid = None
    password = None

    section_name = "wifi"
    if section_name in config:
        logger.info("Got wifi section")
        ssid = config[section_name].get("ssid")
        password = config[section_name].get("password")

    return ssid, password


def load_mp3_config(config: Dict, config_file: str) -> Dict:
    """
    Load configuration file. Will exit the program on error.
    :return: dictionary with mp3 file mappings
    """

    logger = logging.getLogger("")

    mp3config_section_name = "mp3match"
    if mp3config_section_name not in config.keys():
        raise ConfigError(
            f"Config file {config_file} does not include "
            f"the {mp3config_section_name} section"
        )

    #
    # Check that all mp3 files in the configuration are readable.
    # Of course, this is TOCTOU.
    #
    mp3suffix = ".mp3"
    for name, props in config[mp3config_section_name].items():
        # Check all property names are valid.
        for prop_name in props.keys():
            if prop_name not in [
                FILE_PATH,
                ALERT_NAME,
                ALERT_VALUE,
                LOOP_COUNT,
                TIMEOUT,
            ]:
                raise ConfigError(
                    f"property {prop_name} for the {name} alert definition is not valid"
                )

        if props.get(ALERT_NAME) is None:
            raise ConfigError(
                f"{ALERT_NAME} is mandatory for the {name} alert definition"
            )

        file = props.get(FILE_PATH)
        if file is None:
            raise ConfigError(
                f"{FILE_PATH} is mandatory for the {name} alert definition"
            )
        logger.debug(f"Checking file '{file}'")

        if not file.endswith(mp3suffix):
            raise ConfigError(f"File '{file}' does not end with {mp3suffix}")

        try:
            with open(file, "r", encoding="utf-8"):
                pass
        except OSError as exc:
            raise ConfigError(f"File '{file}' cannot be opened for reading") from exc

    logger.debug(f"Alert mappings: {dict(config[mp3config_section_name].items())}")

    return config[mp3config_section_name]


def load_hr_config(config: Dict) -> Tuple[Optional[int], Optional[int]]:
    """
    Load start and end hour from configuration file or return None, None.
    :param config: dictionary representing loaded configuration file
    :return: tuple of start and end hour
    """

    logger = logging.getLogger("")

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
) -> Tuple[Optional[str], Optional[int], Optional[str], Optional[str], Optional[str]]:
    """
    Load MQTT broker, port and topic from configuration.
    :param config: dictionary representing loaded configuration file
    :return: tuple of broker address, broker port, topic, log_topic, beacon_topic
    """

    logger = logging.getLogger("")

    broker = None
    port = None
    topic = None
    log_topic = None
    beacon_topic = None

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

        log_topic_config = config[section_name].get("log_topic")
        if log_topic_config:
            logger.debug(f"Using log topic from config: {log_topic_config}")
            log_topic = log_topic_config

        beacon_topic_config = config[section_name].get("beacon_topic")
        if beacon_topic_config:
            logger.debug(f"Using beacon topic from config: {beacon_topic_config}")
            beacon_topic = beacon_topic_config

    return broker, port, topic, log_topic, beacon_topic
