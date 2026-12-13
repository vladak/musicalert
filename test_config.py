"""
test config loading
"""

import tempfile

import tomli

from musicalert import load_mp3_config


def test_config_load():
    """
    Test that config file loads successfully with expected content.
    """
    config = """
    [global]
    loglevel = "debug"

    [mp3match]
    "{TMP_FILE}" = ["Foo", "[a-z]Bar.*"]
    """
    with tempfile.NamedTemporaryFile(prefix="Foo ", suffix=".mp3") as tmp:
        config = config.format(TMP_FILE=tmp.name)
        config = tomli.loads(config)
        mp3match = load_mp3_config(config, "test")
        assert len(dict(mp3match.items())) > 0
