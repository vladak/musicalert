"""
alert handling
"""

import json

from grafana_alert import (
    GrafanaPayloadException,
    handle_grafana_payload,
)

JDE = None
try:
    from json import JSONDecodeError as JDE  # type: ignore
except ImportError:
    pass
GOT_PFORMAT = False  # pylint: disable=invalid-name
try:
    from pprint import pformat

    GOT_PFORMAT = True  # pylint: disable=invalid-name
except ImportError:
    pass
try:
    import logging
except ImportError:
    import adafruit_logging as logging  # type: ignore
try:
    from datetime import date, datetime, time
except ImportError:
    from adafruit_datetime import date, datetime, time  # type: ignore
try:
    from typing import Optional
except ImportError:
    pass


# pylint: disable=too-few-public-methods
class UserData:
    """
    wrapper of MQTT handler data
    """

    def __init__(self, start_hr, end_hr, mp3match, queue_wrapper):
        self.start_hr = start_hr
        self.end_hr = end_hr
        self.mp3match = mp3match
        self.queue_wrapper = queue_wrapper


def do_not_disturb(now, start_hr: Optional[int], end_hr: Optional[int]):
    """
    :param now: datetime instance of current time
    :return: whether alerting should be performed, w.r.t. time allowed
    """
    logger = logging.getLogger("")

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
    logger = logging.getLogger("")

    user_data = mqtt.user_data

    now = datetime.now()
    if do_not_disturb(now, user_data.start_hr, user_data.end_hr):
        logger.info(
            f"Request received outside of open time window "
            f"({user_data.start_hr}, {user_data.end_hr}), ignoring"
        )
        return

    try:
        logger.debug(f"Got message: {msg}")
        payload = json.loads(msg)
        if GOT_PFORMAT:
            logger.debug(f"got payload: {pformat(payload)}")
    except Exception as exc:
        if isinstance(exc, ValueError) or JDE is not None and isinstance(exc, JDE):
            logger.error(f"failed to parse JSON from payload data: {msg}: {exc}")
            return

        raise

    try:
        handle_grafana_payload(
            payload,
            user_data.mp3match,
            user_data.queue_wrapper,
        )
    except GrafanaPayloadException as e:
        logger.error(e)
        return
