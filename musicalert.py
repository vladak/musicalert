#!/usr/bin/env python3
"""

Receive alerts from Grafana and play a mp3 file if the alert
matches a condition.

"""

import argparse
import logging
import os
import socket
import subprocess
import sys
import threading
from queue import Queue
from shutil import which
from subprocess import TimeoutExpired

import adafruit_minimqtt.adafruit_minimqtt as MQTT
import tomli

from config import (
    ConfigException,
    load_hr_config,
    load_log_level,
    load_mp3_config,
    load_mqtt_config,
)
from handling import UserData, on_message
from logutil import get_log_level
from mqtt import mqtt_setup
from queue_wrap import QueueWrapper


# pylint: disable=too-few-public-methods
class LogLevelAction(argparse.Action):
    """
    This class is supposed to be used as action for argparse.
    The action is handled by trying to find the option argument as attribute
    in the logging module. On success, its numeric value is stored in the
    namespace, otherwise ValueError exception is thrown.
    """

    def __init__(self, option_strings, dest, nargs=None, **kwargs):
        if nargs is not None:
            raise ValueError("nargs not allowed")
        super().__init__(option_strings, dest, **kwargs)

    def __call__(self, parser, namespace, values, option_string=None):
        val = get_log_level(values)
        if val:
            setattr(namespace, self.dest, val)
        else:
            raise ValueError(f"invalid log level '{values}'")


def play_mp3(play_queue: Queue, mpg123: str = "mpg123"):
    """
    Worker to play files in the play_queue via mpg123.
    """

    logger = logging.getLogger("")

    while True:
        path, timeout = play_queue.get()
        logger.debug(f"Working on '{path}'")

        if not os.path.exists(path):
            raise OSError(f"file '{path}' does not exist")

        duration_str = ""
        if timeout is not None:
            duration_str = f" for {timeout} seconds"
        logger.info(f"Playing '{path}{duration_str}'")
        with subprocess.Popen([mpg123, "-q", path]) as proc:
            try:
                _, _ = proc.communicate(timeout=timeout)
            except TimeoutExpired:
                proc.terminate()
                _, _ = proc.communicate()

        logger.debug(f"Finished '{path}'")
        play_queue.task_done()


def add_queue(queue, item):
    """
    add item to the queue
    """
    queue.put(item)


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
        default="grafana/alerts",
    )
    parser.add_argument(
        "--config",
        help="Configuration file with mapping from 'alertname' key value "
        "in the Grafana alert payload (exact match) to mp3 file."
        "These should be in the 'name2mp3' section.",
        default="alert.toml",
    )

    return parser.parse_args()


# pylint: disable=too-many-locals
def main():
    """
    command line run
    """
    args = parse_args()

    logging.basicConfig()
    logger = logging.getLogger("")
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
    log_level = load_log_level(config)
    if log_level is not None:
        logger.setLevel(log_level)

    try:
        mp3match = load_mp3_config(config, args.config)
    except ConfigException as exc:
        logger.error(f"Failed to process config file: {exc}")
        sys.exit(1)

    start_hr, end_hr = load_hr_config(config)
    if start_hr is not None and end_hr is not None:
        logger.debug(f"Using range: [{start_hr}, {end_hr}] hours")

    broker = args.broker
    port = args.port
    topic = args.topic
    broker_config, port_config, topic_config, _ = load_mqtt_config(config)
    # Configuration values override command line arguments.
    if broker_config is not None:
        broker = broker_config
    if port_config is not None:
        port = port_config
    if topic_config is not None:
        topic = topic_config
    logger.info(f"Using MQTT broker {broker}:{port} with topic '{topic}'")

    play_queue = Queue()

    threading.Thread(
        target=play_mp3, args=(play_queue, args.mpg123), daemon=True
    ).start()

    user_data = UserData(
        start_hr, end_hr, mp3match, QueueWrapper(play_queue, add_queue)
    )
    # The timeout has to be so low for the main loop to record button presses.
    socket_timeout = 0.01
    mqtt_client = mqtt_setup(
        socket,
        broker,
        port,
        user_data,
        logging.ERROR,
        socket_timeout,
        topic,
        on_message,
    )

    while True:
        try:
            mqtt_client.loop(1)
        except MQTT.MMQTTException:
            mqtt_client.reconnect()


if __name__ == "__main__":
    main()
