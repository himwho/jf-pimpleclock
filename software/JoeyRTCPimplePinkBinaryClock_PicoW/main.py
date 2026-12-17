"""
Pimple Pink Binary Clock - MicroPython Version
A binary clock with NeoPixel display and web interface
"""

import network
import socket
import time
from machine import ADC
import neopixel
from machine import Pin, RTC
import _thread
import gc

# Try to import ntptime, but make it optional
try:
    import ntptime
    NTP_AVAILABLE = True
except ImportError:
    print("ntptime module not available - time sync disabled")
    NTP_AVAILABLE = False

# Try to import urequests for timezone detection
try:
    import urequests
    TIMEZONE_API_AVAILABLE = True
except ImportError:
    print("urequests module not available - automatic timezone detection disabled")
    TIMEZONE_API_AVAILABLE = False

# Import configuration
from config import *

# Import LED test module
try:
    import led_test
    LED_TEST_AVAILABLE = True
    print("LED test module loaded")
except ImportError:
    print("LED test module not available")
    LED_TEST_AVAILABLE = False

# Try to import DFPlayer for MP3 playback
try:
    from dfplayer import DFPlayer
    DFPLAYER_AVAILABLE = True
    print("DFPlayer module available")
except ImportError:
    print("DFPlayer module not available - MP3 playback disabled")
    DFPLAYER_AVAILABLE = False

# Make TIMEZONE_OFFSET mutable globally
TIMEZONE_OFFSET = TIMEZONE_OFFSET

# Hardware setup
np = neopixel.NeoPixel(Pin(NEOPIXEL_PIN), NUM_PIXELS)
rtc = RTC()
onboard_led = Pin("LED", Pin.OUT)
# Brightness trimmer: must be an ADC-capable pin (GP26, GP27 or GP28). Set DIMMER_PIN = None to disable.
dimmer = ADC(Pin(DIMMER_PIN)) if DIMMER_PIN in (26, 27, 28) else None

# DS3231 battery-backed RTC (U4 on the board): keeps time through power cuts without Wi-Fi
ext_rtc = None
try:
    from machine import I2C
    import ds3231
    _i2c = I2C(0, sda=Pin(RTC_SDA_PIN if 'RTC_SDA_PIN' in globals() else 4),
               scl=Pin(RTC_SCL_PIN if 'RTC_SCL_PIN' in globals() else 5), freq=100000)
    _r = ds3231.DS3231(_i2c)
    if _r.present():
        ext_rtc = _r
        print("DS3231 RTC found")
    else:
        print("DS3231 RTC not found - time will be lost on power cut until Wi-Fi sync")
except Exception as e:
    print(f"DS3231 RTC init failed: {e}")

# LED test controller (will be initialized after functions are defined)
led_test_controller = None

# Physical button setup
button_1 = Pin(SWITCH_1_PIN, Pin.IN, Pin.PULL_UP)
button_2 = Pin(SWITCH_2_PIN, Pin.IN, Pin.PULL_UP)
button_3 = Pin(SWITCH_3_PIN, Pin.IN, Pin.PULL_UP)
button_4 = Pin(SWITCH_4_PIN, Pin.IN, Pin.PULL_UP)

# Button state tracking
button_states = {
    1: {'pin': button_1, 'last_state': 1, 'pressed': False},
    2: {'pin': button_2, 'last_state': 1, 'pressed': False},
    3: {'pin': button_3, 'last_state': 1, 'pressed': False},
    4: {'pin': button_4, 'last_state': 1, 'pressed': False}
}
last_button_state = 1
button_pressed = False

# DFPlayer setup
if DFPLAYER_AVAILABLE:
    try:
        # DFPlayer connected to pins 1 (TX) and 2 (RX)
        dfplayer = DFPlayer(uart_id=0, tx_pin_id=0, rx_pin_id=1)
        time.sleep(0.2)  # Wait for DFPlayer to initialize
        dfplayer.volume(25)  # Set volume (0-30)
        print("DFPlayer initialized successfully")
    except Exception as e:
        print(f"DFPlayer initialization failed: {e}")
        dfplayer = None
        DFPLAYER_AVAILABLE = False

# Global state
current_time = None
display_mode = DEFAULT_MODE
brightness = DEFAULT_BRIGHTNESS # this is the software brightness multiplier
max_brightness = 100 # this is the dimmer max brightness
wifi_connected = False
web_server_running = False
clock_running = False
detected_timezone_name = "Not detected"
detected_timezone_offset = "Not detected"
binary_direction = "L2R"  # "L2R" for left-to-right, "R2L" for right-to-left

# LED test controller (will be initialized after hardware setup)
led_test_controller = None

def read_dimmer_brightness():
    """Read dimmer pin and convert to max brightness percentage"""
    global max_brightness
    if dimmer is None:
        max_brightness = 100
        return max_brightness
    try:
        # Read ADC value (0-65535) and convert to percentage (10-100%)
        adc_value = dimmer.read_u16()
        max_brightness = int((adc_value / 65535) * 90 + 10)  # Scale to 10-100%
        return max_brightness
    except Exception as e:
        print(f"Dimmer read error: {e}")
        return 100  # Default to full if error

def get_total_brightness():
    """Calculate total brightness: max_brightness * slider_brightness"""
    return int((max_brightness * brightness) / 100)

def save_time_to_ext_rtc():
    """Copy the Pico's internal clock into the DS3231"""
    if ext_rtc is None:
        return False
    try:
        y, mo, d, wd, h, mi, sec, _ = rtc.datetime()
        ext_rtc.set_datetime(y, mo, d, wd, h, mi, sec)
        return True
    except Exception as e:
        print(f"DS3231 write failed: {e}")
        return False

def load_time_from_ext_rtc():
    """Set the Pico's internal clock from the DS3231 (used at boot)"""
    if ext_rtc is None:
        return False
    try:
        if ext_rtc.lost_power():
            print("DS3231 time invalid (coin cell missing or flat)")
            return False
        y, mo, d, wd, h, mi, sec = ext_rtc.datetime()
        rtc.datetime((y, mo, d, wd, h, mi, sec, 0))
        print(f"Time loaded from DS3231: {h:02d}:{mi:02d}:{sec:02d}")
        return True
    except Exception as e:
        print(f"DS3231 read failed: {e}")
        return False

def play_test_sound():
    """Play a test sound from folder 01, file 001"""
    if dfplayer and DFPLAYER_AVAILABLE:
        try:
            dfplayer.play(1,1)
            print("Playing test sound: 01/001.mp3")
            return True
        except Exception as e:
            print(f"Error playing sound: {e}")
            return False
    else:
        print("DFPlayer not available")
        return False

def play_chime():
    """Play a time chime sound (different file)"""
    if dfplayer and DFPLAYER_AVAILABLE:
        try:
            dfplayer.play(3,1)
            print("Playing chime: 01/001.mp3")
            return True
        except Exception as e:
            print(f"Error playing chime: {e}")
            return False
    else:
        print("DFPlayer not available")
        return False

def check_all_buttons():
    """Check all buttons and update their states - optimized for frequent calls"""
    global button_states
    
    # Quick read of all button states first
    states = [btn_data['pin'].value() for btn_data in button_states.values()]
    
    # Process state changes
    for i, (btn_num, btn_data) in enumerate(button_states.items()):
        current_state = states[i]
        
        # Detect button press (falling edge - button is active low with pull-up)
        if btn_data['last_state'] == 1 and current_state == 0 and not btn_data['pressed']:
            btn_data['pressed'] = True
            print(f"Button {btn_num} pressed")
            
            # Handle button functions
            if btn_num == 1:
                adjust_time_hours()
            elif btn_num == 2:
                adjust_time_minutes()
            elif btn_num == 3:
                sync_time_with_detection()
            elif btn_num == 4:  # Keep button 4 sound functionality
                play_test_sound()
                
        elif current_state == 1:
            btn_data['pressed'] = False
        
        btn_data['last_state'] = current_state

def check_button_4():
    """Legacy function for backward compatibility"""
    check_all_buttons()
    return button_states[4]['pressed']

def get_button_states():
    """Get current button states for web interface"""
    return {btn_num: not btn_data['pin'].value() for btn_num, btn_data in button_states.items()}

def adjust_time_hours():
    """Increment the current time by 1 hour (Button 1 function)"""
    try:
        # Get current RTC time
        dt = rtc.datetime()
        year, month, day, weekday, hour, minute, second, subsecond = dt
        
        # Increment hour (wrap around at 24)
        hour = (hour + 1) % 24
        
        # Update RTC with new time
        rtc.datetime((year, month, day, weekday, hour, minute, second, subsecond))
        
        print(f"Time adjusted: +1 hour -> {hour:02d}:{minute:02d}:{second:02d}")
        save_time_to_ext_rtc()
        
        # Optional: Play a confirmation sound
        if dfplayer and DFPLAYER_AVAILABLE:
            try:
                dfplayer.play(2, 1)  # Different sound for hour adjustment
            except:
                pass
                
    except Exception as e:
        print(f"Error adjusting hours: {e}")

def adjust_time_minutes():
    """Increment the current time by 1 minute (Button 2 function)"""
    try:
        # Get current RTC time
        dt = rtc.datetime()
        year, month, day, weekday, hour, minute, second, subsecond = dt
        
        # Increment minute (wrap around at 60, carry to hour)
        minute += 1
        if minute >= 60:
            minute = 0
            hour = (hour + 1) % 24
        
        # Update RTC with new time
        rtc.datetime((year, month, day, weekday, hour, minute, second, subsecond))
        
        print(f"Time adjusted: +1 minute -> {hour:02d}:{minute:02d}:{second:02d}")
        save_time_to_ext_rtc()
        
        # Optional: Play a confirmation sound
        if dfplayer and DFPLAYER_AVAILABLE:
            try:
                dfplayer.play(2, 2)  # Different sound for minute adjustment
            except:
                pass
                
    except Exception as e:
        print(f"Error adjusting minutes: {e}")

class BinaryClock:
    def __init__(self):
        self.display_buffer = [(0, 0, 0)] * NUM_PIXELS
        self.last_update = 0
        
    def clear_display(self):
        """Clear all pixels"""
        for i in range(NUM_PIXELS):
            np[i] = COLORS['off']
        np.write()
        
    def display_binary_time(self, hours, minutes, seconds):
        """Display time in binary format - Arduino style"""
        # Convert to 12-hour format like Arduino
        display_hours = hours
        if display_hours > 12:
            display_hours = display_hours % 12
        if display_hours == 0:
            display_hours = 12
            
        # Calculate new display state
        new_buffer = [(0, 0, 0)] * NUM_PIXELS

        # Read dimmer pin to update max brightness
        read_dimmer_brightness()
        total_brightness = get_total_brightness()

        # Hours (0-11) - first 4 pixels (pixels 0-3)
        # Support both L2R and R2L bit order based on binary_direction
        for h in range(4):
            if binary_direction == "L2R":
                bit_position = 3 - h  # MSB on left: 3,2,1,0
            else:  # R2L
                bit_position = h      # LSB on left: 0,1,2,3
                
            if (display_hours >> bit_position) & 1:
                color = COLORS['on']
                if total_brightness < 100:
                    color = tuple(int(c * total_brightness / 100) for c in color)
                new_buffer[h] = color
            else:
                new_buffer[h] = COLORS['off']
        
        # Minutes (0-59) - next 6 pixels (pixels 4-9)
        # Support both L2R and R2L bit order based on binary_direction
        for m in range(6):
            if binary_direction == "L2R":
                bit_position = 5 - m  # MSB on left: 5,4,3,2,1,0
            else:  # R2L
                bit_position = m      # LSB on left: 0,1,2,3,4,5
                
            if (minutes >> bit_position) & 1:
                color = COLORS['on']
                if total_brightness < 100:
                    color = tuple(int(c * total_brightness / 100) for c in color)
                new_buffer[m + 4] = color
            else:
                new_buffer[m + 4] = COLORS['off']
        
        # Only update pixels that have changed (reduces flicker)
        pixels_changed = False
        for i in range(NUM_PIXELS):
            if new_buffer[i] != self.display_buffer[i]:
                np[i] = new_buffer[i]
                pixels_changed = True
        
        # Update buffer and write only if something changed
        if pixels_changed:
            self.display_buffer = new_buffer
            np.write()
                    
    def display_rainbow(self):
        """Display a rainbow pattern"""
        # Read dimmer pin to update max brightness
        read_dimmer_brightness()
        total_brightness = get_total_brightness()
        
        for i in range(NUM_PIXELS):
            hue = (i * 360 // NUM_PIXELS + time.ticks_ms() // 50) % 360
            rgb = self.hsv_to_rgb(hue, 100, total_brightness)
            np[i] = rgb
        np.write()
        
    def display_led_test(self):
        """Display LEDs in test mode with individual control - delegated to LED test module"""
        if led_test_controller:
            led_test_controller.display_led_test()
        else:
            # Fallback if LED test module not available
            for i in range(NUM_PIXELS):
                np[i] = COLORS['off']
            np.write()
        
    def hsv_to_rgb(self, h, s, v):
        """Convert HSV to RGB"""
        h = h / 360.0
        s = s / 100.0
        v = v / 100.0
        
        i = int(h * 6.0)
        f = (h * 6.0) - i
        p = v * (1.0 - s)
        q = v * (1.0 - s * f)
        t = v * (1.0 - s * (1.0 - f))
        
        i = i % 6
        if i == 0:
            r, g, b = v, t, p
        elif i == 1:
            r, g, b = q, v, p
        elif i == 2:
            r, g, b = p, v, t
        elif i == 3:
            r, g, b = p, q, v
        elif i == 4:
            r, g, b = t, p, v
        elif i == 5:
            r, g, b = v, p, q
            
        return (int(r * 255), int(g * 255), int(b * 255))

# Initialize clock
clock = BinaryClock()

# Initialize LED test controller now that functions are defined
if LED_TEST_AVAILABLE:
    led_test_controller = led_test.LEDTestController(np, read_dimmer_brightness, get_total_brightness)

def connect_wifi():
    """Connect to WiFi network"""
    global wifi_connected
    
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    
    if not wlan.isconnected():
        print(f"Connecting to WiFi: {WIFI_SSID}")
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)
        
        timeout = 10
        while timeout > 0 and not wlan.isconnected():
            print("Waiting for WiFi connection...")
            onboard_led.toggle()
            time.sleep(1)
            timeout -= 1
            
    if wlan.isconnected():
        wifi_connected = True
        onboard_led.on()
        network_info = wlan.ifconfig()
        print(f"WiFi connected! IP: {network_info[0]}")
        return network_info[0]
    else:
        wifi_connected = False
        onboard_led.off()
        print("WiFi connection failed")
        return None

def auto_detect_timezone():
    """Auto-detect timezone based on IP location with current UTC offset including DST"""
    global TIMEZONE_OFFSET, detected_timezone_name, detected_timezone_offset
    
    if not TIMEZONE_API_AVAILABLE or not wifi_connected:
        print("Timezone auto-detection not available")
        return False
    
    try:
        print("Auto-detecting timezone via worldtimeapi.org...")
        
        # Use worldtimeapi.org for automatic timezone detection
        # This service provides current UTC offset including DST automatically
        response = urequests.get("http://worldtimeapi.org/api/ip", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            
            # Extract timezone info
            timezone_name = data.get('timezone', 'Unknown')
            utc_offset = data.get('utc_offset', '+00:00')
            dst_active = data.get('dst', False)
            
            # Store detected timezone info
            detected_timezone_name = timezone_name
            detected_timezone_offset = f"{utc_offset} (DST: {'Yes' if dst_active else 'No'})"
            
            # Parse UTC offset (format: +05:30 or -08:00)
            # This gives us the CURRENT offset including DST adjustments
            sign = 1 if utc_offset[0] == '+' else -1
            hours = int(utc_offset[1:3])
            minutes = int(utc_offset[4:6])
            
            # Convert to hours (including minutes as decimal)
            detected_offset = sign * (hours + minutes / 60.0)
            
            # Update global timezone (round to nearest hour for simplicity)
            TIMEZONE_OFFSET = int(detected_offset)
            
            print(f"Timezone detected: {timezone_name}")
            print(f"   Current UTC offset: {utc_offset} (includes DST: {'Yes' if dst_active else 'No'})")
            print(f"   Set to: UTC{TIMEZONE_OFFSET:+d}")
            
            response.close()
            return True
            
        else:
            print(f"WorldTimeAPI error: {response.status_code}")
            response.close()
            return False
            
    except Exception as e:
        print(f"Timezone detection failed: {e}")
        try:
            response.close()
        except:
            pass
        return False

def sync_time():
    """Synchronize time with NTP server using current TIMEZONE_OFFSET"""
    global current_time
    
    if not NTP_AVAILABLE:
        print("NTP not available - using DS3231 or default time")
        if load_time_from_ext_rtc():
            return True
        # Set a reasonable default time if NTP is not available
        rtc.datetime((2025, 8, 2, 0, 12, 0, 0, 0))  # year, month, day, weekday, hour, minute, second, subsecond
        current_time = time.localtime(time.time() + TIMEZONE_OFFSET * 3600)
        print(f"Default time set: {current_time[3]:02d}:{current_time[4]:02d}:{current_time[5]:02d}")
        return True
    
    if wifi_connected:
        try:
            print(f"Syncing time with NTP (UTC{TIMEZONE_OFFSET:+d})...")
            ntptime.settime()
            
            # Adjust for timezone
            current_time = time.localtime(time.time() + TIMEZONE_OFFSET * 3600)
            rtc.datetime((
                current_time[0],  # year
                current_time[1],  # month
                current_time[2],  # day
                current_time[6],  # weekday
                current_time[3],  # hour
                current_time[4],  # minute
                current_time[5],  # second
                0                 # subsecond
            ))
            print(f"Time synced: {current_time[3]:02d}:{current_time[4]:02d}:{current_time[5]:02d} (UTC{TIMEZONE_OFFSET:+d})")
            save_time_to_ext_rtc()
            return True
        except Exception as e:
            print(f"NTP sync failed: {e}")
            return False
    return False

def sync_time_with_detection():
    """Button 3 function: Auto-detect timezone and sync time, with config fallback"""
    global TIMEZONE_OFFSET
    from config import TIMEZONE_OFFSET as CONFIG_DEFAULT_TIMEZONE
    
    print("Button 3: Sync time with timezone detection...")
    
    # Store original timezone in case we need to restore it
    original_timezone = TIMEZONE_OFFSET
    
    # Try to auto-detect timezone first
    if wifi_connected and auto_detect_timezone():
        print(f"✅ Timezone auto-detected: UTC{TIMEZONE_OFFSET:+d}")
        
        # Sync time with detected timezone
        if sync_time():
            print("✅ Time synchronized with detected timezone")
            
            # Optional: Play success sound
            if dfplayer and DFPLAYER_AVAILABLE:
                try:
                    dfplayer.play(3, 1)  # Success sound
                except:
                    pass
            return True
        else:
            print("❌ Time sync failed with detected timezone")
    else:
        print("❌ Timezone auto-detection failed")
    
    # Fallback to config default timezone
    print(f"🔄 Falling back to config default timezone: UTC{CONFIG_DEFAULT_TIMEZONE:+d}")
    TIMEZONE_OFFSET = CONFIG_DEFAULT_TIMEZONE
    
    # Sync time with config default
    if sync_time():
        print("✅ Time synchronized with config default timezone")
        
        # Optional: Play fallback sound
        if dfplayer and DFPLAYER_AVAILABLE:
            try:
                dfplayer.play(3, 2)  # Fallback sound
            except:
                pass
        return True
    else:
        print("❌ Time sync failed with config default")
        # Restore original timezone if everything failed
        TIMEZONE_OFFSET = original_timezone
        return False

def get_current_time():
    """Get current time from RTC"""
    dt = rtc.datetime()
    return (dt[4], dt[5], dt[6])  # hour, minute, second

def test_clock_once():
    """Test the clock display once (safe function)"""
    try:
        current_time = get_current_time()
        print(f"Displaying time: {current_time[0]:02d}:{current_time[1]:02d}:{current_time[2]:02d}")
        
        if display_mode == "binary":
            clock.display_binary_time(current_time[0], current_time[1], current_time[2])
        elif display_mode == "rainbow":
            clock.display_rainbow()
        elif display_mode == "led_test":
            clock.display_led_test()
        
        return True
    except Exception as e:
        print(f"Clock test error: {e}")
        return False

def clock_update_safe(duration=10):
    """Update the clock display for a limited time (SAFE VERSION)"""
    global clock_running
    
    print(f"Starting clock update for {duration} seconds...")
    print("Press Ctrl+C to stop early")
    
    clock_running = True
    start_time = time.time()
    
    try:
        while time.time() - start_time < duration and clock_running:
            current_time = get_current_time()
            
            if display_mode == "binary":
                clock.display_binary_time(current_time[0], current_time[1], current_time[2])
            elif display_mode == "rainbow":
                clock.display_rainbow()
            elif display_mode == "led_test":
                clock.display_led_test()
                
            # Check all physical buttons
            check_all_buttons()
                
            # Heartbeat
            if time.ticks_ms() % 2000 < 100:
                onboard_led.toggle()
                
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\nClock update stopped by user")
    finally:
        clock_running = False
        print("Clock update finished")

def start_web_server_safe():
    """Start web server with better error handling"""
    global web_server_running
    
    if web_server_running:
        print("Web server already running")
        return True
        
    try:
        print("Starting web server...")
        _thread.start_new_thread(web_server_thread, ())
        time.sleep(2)  # Give it time to start
        
        if web_server_running:
            wlan = network.WLAN(network.STA_IF)
            ip = wlan.ifconfig()[0] if wlan.isconnected() else "Unknown"
            print(f"Web server running at http://{ip}")
            return True
        else:
            print("Web server failed to start")
            return False
            
    except Exception as e:
        print(f"Web server error: {e}")
        return False

def web_server_thread():
    """Web server thread (same as before but with global flag)"""
    global web_server_running
    
    try:
        # Create socket
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_socket.bind(('0.0.0.0', 80))
        server_socket.listen(1)
        
        web_server_running = True
        print("Web server thread started")
        
        while web_server_running:
            try:
                client_socket, addr = server_socket.accept()
                print(f"Connection from {addr}")
                handle_simple_request(client_socket)
                
            except Exception as e:
                if web_server_running:  # Only log if we're supposed to be running
                    print(f"Connection error: {e}")
                
    except Exception as e:
        print(f"Web server thread error: {e}")
    finally:
        web_server_running = False
        try:
            server_socket.close()
        except:
            pass

def led_test_webpage():
    """Generate LED test page HTML"""
    current_time = get_current_time()
    time_str = f"{current_time[0]:02d}:{current_time[1]:02d}:{current_time[2]:02d}"
    
    # Full LED test page with all functionality
    html = f"""<!DOCTYPE html>
<html><head><title>LED Test - Pimple Pink Binary Clock</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{{background:#000;color:#00ff19;font-family:monospace;padding:10px;margin:0}}
.h{{text-align:center;border:2px solid #00ff19;padding:15px;margin-bottom:15px}}
.s{{border:1px solid #00ff19;padding:10px;margin:5px 0}}
.c{{display:flex;flex-wrap:wrap;gap:5px;margin:10px 0}}
button{{background:#000;color:#00ff19;border:2px solid #00ff19;padding:8px 15px;cursor:pointer}}
button:hover{{background:#00ff19;color:#000}}
.t{{font-size:1.5em;text-align:center;margin:15px 0;color:#ff1493}}
.grid{{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin:15px 0;max-width:350px}}
.led{{width:50px;height:50px;border:2px solid #00ff19;background:#000;color:#00ff19;font-size:10px;cursor:pointer;display:flex;align-items:center;justify-content:center}}
.led.on{{background:#ff1493;color:#000}}
input,select{{background:#000;color:#00ff19;border:1px solid #00ff19;padding:3px}}
.cp{{width:30px;height:30px;border:1px solid #00ff19;margin:3px;cursor:pointer;display:inline-block}}
</style>
<script>
function u(){{fetch('/status',{{method:'GET',cache:'no-cache'}}).then(r=>{{if(r.ok)return r.json();throw new Error('Network error')}}).then(d=>{{try{{const t=document.getElementById('time');if(t)t.textContent=d.time}}catch(e){{}}}}).catch(e=>{{}})}}
function s(c){{fetch('/'+c,{{method:'GET',cache:'no-cache'}}).then(r=>{{if(r.ok){{setTimeout(u,100)}}else{{u()}}}}).catch(e=>{{console.log(e);u()}});}}
{led_test.get_led_test_javascript() if LED_TEST_AVAILABLE else ""}
setInterval(u,250);window.onload=u;
</script>
</head>
<body>
<div class="h"><h1>LED Test Mode</h1><p>Individual LED Control</p></div>
<div class="t" id="time">{time_str}</div>
<div class="c">
<button onclick="window.location.href='/'">Back to Main</button>
<button onclick="s('mode/led_test')" style="background:#ff6600;border-color:#ff6600">Enable LED Test Mode</button>
<button onclick="s('clear')">Clear All</button>
</div>
{led_test.get_led_test_web_ui() if LED_TEST_AVAILABLE else "<p>LED test module not available</p>"}
</body></html>"""
    return html

def webpage():
    """Generate a compact web interface HTML"""
    current_time = get_current_time()
    time_str = f"{current_time[0]:02d}:{current_time[1]:02d}:{current_time[2]:02d}"
    
    # Compact HTML with minimal CSS and JavaScript
    html = f"""<!DOCTYPE html>
<html><head><title>Pimple Pink Binary Clock</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{{background:#000;color:#00ff19;font-family:monospace;padding:10px;margin:0}}
.h{{text-align:center;border:2px solid #00ff19;padding:15px;margin-bottom:15px}}
.s{{border:1px solid #00ff19;padding:10px;margin:5px 0}}
.c{{display:flex;flex-wrap:wrap;gap:5px;margin:10px 0}}
button{{background:#000;color:#00ff19;border:2px solid #00ff19;padding:8px 15px;cursor:pointer}}
button:hover{{background:#00ff19;color:#000}}
.t{{font-size:1.5em;text-align:center;margin:15px 0;color:#ff1493}}
.grid{{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin:15px 0;max-width:350px}}
.led{{width:50px;height:50px;border:2px solid #00ff19;background:#000;color:#00ff19;font-size:10px;cursor:pointer;display:flex;align-items:center;justify-content:center}}
.led.on{{background:#ff1493;color:#000}}
.hide{{display:none}}
.show{{display:block}}
input,select{{background:#000;color:#00ff19;border:1px solid #00ff19;padding:3px}}
.cp{{width:30px;height:30px;border:1px solid #00ff19;margin:3px;cursor:pointer;display:inline-block}}
.btn{{display:inline-block;width:40px;height:40px;border:2px solid #00ff19;background:#000;color:#00ff19;margin:3px;text-align:center;line-height:36px;font-size:12px}}
.btn.pressed{{background:#ff1493;color:#000;border-color:#ff1493}}
.debug{{font-size:12px;margin:5px 0}}
.status-indicator{{display:inline-block;width:8px;height:8px;border-radius:50%;background:#00ff19;margin-left:5px;opacity:0.3}}
.status-indicator.active{{opacity:1;animation:pulse 0.5s ease-in-out}}
</style>
<script>
function u(){{const led=document.getElementById('status-led');if(led)led.className='status-indicator active';fetch('/status',{{method:'GET',cache:'no-cache'}}).then(r=>{{if(r.ok)return r.json();throw new Error('Network error')}}).then(d=>{{try{{const t=document.getElementById('time');if(t)t.textContent=d.time;const st=document.getElementById('status-time');if(st)st.textContent=d.time;const m=document.getElementById('ms');if(m)m.textContent=d.mode;const b=document.getElementById('bs');if(b)b.textContent=d.brightness+'%';if(d.direction){{const dir=document.getElementById('dir');if(dir)dir.textContent=d.direction==='L2R'?'L->R':'R->L';const btn=document.getElementById('dir-btn');if(btn)btn.textContent='Binary: '+(d.direction==='L2R'?'L->R':'R->L')}}if(d.dimmer_raw!==undefined){{const dr=document.getElementById('dr');if(dr)dr.textContent=d.dimmer_raw;const dp=document.getElementById('dp');if(dp)dp.textContent=d.dimmer_percent+'%'}}if(d.buttons){{for(let i=1;i<=4;i++){{const btn=document.getElementById('btn'+i);if(btn){{const pressed=d.buttons[i.toString()];btn.className=pressed?'btn pressed':'btn';btn.title=pressed?'Pressed':'Released'}}}}}}if(led)setTimeout(()=>led.className='status-indicator',200)}}catch(e){{if(led)led.className='status-indicator'}}}}).catch(e=>{{if(led)led.className='status-indicator'}})}}
function s(c){{fetch('/'+c,{{method:'GET',cache:'no-cache'}}).then(r=>{{if(r.ok){{setTimeout(u,50)}}else{{u()}}}}).catch(e=>{{u()}});}}
{led_test.get_led_test_javascript() if LED_TEST_AVAILABLE else ""}
setInterval(u,250);window.onload=u;
</script>
</head>
<body>
<div class="h"><h1>Pimple Binary Clock</h1><p>Control Panel</p></div>
<div class="t" id="time">{time_str}</div>
<div class="s"><h3>Status<span class="status-indicator" id="status-led"></span></h3><p>Time: <span id="status-time">{time_str}</span></p><p>Mode: <span id="ms">{display_mode}</span></p><p>Brightness: <span id="bs">{brightness}%</span></p><p>Direction: <span id="dir">L->R</span></p><p><a href="/debug" style="color:#00ff19">Debug</a> | <a href="/diag" style="color:#ff6600">Diagnostic</a> | <a href="/json_test" style="color:#ffff00">JSON Test</a> | <a href="/ledtest" style="color:#ff6600">LED Test Page</a></p></div>
<div class="s"><h3>Hardware Debug</h3>
<div class="debug">Dimmer: <span id="dr">0</span> raw (<span id="dp">0%</span>)</div>
<div class="debug">Buttons: 
<span class="btn" id="btn1" title="Hours +1">1</span>
<span class="btn" id="btn2" title="Minutes +1">2</span>
<span class="btn" id="btn3" title="Sync Time">3</span>
<span class="btn" id="btn4" title="Test Sound">4</span>
</div>
<div class="debug" style="font-size:10px;margin-top:5px;">
Button 1: +1 Hour | Button 2: +1 Minute | Button 3: Sync Time | Button 4: Test Sound
</div>
</div>
<div class="c">
<button onclick="s('mode/binary')">Binary</button>
<button onclick="s('mode/rainbow')">Rainbow</button>
<button onclick="s('sync')">Sync Time</button>
<button onclick="s('clear')">Clear</button>
<button onclick="s('stop')" style="background:#c00;border-color:#c00">Stop</button>
</div>
<div class="c">
<button onclick="s('binary_direction')" id="dir-btn" style="background:#06c;border-color:#06c">Binary: L->R</button>
</div>
<div class="c">
<button onclick="s('play')" style="background:#f60;border-color:#f60">Test Sound</button>
<button onclick="s('chime')" style="background:#90c;border-color:#90c">Chime</button>
</div>
<div class="c">
<button onclick="s('adjust_hours')" style="background:#0a5;border-color:#0a5">+1 Hour</button>
<button onclick="s('adjust_minutes')" style="background:#05a;border-color:#05a">+1 Minute</button>
</div>
<div style="margin:10px 0">
<label>Brightness: <input type="range" min="10" max="100" value="{brightness}" onchange="s('brightness/'+this.value)"></label>
</div>
</body></html>"""
    return html

def handle_simple_request(client_socket):
    """Handle simple web requests"""
    global display_mode, brightness, TIMEZONE_OFFSET, binary_direction
    
    try:
        request = client_socket.recv(1024).decode()
        print(f"Request: {request.split()[0:2] if request else 'Empty'}")
        
        if 'GET /ledtest' in request:
            # LED test page
            response_body = led_test_webpage()
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n{response_body}"
            
        elif 'GET /' in request and not any(x in request for x in ['/mode/', '/brightness/', '/sync', '/clear', '/status', '/timezone', '/debug', '/diag', '/json_test', '/play', '/chime', '/led/', '/led_brightness', '/test_led', '/binary_direction', '/adjust_hours', '/adjust_minutes']):
            # Main page
            response_body = webpage()
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n{response_body}"
            
        elif 'GET /status' in request:
            # Status endpoint for AJAX updates - optimized for frequent polling
            try:
                # Get time efficiently
                current_time = get_current_time()
                time_str = f"{current_time[0]:02d}:{current_time[1]:02d}:{current_time[2]:02d}"
                
                # Update hardware states efficiently
                check_all_buttons()  # Update button states
                buttons = get_button_states()
                
                # Read dimmer directly without function call overhead
                dimmer_raw = dimmer.read_u16()
                dimmer_percent = int((dimmer_raw / 65535) * 90 + 10)  # Scale to 10-100%
                
                # Debug output (remove this after testing)
                print(f"Status: {time_str}, dimmer: {dimmer_raw}, buttons: {buttons}")
                
                # Build compact JSON response - fix buttons JSON formatting
                # Convert to string keys for valid JSON
                buttons_str = {str(k): v for k, v in buttons.items()}
                buttons_json = str(buttons_str).replace("'", '"').replace('True', 'true').replace('False', 'false')
                response_body = f'{{"time":"{time_str}","mode":"{display_mode}","brightness":{brightness},"direction":"{binary_direction}","dimmer_raw":{dimmer_raw},"dimmer_percent":{dimmer_percent},"buttons":{buttons_json}}}'
                response = f"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nCache-Control: no-cache\r\nConnection: close\r\n\r\n{response_body}"
            except Exception as e:
                print(f"Status endpoint error: {e}")
                response_body = f'{{"time":"ERROR","mode":"{display_mode}","brightness":{brightness},"dimmer_raw":0,"dimmer_percent":0,"buttons":{{}}}}'
                response = f"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nConnection: close\r\n\r\n{response_body}"
            
        elif 'GET /mode/' in request:
            # Change display mode - ensure proper state synchronization
            if '/mode/binary' in request:
                display_mode = 'binary'
                if LED_TEST_AVAILABLE:
                    led_test.set_mode_state(False)
                print(f"✅ Mode switched to: {display_mode} (global)")
            elif '/mode/rainbow' in request:
                display_mode = 'rainbow'
                if LED_TEST_AVAILABLE:
                    led_test.set_mode_state(False)
                print(f"✅ Mode switched to: {display_mode} (global)")
            elif '/mode/led_test' in request:
                display_mode = 'led_test'
                if LED_TEST_AVAILABLE:
                    led_test.set_mode_state(True)
                print(f"✅ Mode switched to: {display_mode} (global)")
            
            # Force clear any LED test state when switching away from it
            if display_mode != 'led_test' and LED_TEST_AVAILABLE:
                try:
                    led_test_controller.clear_all_leds()
                except:
                    pass
                    
            response_body = f"Mode changed to {display_mode}"
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\n{response_body}"
            
        elif 'GET /brightness/' in request:
            # Change brightness
            try:
                parts = request.split('/')
                for i, part in enumerate(parts):
                    if part == 'brightness' and i + 1 < len(parts):
                        brightness = max(10, min(100, int(parts[i + 1].split()[0])))
                        break
            except:
                pass
            response_body = f"Brightness set to {brightness}%"
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\n{response_body}"
            
        elif 'GET /binary_direction' in request:
            # Toggle binary direction
            binary_direction = "R2L" if binary_direction == "L2R" else "L2R"
            direction_text = "Left->Right" if binary_direction == "L2R" else "Right->Left"
            response_body = f"Binary direction set to {direction_text}"
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\n{response_body}"
            
        elif 'GET /timezone/' in request:
            # Change timezone
            try:
                parts = request.split('/')
                for i, part in enumerate(parts):
                    if part == 'timezone' and i + 1 < len(parts):
                        TIMEZONE_OFFSET = max(-12, min(12, int(parts[i + 1].split()[0])))
                        sync_time()  # Re-sync time with new timezone
                        break
            except:
                pass
            response_body = f"Timezone set to UTC{TIMEZONE_OFFSET:+d}"
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\n{response_body}"
            
        elif 'GET /timezone/auto' in request:
            # Auto-detect timezone
            if auto_detect_timezone():
                sync_time()  # Re-sync time with new timezone
                response_body = f"Timezone auto-detected: UTC{TIMEZONE_OFFSET:+d}"
            else:
                response_body = "Timezone auto-detection failed"
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\n{response_body}"
            
        elif 'GET /sync' in request:
            # Sync time with timezone detection (same as Button 3)
            if sync_time_with_detection():
                response_body = "Time synchronized with timezone detection"
            else:
                response_body = "Time sync failed"
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\n{response_body}"
            
        elif 'GET /clear' in request:
            # Clear display
            clock.clear_display()
            response_body = "Display cleared"
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\n{response_body}"
            
        elif 'GET /play' in request:
            # Play test sound
            if play_test_sound():
                response_body = "Playing test sound"
            else:
                response_body = "Sound playback failed - DFPlayer not available"
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\n{response_body}"
            
        elif 'GET /chime' in request:
            # Play chime sound
            if play_chime():
                response_body = "Playing chime"
            else:
                response_body = "Chime playback failed - DFPlayer not available"
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\n{response_body}"
            
        elif 'GET /adjust_hours' in request:
            # Adjust time by +1 hour
            adjust_time_hours()
            current_time = get_current_time()
            response_body = f"Time adjusted: +1 hour -> {current_time[0]:02d}:{current_time[1]:02d}:{current_time[2]:02d}"
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\n{response_body}"
            
        elif 'GET /adjust_minutes' in request:
            # Adjust time by +1 minute
            adjust_time_minutes()
            current_time = get_current_time()
            response_body = f"Time adjusted: +1 minute -> {current_time[0]:02d}:{current_time[1]:02d}:{current_time[2]:02d}"
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\n{response_body}"
            
        # Try to handle LED test requests with the module first (but NOT mode changes)
        elif LED_TEST_AVAILABLE and led_test_controller and any(x in request for x in ['/led/', '/led_brightness', '/test_led']) and '/mode/' not in request:
            handled, response_body, content_type = led_test.handle_led_test_request(request, led_test_controller)
            if handled:
                response = f"HTTP/1.1 200 OK\r\nContent-Type: {content_type}\r\nConnection: close\r\n\r\n{response_body}"
            else:
                # Fallback for LED requests when module doesn't handle them
                response_body = "LED test module error"
                response = f"HTTP/1.1 500 Internal Server Error\r\nContent-Type: text/plain\r\n\r\n{response_body}"
            
        elif 'GET /json_test' in request:
            # Test JSON formatting
            try:
                buttons = get_button_states()
                buttons_str = {str(k): v for k, v in buttons.items()}
                buttons_json = str(buttons_str).replace("'", '"').replace('True', 'true').replace('False', 'false')
                test_json = f'{{"test": "json", "buttons": {buttons_json}}}'
                response = f"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n\r\n{test_json}"
            except Exception as e:
                response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\nJSON test error: {e}"
            
        elif 'GET /diag' in request:
            # Quick diagnostic endpoint
            try:
                current_time = get_current_time()
                time_str = f"{current_time[0]:02d}:{current_time[1]:02d}:{current_time[2]:02d}"
                buttons = get_button_states()
                dimmer_raw = dimmer.read_u16()
                
                diag_info = f"""Diagnostic Info:
Time: {time_str}
RTC datetime: {rtc.datetime()}
Buttons: {buttons}
Dimmer raw: {dimmer_raw}
Clock running: {clock_running}
Web server running: {web_server_running}
Display mode: {display_mode}"""
                response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\n{diag_info}"
            except Exception as e:
                response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\nDiagnostic error: {e}"
            
        elif 'GET /debug' in request:
            # Debug config values
            import time as time_module
            current_time = get_current_time()
            utc_time = time_module.gmtime()
            local_time = time_module.localtime(time_module.time() + TIMEZONE_OFFSET * 3600)
            
            debug_info = f"""Config Debug:
DIMMER_PIN = {DIMMER_PIN if 'DIMMER_PIN' in globals() else 'NOT IMPORTED'}
TIMEZONE_OFFSET = {TIMEZONE_OFFSET if 'TIMEZONE_OFFSET' in globals() else 'NOT IMPORTED'}
brightness = {brightness}
display_mode = {display_mode}
Dimmer raw = {dimmer.read_u16()}
Max brightness = {max_brightness}

Audio Debug:
DFPlayer available = {DFPLAYER_AVAILABLE}
DFPlayer initialized = {"Yes" if dfplayer else "No"}
Button 4 pin = {SWITCH_4_PIN}
Button 4 state = {button_4.value()}

Timezone Debug:
Detected timezone: {detected_timezone_name}
Detected offset: {detected_timezone_offset}
Current timezone offset: UTC{TIMEZONE_OFFSET:+d}
Config default timezone: UTC-5 (from config.py)

Time Debug:
Device time: {current_time[0]:02d}:{current_time[1]:02d}:{current_time[2]:02d}
UTC time: {utc_time[3]:02d}:{utc_time[4]:02d}:{utc_time[5]:02d}
Local time: {local_time[3]:02d}:{local_time[4]:02d}:{local_time[5]:02d}"""
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\n{debug_info}"
            
        elif 'GET /stop' in request:
            # Stop everything and prepare for upload
            stop_everything()
            response_body = "System stopped - ready for upload"
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\n{response_body}"
            
        else:
            # 404 Not Found
            response_body = "Not Found"
            response = f"HTTP/1.1 404 Not Found\r\nContent-Type: text/plain\r\n\r\n{response_body}"
            
        # Send response - use simple send for small responses, chunked for large ones
        try:
            response_bytes = response.encode()
            if len(response_bytes) < 2048:
                # Small response - send all at once
                client_socket.send(response_bytes)
            else:
                # Large response - send in chunks
                chunk_size = 512
                for i in range(0, len(response_bytes), chunk_size):
                    chunk = response_bytes[i:i + chunk_size]
                    client_socket.send(chunk)
                    time.sleep(0.005)  # Small delay between chunks
        except Exception as send_error:
            print(f"Response send error: {send_error}")
        
    except Exception as e:
        print(f"Request error: {e}")
    finally:
        try:
            client_socket.close()
        except:
            pass

def stop_everything():
    """Stop all running processes"""
    global clock_running, web_server_running
    
    print("Stopping all processes...")
    clock_running = False
    web_server_running = False
    clock.clear_display()
    print("All processes stopped")

def main():
    """SAFE Main function - manual control"""
    print("Pimple Pink Binary Clock - SAFE MODE")
    print("=" * 50)
    print("SAFE MODE: No automatic infinite loops!")
    print("Manual control available via REPL")
    print("")
    
    # SAFE STARTUP DELAY - allows Ctrl+C interruption
    print("Starting in 5 seconds... Press Ctrl+C to stay in REPL")
    try:
        for i in range(5, 0, -1):
            print(f"   {i}...")
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStartup cancelled - staying in REPL")
        print("Available functions:")
        print("   - connect_wifi()")
        print("   - test_clock_once()")
        print("   - clock_update_safe(duration)")
        print("   - start_web_server_safe()")
        print("   - stop_everything()")
        return
    
    print("\nStarting safe initialization...")
    
    # Initialize display
    clock.clear_display()
    
    # Start from the battery-backed DS3231 time (if fitted), then refine over Wi-Fi
    load_time_from_ext_rtc()

    # Connect to WiFi
    ip = connect_wifi()
    if ip:
        # Auto-detect timezone first (before time sync)
        auto_detect_timezone()

        # Then sync time with the correct timezone
        sync_time()
        print(f"Setup complete! Starting services...")

        # Auto-start web server
        if start_web_server_safe():
            print(f"✅ Web server running at http://{ip}")
        else:
            print("❌ Web server failed to start")
    else:
        print("WiFi failed - offline mode: running from DS3231/buttons time")

    # Auto-start clock display (infinite loop) - runs with or without Wi-Fi
    print("🕐 Starting binary clock display...")
    last_ntp_sync = time.time()
    try:
        global clock_running
        clock_running = True
        last_mode_debug = None
        while clock_running:
            current_time = get_current_time()

            # Debug mode changes (only print when mode actually changes)
            if display_mode != last_mode_debug:
                print(f"🎨 Display loop using mode: {display_mode}")
                last_mode_debug = display_mode

            if display_mode == "binary":
                clock.display_binary_time(current_time[0], current_time[1], current_time[2])
            elif display_mode == "rainbow":
                clock.display_rainbow()
            elif display_mode == "led_test":
                clock.display_led_test()

            # Check all physical buttons
            check_all_buttons()

            # Periodic NTP re-sync (UPDATE_INTERVAL seconds) when Wi-Fi is up
            if ip and time.time() - last_ntp_sync > UPDATE_INTERVAL:
                last_ntp_sync = time.time()
                sync_time()

            # Heartbeat
            if time.ticks_ms() % 2000 < 100:
                onboard_led.toggle()

            time.sleep(1)
    except KeyboardInterrupt:
        print("\nClock stopped by user (Ctrl+C)")
        stop_everything()

    print("\nREPL is available for manual control if needed")

# Don't auto-run if imported
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nMain interrupted - staying in REPL")
        stop_everything()
    except Exception as e:
        print(f"Error in main: {e}")
        stop_everything()