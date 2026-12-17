# 📡 Quick Config Update Guide
### For boards already running the Pimple Pink Binary Clock

This guide is for updating WiFi credentials and timezone settings on a board that already has the binary clock software installed and running.

---

## Quick Steps

### Method 1: Web Interface (Easiest)
1. **Find your clock's IP address:**
   - Check your router's admin panel for connected devices
   - Look for a device named "Pico W" or similar
   - Or use network scanner apps on your phone

2. **Open the web interface:**
   - Open a web browser
   - Go to `http://YOUR_CLOCK_IP_ADDRESS`
   - You should see the Pimple Pink Binary Clock control panel

3. **Update timezone:**
   - Click the **"Sync Time"** button to auto-detect your timezone
   - Or manually adjust time using **"+1 Hour"** and **"+1 Minute"** buttons

### Method 2: File Upload (For WiFi Changes)
If you need to change WiFi credentials, you'll need to upload a new config file:

1. **Connect Pico W to computer via USB**

2. **Edit the config file:**
   ```bash
   # Open config.py in any text editor
   nano config.py
   # or
   code config.py
   ```

3. **Update WiFi settings:**
   ```python
   # WiFi Settings
   WIFI_SSID = "YourNewWiFiName"
   WIFI_PASSWORD = "YourNewPassword"
   
   # Time Settings (optional)
   TIMEZONE_OFFSET = -5  # Hours from UTC (PST = -8, EST = -5, GMT = 0)
   ```

4. **Upload the updated config:**
   ```bash
   make upload
   ```

5. **Reset the board:**
   ```bash
   make reset
   ```

---

## Timezone Reference

Common timezone offsets from UTC:

| Location | Offset | Example Cities |
|----------|--------|----------------|
| **Pacific Time (PST/PDT)** | -8/-7 | Los Angeles, San Francisco, Seattle |
| **Mountain Time (MST/MDT)** | -7/-6 | Denver, Phoenix, Salt Lake City |
| **Central Time (CST/CDT)** | -6/-5 | Chicago, Dallas, New Orleans |
| **Eastern Time (EST/EDT)** | -5/-4 | New York, Miami, Boston |
| **GMT/UTC** | 0 | London, Dublin |
| **Central Europe** | +1 | Paris, Berlin, Rome |
| **Eastern Europe** | +2 | Helsinki, Athens |
| **Japan/Korea** | +9 | Tokyo, Seoul |
| **Australia East** | +10/+11 | Sydney, Melbourne |

**Note:** The clock will automatically detect and adjust for Daylight Saving Time when you use the "Sync Time" button.

---

## 🔧 Troubleshooting

### Clock won't connect to new WiFi:
1. **Double-check credentials** in `config.py`
2. **Ensure 2.4GHz network** (Pico W doesn't support 5GHz)
3. **Check signal strength** - move closer to router
4. **Restart the clock** after config changes

### Time is wrong:
1. **Use web interface "Sync Time"** button (auto-detects timezone)
2. **Manually set timezone** in `config.py` if auto-detection fails
3. **Check internet connection** (needed for NTP time sync)

### Can't find IP address:
1. **Check router admin panel** (usually `192.168.1.1` or `192.168.0.1`)
2. **Use network scanner app** on your phone
3. **Connect via USB and run:**
   ```bash
   make ip
   ```

### Web interface won't load:
1. **Verify IP address** is correct
2. **Try different browser** or clear cache
3. **Check if clock is connected to WiFi** (onboard LED should be solid on)
4. **Restart the clock** and wait 30 seconds

---

## Quick Commands

If you have the development environment set up:

```bash
# Get current IP address
make ip

# Reset the clock
make reset

# Upload new config only
make upload
```

---

## Success Indicators

**WiFi Connected:** Onboard LED is solid ON
**Web Server Running:** Can access `http://IP_ADDRESS` in browser
**Time Synced:** Clock shows correct time in binary format
**All Good:** Pink LEDs displaying current time in binary

---

**Need help?** The clock has built-in diagnostics at `http://IP_ADDRESS/debug`




