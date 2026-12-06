"""
utility functions for parsing and handling Grafana alerts

This works for both Webhook and MQTT notifications.
"""

try:
    import logging
except ImportError:
    import adafruit_logging as logging   # type: ignore
import re

try:
    from typing import Dict
except ImportError:
    pass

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
    for file, params in mp3match.items():
        if isinstance(params, list):
            logger.debug(f"Will match '{params}' on alert name and value")
            alert_name_match = params[0]
            value_match = params[1]
        else:
            logger.debug(f"Will match '{params}' on alert name")
            alert_name_match = params
            value_match = None

        if alert_name_match == alert_name:
            if value_match is None:
                logger.debug(f"Will play '{file}' based on alert: {alert}")
                queue_wrapper.add(file)
                return True

            alert_value = alert.get("valueString")
            if alert_value and re.match(value_match, alert_value):
                logger.debug(f"Will play '{file}' based on alert: {alert}")
                queue_wrapper.add(file)
                return True

    logger.info(
        f"'alertname' value '{alert_name}' in the alert "
        f"not found in the mappings: {dict(mp3match.items())}"
    )
    return False
