"""
alert handling
"""

import json
import logging
from datetime import date, datetime, time
from pprint import pformat
from typing import Optional

from grafana_alert import (
    GrafanaPayloadException,
    handle_grafana_payload,
)


# pylint: disable=too-few-public-methods
class UserData:
    """
    wrapper of MQTT handler data
    """

    def __init__(self, start_hr, end_hr, mp3match, play_queue):
        self.start_hr = start_hr
        self.end_hr = end_hr
        self.mp3match = mp3match
        self.play_queue = play_queue


def do_not_disturb(now, start_hr: Optional[int], end_hr: Optional[int]):
    """
    :param now: datetime instance of current time
    :return: whether alerting should be performed, w.r.t. time allowed
    """
    logger = logging.getLogger()

    if start_hr is None or end_hr is None:
        return False

    date_today = date(now.year, now.month, now.day)
    start_time = datetime.combine(date_today, time(hour=start_hr))
    end_time = datetime.combine(date_today, time(hour=end_hr))

    if now < start_time or now > end_time:
        logger.debug("do not disturb is in effect")
        return True

    return False


# pylint: disable=unused-argument
def on_message(mqtt, topic: str, msg) -> None:
    """
    Parse JSON message, enqueue mp3 if there is a match.
    """
    logger = logging.getLogger()

    user_data = mqtt.user_data

    now = datetime.now()
    if do_not_disturb(now, user_data.start_hr, user_data.end_hr):
        logger.info(
            f"Request received outside of open time window "
            f"({user_data.start_hr}, {user_data.end_hr}), ignoring"
        )
        return

    data_utf8 = msg.decode("utf-8")
    try:
        payload = json.loads(data_utf8)
        logger.debug(f"got payload: {pformat(payload)}")
    except json.JSONDecodeError as exc:
        logger.error(f"failed to parse JSON from payload data: {data_utf8}: {exc}")
        return

    try:
        handle_grafana_payload(
            payload,
            user_data.mp3match,
            user_data.play_queue,
        )
    except GrafanaPayloadException as e:
        logger.error(e)
        return
