"""
Test musicalert.py
"""

import datetime
import json
import tempfile
from queue import Queue

import pytest
import tomli

from grafana_alert import (
    GrafanaPayloadException,
    handle_grafana_payload,
)
from handling import do_not_disturb
from musicalert import load_mp3_config
from queue_wrap import QueueWrapper


def add_queue(queue, item):
    """
    add item to the queue
    """
    queue.put(item)


def test_payload_no_alert_name_match():
    """
    Payload with not matching 'alertname' should not play the song.
    """
    alert_name = "foo"
    payload = {
        "alerts": [{"labels": {"alertname": alert_name}, "status": "firing"}],
        "status": "firing",
    }
    assert not handle_grafana_payload(
        payload, {"foo.mp3": alert_name + "bar"}, QueueWrapper(Queue(), add_queue)
    )


def test_payload_no_state_match():
    """
    Payload with 'state' not 'firing' should not play the song.
    """
    alert_name = "foo"
    payload = {
        "alerts": [{"labels": {"alertname": alert_name}, "status": "resolved"}],
        "status": "firing",
    }
    assert not handle_grafana_payload(
        payload, {"foo.mp3": alert_name}, QueueWrapper(Queue(), add_queue)
    )


def test_payload_lower_case():
    """
    Simple test for case insensitive alertname matching.
    """
    alert_name = "foo"
    payload = {
        "alerts": [{"labels": {"alertname": alert_name.upper()}, "status": "firing"}],
        "status": "firing",
    }
    assert not handle_grafana_payload(
        payload, {"foo.mp3": alert_name}, QueueWrapper(Queue(), add_queue)
    )


def test_payload_will_play_alert_name():
    """
    Simple test for file successfully enqueued based on alert name.
    """
    alert_name = "foo"
    payload = {
        "alerts": [{"labels": {"alertname": alert_name}, "status": "firing"}],
        "status": "firing",
    }
    play_queue = Queue()
    file_mp3 = "foo.mp3"
    assert handle_grafana_payload(
        payload, {file_mp3: alert_name}, QueueWrapper(play_queue, add_queue)
    )
    assert play_queue.get() == file_mp3


def test_payload_will_play_value():
    """
    Simple test for file successfully enqueued based on both alert name and payload value.
    """
    alert_name = "foo"
    payload = {
        "alerts": [
            {
                "labels": {"alertname": alert_name},
                "status": "firing",
                "valueString": "bar",
            }
        ],
        "status": "firing",
    }
    play_queue = Queue()
    file_mp3 = "foo.mp3"
    assert handle_grafana_payload(
        payload, {file_mp3: [alert_name, "bar"]}, QueueWrapper(play_queue, add_queue)
    )
    assert play_queue.get() == file_mp3


def test_payload_will_play_value_regexp():
    """
    Simple test for file successfully enqueued based on both alert name and payload value.
    """
    alert_name = "foo"
    payload = {
        "alerts": [
            {
                "labels": {"alertname": alert_name},
                "status": "firing",
                "valueString": "one bar two",
            }
        ],
        "status": "firing",
    }
    play_queue = Queue()
    file_mp3 = "foo.mp3"
    assert handle_grafana_payload(
        payload,
        {file_mp3: [alert_name, ".*bar.*"]},
        QueueWrapper(play_queue, add_queue),
    )
    assert play_queue.get() == file_mp3


def test_payload_will_play_value_negative():
    """
    Simple test for file successfully enqueued based on both alert name and payload value.
    """
    alert_name = "foo"
    payload = {
        "alerts": [
            {
                "labels": {"alertname": alert_name},
                "status": "firing",
                "valueString": "huh",
            }
        ],
        "status": "firing",
    }
    play_queue = Queue()
    file_mp3 = "foo.mp3"
    assert not handle_grafana_payload(
        payload, {file_mp3: [alert_name, "bar"]}, QueueWrapper(play_queue, add_queue)
    )
    assert play_queue.empty()


def test_payload_with_exception():
    """
    Improperly formed payload should cause GrafanaPayloadException.
    """
    payload = {"foo": "bar"}
    with pytest.raises(GrafanaPayloadException):
        handle_grafana_payload(
            payload, {"foo.mp3": "alert_name"}, QueueWrapper(Queue(), add_queue)
        )


def test_grafana_payload():
    """
    This is simple smoke test whether handle_grafana_payload() can actually
    digest sample Grafana alerting payload.
    """
    with open("alerting_payload.json", "r", encoding="utf-8") as file_obj:
        data = file_obj.read()
        payload = json.loads(data)

    handle_grafana_payload(
        payload, {"foo.mp3": "alert_name"}, QueueWrapper(Queue(), add_queue)
    )


def test_time_check():
    """
    Test the "do not disturb" mechanism.
    """

    start_hr = 9
    end_hr = 22

    # positive test 1
    now = datetime.datetime(year=2023, month=8, day=25, hour=16, minute=44)
    assert not do_not_disturb(now, start_hr, end_hr)

    # positive test 2
    now = datetime.datetime(year=2023, month=8, day=25, hour=9, minute=1)
    assert not do_not_disturb(now, start_hr, end_hr)

    # negative test 1
    now = datetime.datetime(year=2023, month=8, day=25, hour=22, minute=5)
    assert do_not_disturb(now, start_hr, end_hr)

    # negative test 2
    now = datetime.datetime(year=2023, month=8, day=25, hour=8, minute=44)
    assert do_not_disturb(now, start_hr, end_hr)

    # negative test 3
    assert not do_not_disturb(now, None, None)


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
