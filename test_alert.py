"""
test alert handling
"""

import datetime
import json
from queue import Queue

import pytest

from config import ALERT_NAME, ALERT_VALUE, FILE_PATH, LOOP_COUNT, TIMEOUT
from grafana_alert import (
    GrafanaPayloadException,
    handle_grafana_payload,
)
from handling import do_not_disturb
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
        payload,
        {"alert1": {FILE_PATH: "foo.mp3", ALERT_NAME: alert_name + "bar"}},
        QueueWrapper(Queue(), add_queue),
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
        payload,
        {"alert1": {FILE_PATH: "foo.mp3", ALERT_NAME: alert_name}},
        QueueWrapper(Queue(), add_queue),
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
        payload,
        {"alert1": {FILE_PATH: "foo.mp3", ALERT_NAME: alert_name}},
        QueueWrapper(Queue(), add_queue),
    )


def test_payload_multiple_alerts():
    """
    Test multiple alerts delivered in single payload.
    """
    alert1_name = "foo"
    alert2_name = "bar"
    payload = {
        "alerts": [
            {"labels": {"alertname": alert1_name}, "status": "firing"},
            {"labels": {"alertname": alert2_name}, "status": "firing"},
        ],
        "status": "firing",
    }
    play_queue = Queue()
    file1_mp3 = "foo.mp3"
    file2_mp3 = "foo.mp3"
    assert handle_grafana_payload(
        payload,
        {
            "alert1": {FILE_PATH: file1_mp3, ALERT_NAME: alert1_name},
            "alert2": {FILE_PATH: file2_mp3, ALERT_NAME: alert2_name},
        },
        QueueWrapper(play_queue, add_queue),
    )
    file1, _ = play_queue.get(timeout=1)
    file2, _ = play_queue.get(timeout=1)
    assert set([file1, file2]) == set([file1_mp3, file2_mp3])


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
        payload,
        {"alert1": {FILE_PATH: file_mp3, ALERT_NAME: alert_name}},
        QueueWrapper(play_queue, add_queue),
    )
    assert play_queue.get(timeout=1) == (file_mp3, None)


def test_payload_will_play_loop_count():
    """
    Simple test for file successfully enqueued based on alert name with loop count.
    """
    alert_name = "foo"
    payload = {
        "alerts": [{"labels": {"alertname": alert_name}, "status": "firing"}],
        "status": "firing",
    }
    play_queue = Queue()
    file_mp3 = "foo.mp3"
    loop_count = 3
    assert handle_grafana_payload(
        payload,
        {
            "alert1": {
                FILE_PATH: file_mp3,
                ALERT_NAME: alert_name,
                LOOP_COUNT: loop_count,
            }
        },
        QueueWrapper(play_queue, add_queue),
    )
    for _ in range(loop_count):
        assert play_queue.get(timeout=1) == (file_mp3, None)


def test_payload_will_play_timeout():
    """
    Simple test for file successfully enqueued based on alert name with timeout.
    """
    alert_name = "foo"
    payload = {
        "alerts": [{"labels": {"alertname": alert_name}, "status": "firing"}],
        "status": "firing",
    }
    play_queue = Queue()
    file_mp3 = "foo.mp3"
    timeout = 42
    assert handle_grafana_payload(
        payload,
        {"alert1": {FILE_PATH: file_mp3, ALERT_NAME: alert_name, TIMEOUT: timeout}},
        QueueWrapper(play_queue, add_queue),
    )
    assert play_queue.get(timeout=1) == (file_mp3, timeout)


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
        payload,
        {"alert1": {FILE_PATH: file_mp3, ALERT_NAME: alert_name, ALERT_VALUE: "bar"}},
        QueueWrapper(play_queue, add_queue),
    )
    assert play_queue.get(timeout=1) == (file_mp3, None)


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
        {
            "alert1": {
                FILE_PATH: file_mp3,
                ALERT_NAME: alert_name,
                ALERT_VALUE: ".*bar.*",
            }
        },
        QueueWrapper(play_queue, add_queue),
    )
    assert play_queue.get(timeout=1) == (file_mp3, None)


def test_payload_will_play_value_negative():
    """
    No match on alert name should result in empty queue.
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
        payload,
        {"alert1": {FILE_PATH: file_mp3, ALERT_NAME: alert_name, ALERT_VALUE: "bar"}},
        QueueWrapper(play_queue, add_queue),
    )
    assert play_queue.empty()


def test_payload_with_exception():
    """
    Improperly formed payload should cause GrafanaPayloadException.
    """
    payload = {"foo": "bar"}
    with pytest.raises(GrafanaPayloadException):
        handle_grafana_payload(
            payload,
            {"alert1": {FILE_PATH: "foo.mp3", ALERT_NAME: "alert_name"}},
            QueueWrapper(Queue(), add_queue),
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
        payload,
        {"alert1": {FILE_PATH: "foo.mp3", ALERT_NAME: "alert_name"}},
        QueueWrapper(Queue(), add_queue),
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
