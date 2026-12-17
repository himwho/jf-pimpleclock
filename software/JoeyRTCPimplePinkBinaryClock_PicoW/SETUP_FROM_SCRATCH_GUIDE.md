# 🚀 Complete Setup Guide - From Scratch
### Setting up your Pimple Pink Binary Clock after cloning this repo

This guide will walk you through setting up a brand new Raspberry Pi Pico W with the binary clock software from a fresh clone of this repository.

---

## 📋 What You'll Need

### Hardware:
- **Raspberry Pi Pico W** (the wireless version!)
- **10 NeoPixel LEDs (WS2812B)** - arranged however you like
- **USB cable** (USB-A to micro-USB)
- **Breadboard or PCB** for connections
- **Jumper wires**
- **Computer** (Mac, Linux, or Windows)

### Software Prerequisites:
- **Python 3.7+** installed on your computer
- **Git** (to clone the repository)
- **Text editor** (VS Code, nano, vim, etc.)

---

## 🛠️ Step-by-Step Setup

### Step 1: Clone and Prepare
```bash
# Clone the repository
git clone [YOUR_REPO_URL]
cd JoeyRTCPimplePinkBinaryClock_PicoW

# Install Python dependencies
make deps
```

### Step 2: Hardware Wiring
Connect your NeoPixel strip to the Pico W:

```
Pico W Pin 2 (GPIO2)   → NeoPixel Data In
Pico W 3V3 (Pin 36)    → NeoPixel VCC  
Pico W GND (Pin 38)    → NeoPixel GND
```

**Important:** Double-check your wiring! Wrong connections can damage components.

### Step 3: Configure Your Settings
Edit the configuration file with your WiFi and preferences:

```bash
# Open config editor
make config

# Or manually edit:
nano config.py
```

**Update these essential settings:**
```python
# WiFi Settings - CHANGE THESE!
WIFI_SSID = "YourWiFiNetworkName"
WIFI_PASSWORD = "YourWiFiPassword"

# Time Settings
TIMEZONE_OFFSET = -5  # Your timezone (PST = -8, EST = -5, GMT = 0)

# Hardware Configuration (verify these match your setup)
NEOPIXEL_PIN = 2      # GPIO pin connected to NeoPixel data
NUM_PIXELS = 10       # Number of LEDs in your strip

# Display Settings
DEFAULT_BRIGHTNESS = 50   # 10-100% (start lower for testing)
DEFAULT_MODE = "binary"   # "binary" or "rainbow"
```

### Step 4: Flash MicroPython and Install Software
This is the big step! The Makefile will handle everything:

```bash
# Complete installation (this does everything!)
make install
```

**What this does:**
1. **Downloads MicroPython firmware** (if needed)
2. **Prompts you to put Pico W in bootloader mode**
3. **Flashes MicroPython firmware**
4. **Waits for device to reboot**
5. **Uploads all Python files**
6. **Installs required MicroPython packages**

### Step 5: Put Pico W in Bootloader Mode
When prompted during `make install`:

1. **Hold down the BOOTSEL button** on your Pico W
2. **Connect the USB cable** to your computer (while holding BOOTSEL)
3. **Release the BOOTSEL button**
4. **Press Enter** when the installer prompts you

The Pico W should appear as a USB drive named "RPI-RP2".

### Step 6: Wait and Monitor
After installation completes:

```bash
# Monitor the startup process
make monitor
```

**Look for these success messages:**
```
WiFi connected! IP: 192.168.1.XXX
Time synced: 14:35:42 (UTC-5)
Web server running at http://192.168.1.XXX
Starting binary clock display...
```

### Step 7: Test Your Clock!
1. **Note the IP address** from the monitor output
2. **Open a web browser**
3. **Go to `http://IP_ADDRESS`** (replace with actual IP)
4. **You should see the Pimple Pink Binary Clock control panel!**

---

## 🎯 Verification Checklist

### ✅ Hardware Check:
- [ ] Pico W powers on (onboard LED lights up)
- [ ] NeoPixels are connected correctly
- [ ] USB cable provides stable connection

### ✅ Software Check:
- [ ] MicroPython firmware flashed successfully
- [ ] All Python files uploaded without errors
- [ ] Required packages installed (urequests, ntptime, etc.)

### ✅ Network Check:
- [ ] WiFi credentials are correct in `config.py`
- [ ] Using 2.4GHz network (Pico W doesn't support 5GHz)
- [ ] Pico W gets IP address from router
- [ ] Web interface loads in browser

### ✅ Clock Check:
- [ ] LEDs display binary time pattern
- [ ] Time is correct for your timezone
- [ ] Web interface controls work (mode switching, brightness)
- [ ] Time syncs automatically via NTP

---

## 🔧 Troubleshooting Common Issues

### "Device not found" during upload:
```bash
# Check available devices
make list-devices

# Try auto-detection
make detect-device

# Manual override if needed
make upload DEVICE_PORT=/dev/tty.usbmodem1234
```

### WiFi won't connect:
1. **Verify credentials** in `config.py` (case-sensitive!)
2. **Check network type** - must be 2.4GHz, not 5GHz
3. **Test signal strength** - move closer to router
4. **Check router settings** - ensure client isolation is disabled

### NeoPixels don't light up:
1. **Check wiring** - Data, VCC, and GND connections
2. **Verify pin number** - `NEOPIXEL_PIN = 2` in `config.py`
3. **Test power** - NeoPixels need 3.3V or 5V
4. **Check LED count** - `NUM_PIXELS = 10` should match your strip

### Time is wrong:
1. **Set correct timezone** in `config.py`
2. **Use web interface** "Sync Time" button
3. **Check internet connection** (needed for NTP)
4. **Verify router allows NTP traffic** (port 123)

### Web interface won't load:
1. **Get current IP:** `make ip`
2. **Check firewall** settings on your computer
3. **Try different browser** or incognito mode
4. **Verify Pico W is on same network** as your computer

---

## 🎨 Customization Options

### Change Colors:
Edit the `COLORS` dictionary in `config.py`:
```python
COLORS = {
    'off': (0, 0, 0),           # Black (off)
    'on': (255, 20, 147),       # Deep pink (default)
    'dim': (50, 5, 30),         # Dim pink
    'accent': (0, 255, 25),     # Bright green
    'error': (255, 0, 0),       # Red
    'warning': (255, 255, 0)    # Yellow
}
```

### Adjust Hardware Pins:
```python
NEOPIXEL_PIN = 2        # GPIO pin for NeoPixel data
DIMMER_PIN = 26         # Analog dimmer (VR1); must be GP26-28
SWITCH_1_PIN = 18       # Physical buttons (optional)
SWITCH_2_PIN = 19
SWITCH_3_PIN = 20  
SWITCH_4_PIN = 21
```

### Change Display Layout:
Modify `NUM_PIXELS` and the display logic in `main.py` for different LED arrangements.

---

## 🚀 Quick Commands Reference

```bash
# Development workflow
make help           # Show all available commands
make deps           # Install Python dependencies  
make install        # Complete setup (flash + upload + config)
make upload         # Upload Python files only
make monitor        # Watch serial output
make reset          # Restart the Pico W
make ip             # Get current IP address

# Testing
make test           # Test connectivity
make test-web       # Run web server test
make config         # Edit configuration

# Maintenance  
make clean          # Clean temporary files
make status         # Show project status
```

---

## 🎉 Success!

If everything worked, you should now have:

- ✅ **Binary clock displaying current time** in beautiful pink LEDs
- ✅ **Web interface** accessible from any device on your network  
- ✅ **Automatic time synchronization** via NTP
- ✅ **Multiple display modes** (binary, rainbow, LED test)
- ✅ **Remote control** via web browser

**Your clock is now ready to use!**

---

## 📚 Next Steps

- **Bookmark the web interface** on your phone for easy access
- **Experiment with different display modes** and brightness levels
- **Set up the physical buttons** for manual time adjustment (optional)
- **Create a custom enclosure** for your clock
- **Share your build** with the community!

---

## 🆘 Need Help?

- **Check the built-in diagnostics:** `http://IP_ADDRESS/debug`
- **Monitor real-time status:** `make monitor`  
- **Review the main README.md** for additional details
- **Check GitHub issues** for known problems and solutions

**Happy clock building!** 🕐✨




