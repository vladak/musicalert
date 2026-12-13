"""
test config loading
"""

import tempfile

import tomli

from config import ALERT_NAME, ALERT_VALUE
from musicalert import load_mp3_config


def test_config_load():
    """
    Test that config file loads successfully with expected content.
    """
    config = """
    [global]
    loglevel = "debug"

    [mp3match]
    "{TMP_FILE}" = {{ alert_name = "Foo", alert_value = "[a-z]Bar.*" }}
    """
    with tempfile.NamedTemporaryFile(prefix="Foo ", suffix=".mp3") as tmp:
        config = config.format(TMP_FILE=tmp.name)
        config = tomli.loads(config)
        mp3match = load_mp3_config(config, "test")
        assert len(dict(mp3match.items())) > 0
        for file_name in mp3match.keys():
            props = mp3match[file_name]
            assert isinstance(props, dict)
            assert props[ALERT_NAME]
            assert props[ALERT_VALUE]
            assert not props.get("nonexistent")
