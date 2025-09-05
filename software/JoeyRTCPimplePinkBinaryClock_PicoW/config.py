# Pimple Pink Binary Clock Configuration

# WiFi Settings
WIFI_SSID = "YOUR_WIFI_NETWORK"
WIFI_PASSWORD = "YOUR_WIFI_PASSWORD"

# Hardware Configuration
NEOPIXEL_PIN = 2
DIMMER_PIN = 3
SWITCH_1_PIN = 18
SWITCH_2_PIN = 19
SWITCH_3_PIN = 20
SWITCH_4_PIN = 21
NUM_PIXELS = 10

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