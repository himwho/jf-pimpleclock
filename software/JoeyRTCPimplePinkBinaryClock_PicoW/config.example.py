# Pimple Pink Binary Clock Configuration

# WiFi Settings
WIFI_SSID = "YourWiFiNetwork"   # 2.4 GHz only
WIFI_PASSWORD = "YourWiFiPassword"

# Hardware Configuration
NEOPIXEL_PIN = 2
DIMMER_PIN = 26          # brightness trimmer VR1 on GP26 (Dec 2026 board rev). Boards built before that
                         # wired VR1 to GP3, which is not analog: set None there unless VR1 is re-wired to GP26
SWITCH_1_PIN = 18
SWITCH_2_PIN = 19
SWITCH_3_PIN = 20
SWITCH_4_PIN = 21
NUM_PIXELS = 10

# DS3231 battery-backed RTC (U4) on I2C0
RTC_SDA_PIN = 4
RTC_SCL_PIN = 5

# Time Settings
TIMEZONE_OFFSET = -5  # Hours from UTC (PST = -8, EST = -5, GMT = 0)
NTP_SERVER = "pool.ntp.org"
UPDATE_INTERVAL = 3600  # Sync time every hour (seconds)

# Display Settings
DEFAULT_BRIGHTNESS = 100  # 10-100%
DEFAULT_MODE = "binary"  # "binary" or "rainbow"

# Colors (RGB values 0-255)
COLORS = {
    'off': (0, 0, 0),
    'on': (255, 20, 147),     # Deep pink (pimple pink)
    'dim': (50, 5, 30),       # Dim pink
    'accent': (0, 255, 25),   # Bright green accent
    'error': (255, 0, 0),     # Red for errors
    'warning': (255, 255, 0)  # Yellow for warnings
}

# Web Server Settings
WEB_PORT = 80
WEB_TIMEOUT = 30  # seconds

# Debug Settings
DEBUG = True
SERIAL_DEBUG = True 