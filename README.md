[![Python checks](https://github.com/vladak/musicalert/actions/workflows/python-checks.yml/badge.svg)](https://github.com/vladak/musicalert/actions/workflows/python-checks.yml)

# Music alert

Simple Python code to handle Grafana alert payloads and play mp3 based on the alert payload and configuration.

## Hardware

### CircuitPython based

Purpose | Name
---|---
speaker | [Adafruit I2S Amplifier BFF Add-On for QT Py](https://www.adafruit.com/product/5770)
microcontroller | [Adafruit QT Py ESP32-S2 WiFi Dev Board with STEMMA QT](https://www.adafruit.com/product/5325)

### Linux based

Purpose | Name
---|---
computer | Raspberry Pi
speaker | [Adafruit USB speaker](https://www.adafruit.com/product/3369)

## Configuration

Sample configuration file:
```
[global]
# allows to override the --loglevel command line option
loglevel = "debug"

# Optional section (for CircuitPython)
[wifi]
ssid = "example"
password = "changeme"

# Optional section. Overrides command line arguments.
[mqtt]
broker = "example.com"
port = 1883
topic = "foo/bar"
# optional - will publish log messages to MQTT topic
log_topic = "xxx/bar"
# optional - will publish a message to MQTT topic every minute
beacon_topic = "y/bar"

[mp3match]
# Rules to match mp3 files to play. The key is the file name,
# the value is either a string to exact match the alert name
# or a list to exact match the alert name and regexp match the
# 'valueString' value in the alert. This is handy to have different
# files matching the same alert name but different payload.
#
# All the files in this section have to readable.
alert1.file_path = "foo.mp3"
alert1.alert_name = "Foo foo"

alert2.file_path = "Bar.mp3"
alert2.alert_name = "Bar bar"
alert2.alert_value = ".*Bar.*"

# Will play the mp3 three times.
alert3.file_path = "x.mp3"
alert3.alert_name = "X y z"
alert3.loop_count = 3

# Will play the mp3 for 30 seconds max.
alert4.file_path = "x.mp3"
alert4.alert_name = "X y z"
alert4.timeout = 30

# Will play the mp3 four times, each for 42 seconds max.
alert5.file_path = "x.mp3"
alert5.alert_name = "X y z"
alert5.loop_count = 4
alert5.timeout = 42

# If present, mp3 files will not be played outside of this range.
[start_end]
start_hr = 10
end_hr = 20
```

Avoid inline table definitions for alert specifications because the [`toml` CircuitPython library does not support them](https://github.com/elpekenin/circuitpython_toml/issues/21).

If the value of the sound file is a string (like in the case of `foo.mp3` above), the match will be performed solely on alert name and has to be exact.
If the value is a list (like in the case of `bar.mp3` above), its first item will be exact matched to the alert name and the second item will be treated
as a regular expression matching on the alert value (both have to match).

## Setup

### CircuitPython

- clone the repository locally
- copy the files from the repository to the CircuitPython drive: `cp *.py /media/$LOGNAME/CIRCUITPY`
- create configuration in `/media/$LOGNAME/CIRCUITPY/alert.toml`
- copy mp3 files in the configuration to the drive
- install requirements using [circup](https://docs.circuitpython.org/projects/circup/en/latest/index.html): `circup install -r requirements.txt`

### Linux

This is specifically meant for Raspberry Pi running Raspbian.

The goal is to play a sound when Grafana produces an alert that matches certain criteria,
e.g. when the CO2 metric rises above given level (time to open a window).

- clone the repository to `/srv/musicalert/`.
- copy some MP3 files (with `.mp3` suffix) to `/srv/musicalert/` (on Linux)
- create configuration in `/srv/musicalert/alert.toml`
- connect the [USB speaker](https://www.adafruit.com/product/3369)
- create `/etc/modprobe.d/alsa.conf` with the following content to make sure the USB audio card does not change Alsa slots on reboot:
```
options snd slots=snd-bcm2835,vc4,vc4,snd-usb-audio
```
- reboot
- install pre-requisites:
```
  sudo apt-get install -y mpg123
```
- get the list of Alsa devices:
```
   aplay -l
```
  - the USB speaker should show up as:
```
card 3: UACDemoV10 [UACDemoV1.0], device 0: USB Audio [USB Audio]
  Subdevices: 1/1
  Subdevice #0: subdevice #0
```
- setup sound card in Alsa config (using the device index from `aplay -l`):
```
  sudo sed -i /usr/share/alsa/alsa.conf \
      -e 's/^defaults.ctl.card 0/defaults.ctl.card 3/' \
      -e 's/^defaults.pcm.card 0/defaults.pcm.card 3/'
```
- create Python virtual environment and install required Python packages:
```
  cd /srv/musicalert
  python3 -m venv venv
  . ./venv/bin/activate
  python3 -m pip install -r requirements.txt
```
- test the alert in Grafana (it should start playing the MP3 file)
  - run:
  ```
  cd /srv/musicalert
  . ./venv/bin/activate
  ./musicalert.py -l debug
  ```
  - go to Alerts -> Notification channels and hit 'Test'
  - a mp3 should be played
- install the service
```
  sudo cp /srv/musicalert/musicalert.service /etc/systemd/system/
  sudo systemctl enable musicalert
  sudo systemctl daemon-reload
  sudo systemctl start musicalert
  systemctl status musicalert
```

### Grafana setup

There has to be a MQTT notification contact that will send the alerts to the topic in the configuration.

Also, if using the liveness beacon, setup an alert rule to check the message is being sent regularly.
Obviously the notification for that has to be something other than MQTT.

## Links

- [MQTT notifications in Grafana](https://grafana.com/docs/grafana/latest/alerting/configure-notifications/manage-contact-points/integrations/configure-mqtt/#default-json-payload)
- great collection of various siren sounds: https://sounddino.com/en/effects/siren/
- [`audiomp3` module](https://docs.circuitpython.org/en/latest/shared-bindings/audiomp3/index.html)
- [`audioio` module](https://docs.circuitpython.org/en/latest/shared-bindings/audioio/index.html)
- [QtPy ESP32-S2 guide](https://learn.adafruit.com/adafruit-qt-py-esp32-s2)
- [Adafruit I2S Amplifier BFF guide](https://learn.adafruit.com/i2s-amplifier-bff/circuitpython)
- [Audio Synthesis with CircuitPython synthio](https://learn.adafruit.com/audio-synthesis-with-circuitpython-synthio/simple-synthio-examples?embeds=allow)
- [how to cut/break female headers to size](https://www.youtube.com/watch?v=qDG3VFSMSPQ)
  - basically pull the pin at the point of the break (+1 to the number of pins), then make a groove from both sides with craft knife, break and trim the excess with thin pliers

## Lessons learned

- [`audioio`](https://docs.circuitpython.org/en/latest/shared-bindings/audioio/index.html) is not available on some boards, including ESP32-S3. Better check such module before soldering.
  - ESP32-S2 has it
- for best sound effect the speaker has to be mounted in such a way that makes it resonate well, e.g. so that it is in contact with the enclosure
  - for the CircuitPython based version, I used 4 [nylon screws](https://www.adafruit.com/product/3299) to attach the amplifier+speaker to the top lid of the [QtPy snap fit case](https://learn.adafruit.com/qt-py-snap-fit-case)
- Even though `json.loads()` throws different set of exceptions on CPython and CircuitPython, they can all be handled by catching `ValueError`, due to the way how the exceptions are structured. More in [SO answer](https://stackoverflow.com/questions/80020598/best-way-to-handle-to-catch-exception-not-defined-in-all-environments/80020707#80020707).
  - [EAFP](https://docs.python.org/3/glossary.html#term-EAFP) vs. [LBYL](https://docs.python.org/3/glossary.html#term-LBYL)
- [Adafruit STEMMA Speaker - Plug and Play Audio Amplifier - JST PH 2mm](https://www.adafruit.com/product/3885) connected to QtPy's A0 pin tends to get quite noisy (emitting a screeching/scratching noises every couple of seconds) even though the code just spins in the loop. Whether this is due to the RTOS inner workings or power noise is unclear.
- using breadboard when soldering headers to the PCBs to keep the stuff straight is a nice idea, however assumes the pins are inserted into the right holes in the breadboard.
  - also, soldering the headers for the BFF while already attached to the QtPy pins makes it indeed "forever" as the plastic likely melted
