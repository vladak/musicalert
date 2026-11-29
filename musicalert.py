#!/usr/bin/env python3
"""

Receive alerts from Grafana and play a mp3 file if the alert
matches a condition.

"""

import argparse
import json
import logging
import os
import socket
import subprocess
import sys
import threading
from datetime import date, datetime, time
from pprint import pformat
from queue import Queue
from shutil import which
from subprocess import TimeoutExpired
from typing import Optional

import adafruit_minimqtt.adafruit_minimqtt as MQTT
import tomli

from config import ConfigException, load_hr_config, load_mp3_config
from grafana_alert import (
    GrafanaPayloadException,
    handle_grafana_payload,
)
from logutil import LogLevelAction, get_log_level
from mqtt import mqtt_setup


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


def play_mp3(play_queue: Queue, timeout=30, mpg123="mpg123"):
    """
    Worker to play files in the play_queue via mpg123.
    """

    logger = logging.getLogger()

    while True:
        path = play_queue.get()
        logger.debug(f"Working on '{path}'")

        if not os.path.exists(path):
            raise OSError(f"file '{path}' does not exist")

        logger.info(f"Playing '{path}'")
        with subprocess.Popen([mpg123, "-q", path]) as proc:
            try:
                _, _ = proc.communicate(timeout=timeout)
            except TimeoutExpired:
                proc.terminate()
                _, _ = proc.communicate()

        logger.debug(f"Finished '{path}'")
        play_queue.task_done()


def parse_args():
    """
    Parse command line arguments
    """

    parser = argparse.ArgumentParser(
        description="Play a mp3 when Grafana Alert is received via MQTT message",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "-b",
        "--broker",
        default="localhost",
        type=str,
        help="MQTT broker hostname/address",
    )
    parser.add_argument(
        "-p",
        "--port",
        default=1883,
        type=int,
        help="MQTT broker port",
    )
    parser.add_argument(
        "-l",
        "--loglevel",
        action=LogLevelAction,
        help='Set log level (e.g. "ERROR")',
        default=logging.INFO,
    )
    parser.add_argument(
        "--mpg123",
        help="Path to the mpg123 executable",
        default="mpg123",
    )
    parser.add_argument(
        "-t",
        "--timeout",
        help="Timeout in seconds to interrupt playing of one mp3",
        default=30,
    )
    parser.add_argument(
        "-T",
        "--topic",
        help="MQTT topic to subscribe to",
    )
    parser.add_argument(
        "--config",
        help="Configuration file with mapping from 'alertname' key value "
        "in the Grafana alert payload (exact match) to mp3 file."
        "These should be in the 'name2mp3' section.",
        default="alert.toml",
    )

    return parser.parse_args()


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


# pylint: disable=too-many-locals
def main():
    """
    command line run
    """
    args = parse_args()

    logging.basicConfig()
    logger = logging.getLogger()
    logger.setLevel(args.loglevel)

    if which(args.mpg123) is None:
        logger.error("Cannot find mpg123 executable")
        sys.exit(1)

    # To support relative paths.
    os.chdir(os.path.dirname(__file__))

    try:
        with open(args.config, "rb") as config_fp:
            config = tomli.load(config_fp)
    except OSError as exc:
        logger.error(f"Could not load '{args.config}': {exc}")
        sys.exit(1)

    # Log level from configuration overrides command line option.
    config_log_level_str = config["global"].get("loglevel")
    if config_log_level_str:
        config_log_level = get_log_level(config_log_level_str)
        if config_log_level:
            logger.setLevel(config_log_level)

    try:
        mp3match = load_mp3_config(config, args.config)
    except ConfigException as exc:
        logger.error(f"Failed to process config file: {exc}")
        sys.exit(1)

    start_hr, end_hr = load_hr_config(config)
    logger.debug(f"Using range: [{start_hr}, {end_hr}] hours")

    play_queue = Queue()

    threading.Thread(
        target=play_mp3, args=(play_queue, args.timeout, args.mpg123), daemon=True
    ).start()

    user_data = UserData(start_hr, end_hr, mp3match, play_queue)
    # The timeout has to be so low for the main loop to record button presses.
    socket_timeout = 0.01
    mqtt_client = mqtt_setup(
        socket,
        args.broker,
        args.port,
        user_data,
        logging.ERROR,
        socket_timeout,
        args.topic,
        on_message,
    )

    while True:
        try:
            mqtt_client.loop(1)
        except MQTT.MMQTTException:
            mqtt_client.reconnect()


if __name__ == "__main__":
    main()
