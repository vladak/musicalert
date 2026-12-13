"""
utility functions for parsing and handling Grafana alerts

This works for both Webhook and MQTT notifications.
"""

try:
    import logging
except ImportError:
    import adafruit_logging as logging  # type: ignore

import re

try:
    from typing import Dict, Optional
except ImportError:
    pass

from config import ALERT_NAME, ALERT_VALUE, FILE_PATH, LOOP_COUNT, TIMEOUT
from queue_wrap import QueueWrapper


class GrafanaPayloadException(Exception):
    """
    Trivial class for passing exceptions from handle_grafana_payload().
    """


def handle_grafana_payload(
    payload: Dict, mp3match: Dict, queue_wrapper: QueueWrapper
) -> bool:
    """
    Alerting payload handling. Expects Grafana alert payload (JSON).
    :return True if at least one file was enqueued for playing, False otherwise.
    """

    if payload is None:
        raise GrafanaPayloadException("no payload, ignoring")

    logger = logging.getLogger("")
    logger.debug(f"Got payload: {payload}")

    status = payload.get("status")
    if status is None:
        raise GrafanaPayloadException(f"No status in the alert payload: {payload}")

    alerts = payload.get("alerts")
    if alerts is None:
        raise GrafanaPayloadException(f"No alerts in the alert payload: {payload}")

    queued = False
    for alert in alerts:
        if handle_grafana_alert(alert, mp3match, queue_wrapper):
            queued = True

    return queued


def add_file(
    queue_wrapper: QueueWrapper, file: str, count: Optional[int], timeout: Optional[int]
) -> None:
    """
    Add given file to the queue. If count is specified, it will add it
    multiple times, otherwise once.
    """
    if count is None:
        count = 1

    for _ in range(count):
        queue_wrapper.add((file, timeout))


def handle_grafana_alert(
    alert: Dict, mp3match: Dict, queue_wrapper: QueueWrapper
) -> bool:
    """
    Handle single Grafana alert.
    :return True if the file was enqueued for playing, False otherwise.
    """

    logger = logging.getLogger("")

    status = alert.get("status")
    if status is None:
        raise GrafanaPayloadException(f"No status in the alert payload: {alert}")

    if status != "firing":
        logger.debug(f'status not "firing" in the alert payload: {alert}')
        return False

    labels = alert.get("labels")
    if labels is None:
        raise GrafanaPayloadException(f"No 'labels' in alert: {alert}")

    alert_name = labels.get("alertname")
    if alert_name is None:
        raise GrafanaPayloadException(f"No 'alert_name' labels in alert: {alert}")

    # It should be possible to speed this up by constructing maps of alert name
    # to file and to value (if any), however for now this is good as not many entries
    # are expected in the configuration.
    for name, props in mp3match.items():
        logger.debug(f"Will match '{name}:'{props}' on alert name and value")
        file = props.get(FILE_PATH)
        alert_name_match = props.get(ALERT_NAME)
        value_match = props.get(ALERT_VALUE)
        count = props.get(LOOP_COUNT)
        timeout = props.get(TIMEOUT)

        if alert_name_match == alert_name:
            if value_match is None:
                logger.debug(f"Will play '{file}' based on alert: {alert}")
                add_file(queue_wrapper, file, count, timeout)
                return True

            alert_value = alert.get("valueString")
            if alert_value and re.match(value_match, alert_value):
                logger.debug(f"Will play '{file}' based on alert: {alert}")
                add_file(queue_wrapper, file, count, timeout)
                return True

    logger.info(
        f"'alertname' value '{alert_name}' in the alert "
        f"not found in the mappings: {dict(mp3match.items())}"
    )
    return False
