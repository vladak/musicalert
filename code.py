"""
Receive alerts from Grafana and play a mp3 file if the alert
matches a condition.
"""

import collections
import time
import traceback

import adafruit_logging as logging
import adafruit_minimqtt.adafruit_minimqtt as MQTT

# pylint: disable=import-error
import audiobusio  # type: ignore

# pylint: disable=import-error
import audiomp3  # type: ignore
import board
import microcontroller

# pylint: disable=import-error
import socketpool  # type: ignore

# pylint: disable=import-error
import supervisor  # type: ignore
import toml
import wifi  # type: ignore

# pylint: disable=no-name-in-module
from microcontroller import watchdog  # type: ignore

# pylint: disable=import-error
from neopixel import NeoPixel  # type: ignore
from synthio import Synthesizer  # type: ignore
from watchdog import WatchDogMode, WatchDogTimeout  # type: ignore

from mqtt import mqtt_publish_robust, mqtt_setup
from mqtt_handler import MQTTHandler

try:
    from typing import Optional
except ImportError:
    pass

from config import (
    ConfigError,
    load_hr_config,
    load_log_level,
    load_mp3_config,
    load_mqtt_config,
    load_wifi_config,
)
from handling import UserData, on_message
from queue_wrap import QueueWrapper


def play_mp3(speaker, path: str) -> None:
    """
    Grab a path from the queue and start playing it.
    The caller has to check whether it is still playing before calling
    the function again.
    """
    logger = logging.getLogger("")

    logger.debug(f"Working on '{path}'")

    # This will not play with play when using context manager.
    # pylint: disable=consider-using-with
    mp3stream = audiomp3.MP3Decoder(open(path, "rb"))
    logger.info(f"Playing '{path}'")
    try:
        speaker.play(mp3stream)
    except RuntimeError as e:
        if "already playing" in str(e):
            pass


def add_queue(queue, item):
    """
    add item to the queue
    """
    queue.append(item)


def blink(pixel: NeoPixel) -> None:
    """
    Blink the Neo pixel bright red.
    """
    logger = logging.getLogger("")

    logger.debug("Blinking neopixel")
    pixel.fill((255, 0, 0))
    pixel.brightness = 1
    time.sleep(0.5)
    pixel.brightness = 0


def config_error(synth: Synthesizer, msg, exc: Optional[Exception] = None) -> None:
    """
    play a sound via synthio and raise ConfigError to perform soft reset
    """
    for _ in range(3):
        synth.press(65)
        time.sleep(0.5)
        synth.release(65)
        time.sleep(0.5)

    if exc:
        raise ConfigError(msg) from exc

    raise ConfigError(msg)


# pylint: disable=too-many-statements,too-many-locals,too-many-branches
def main():
    """
    main loop
    """
    logger = logging.getLogger("")
    logger.setLevel(logging.INFO)

    logger.info("Running")

    # for Adafruit I2S amplifier BFF
    speaker = audiobusio.I2SOut(
        # pylint: disable=no-member
        board.A2,
        board.A1,
        board.A0,
    )

    # Setup sounds early so that configuration errors make a sound.
    synth = Synthesizer(sample_rate=44100)
    synth.release_all()
    speaker.play(synth)

    config_path = "alert.toml"
    try:
        with open(config_path, "r", encoding="utf-8") as config_fp:
            config = toml.load(config_fp)
    except OSError as exc:
        config_error(synth, f"Could not load config from {config_path}", exc)

    log_level = load_log_level(config)
    if log_level is not None:
        logger.setLevel(log_level)

    ssid, password = load_wifi_config(config)
    if ssid is None or password is None:
        config_error(synth, "Missing Wi-Fi configuration")

    logger.info("Connecting to wifi")
    wifi.radio.connect(ssid, password, timeout=10)
    logger.info(f"Connected to {ssid}")
    logger.debug(f"IP: {wifi.radio.ipv4_address}")

    pool = socketpool.SocketPool(wifi.radio)  # pylint: disable=no-member

    try:
        mp3match = load_mp3_config(config, config_path)
    except ConfigError as exc:
        config_error(synth, "Failed to load mp3 config", exc)

    start_hr, end_hr = load_hr_config(config)
    if start_hr is not None and end_hr is not None:
        logger.debug(f"Using range: [{start_hr}, {end_hr}] hours")

    broker, port, topic, log_topic, beacon_topic = load_mqtt_config(config)
    if broker is None or port is None or topic is None:
        config_error(synth, "Missing MQTT config")
    logger.info(f"Using MQTT broker {broker}:{port} with topic '{topic}'")

    play_queue = collections.deque([], 42)

    user_data = UserData(
        start_hr, end_hr, mp3match, QueueWrapper(play_queue, add_queue)
    )
    # The timeout has to be so low for the main loop to be tight.
    socket_timeout = 0.01
    mqtt_client = mqtt_setup(
        pool,
        broker,
        port,
        user_data,
        logging.ERROR,
        socket_timeout,
        topic,
        on_message,
    )

    if log_topic is not None:
        # Log both to the console and via MQTT messages.
        # Up to now the logger was using the default (built-in) handler,
        # now it is necessary to add the Stream handler explicitly as
        # with a non-default handler set only the non-default handlers will be used.
        logger.addHandler(logging.StreamHandler())
        logger.addHandler(MQTTHandler(mqtt_client, log_topic))

    watchdog.timeout = 30
    watchdog.mode = WatchDogMode.RAISE

    pixel = NeoPixel(board.NEOPIXEL, 1)  # pylint: disable=no-member
    pixel.brightness = 0

    #
    # Now with the configuration loaded, stop playing the synth so that
    # the cycle below can play mp3 streams.
    #
    speaker.stop()

    logger.debug("Entering main loop")

    play_timeout = None
    play_time = None
    beacon_publish_time = 0
    beacon_publish_timeout = 60

    while True:
        watchdog.feed()

        if beacon_topic:
            now = time.monotonic()
            if now > beacon_publish_time + beacon_publish_timeout:
                logger.debug(f"Publishing a liveness beacon to {beacon_topic}")
                mqtt_publish_robust(mqtt_client, beacon_topic, "alive")
                beacon_publish_time = now

        try:
            mqtt_client.loop(0.1)
        except MQTT.MMQTTException:
            mqtt_client.reconnect()

        if speaker.playing:
            if play_timeout and time.monotonic() > play_time + play_timeout:
                logger.info(f"Stopping playing after {play_timeout} seconds")
                speaker.stop()
            else:
                # Blink the neopixel while the sound keeps playing.
                # This is synchronous, so it assumes that the blink() does not
                # take too long (seconds), otherwise the play timeout would be
                # pretty imprecise.
                blink(pixel)
                continue

        try:
            path, play_timeout = play_queue.popleft()
        except IndexError:
            continue

        # Got a path to handle.
        blink(pixel)
        play_mp3(speaker, path)
        play_time = time.monotonic()


def hard_reset(exception):
    """
    Sometimes soft reset is not enough. Perform hard reset.
    """
    watchdog.mode = None
    print(f"Got exception: {exception}")
    reset_time = 15
    print(f"Performing hard reset in {reset_time} seconds")
    time.sleep(reset_time)
    microcontroller.reset()  # pylint: disable=no-member


try:
    main()
except ConnectionError as e:
    # When this happens, it usually means that the microcontroller's wifi/networking is botched.
    # The only way to recover is to perform hard reset.
    hard_reset(e)
except MemoryError as e:
    # This is usually the case of delayed exception from the 'import wifi' statement,
    # possibly caused by a bug (resource leak) in CircuitPython that manifests
    # after a sequence of ConnectionError exceptions thrown from withing the wifi module.
    # Should not happen given the above 'except ConnectionError',
    # however adding that here just in case.
    hard_reset(e)
except WatchDogTimeout as e:
    hard_reset(e)
except Exception as e:  # pylint: disable=broad-except
    # This assumes that such exceptions are quite rare.
    # Otherwise, this would drain the battery quickly by restarting
    # over and over in a quick succession.
    watchdog.mode = None
    print("Code stopped by unhandled exception:")
    print(traceback.format_exception(None, e, e.__traceback__))
    print("Performing code reload")
    supervisor.reload()
