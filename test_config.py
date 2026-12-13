"""
test config loading
"""

import tempfile

import pytest
import tomli

from config import ALERT_NAME, ALERT_VALUE, FILE_PATH, ConfigException
from musicalert import load_mp3_config


def test_config_load():
    """
    Test that config file loads successfully with expected content.
    """
    config = """
    [global]
    loglevel = "debug"

    [mp3match]
    alert1.file_path = "{TMP_FILE}"
    alert1.alert_name = "Foo"
    alert1.alert_value = "[a-z]Bar.*"
    """
    with tempfile.NamedTemporaryFile(prefix="Foo ", suffix=".mp3") as tmp:
        config = config.format(TMP_FILE=tmp.name)
        config = tomli.loads(config)
        mp3match = load_mp3_config(config, "test")
        assert len(dict(mp3match.items())) > 0
        for file_name in mp3match.keys():
            props = mp3match[file_name]
            assert isinstance(props, dict)
            assert props[FILE_PATH]
            assert props[ALERT_NAME]
            assert props[ALERT_VALUE]
            assert not props.get("nonexistent")


@pytest.mark.parametrize("prop_name", [FILE_PATH, ALERT_NAME])
def test_config_load_neg(prop_name):
    """
    Test that config file loading throws ConfigException on missing mandatory properties
    """
    config = """
    [global]
    loglevel = "debug"

    [mp3match]
    alert1.file_path = "{TMP_FILE}"
    alert1.alert_name = "Foo"
    alert1.alert_value = "[a-z]Bar.*"
    """

    config = "\n".join(
        line for line in config.splitlines() if not "." + prop_name in line
    )

    with tempfile.NamedTemporaryFile(prefix="Foo ", suffix=".mp3") as tmp:
        config = config.format(TMP_FILE=tmp.name)
        config = tomli.loads(config)
        with pytest.raises(ConfigException):
            load_mp3_config(config, "test")
