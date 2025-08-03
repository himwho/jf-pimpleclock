"""
Pimple Pink Binary Clock - MicroPython Version
A binary clock with NeoPixel display and web interface
"""

import network
import socket
import time
import machine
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
try:
    from config import *
except ImportError:
    # Fallback configuration if config.py is missing
    WIFI_SSID = "YOUR_WIFI_NETWORK"
    WIFI_PASSWORD = "YOUR_WIFI_PASSWORD"
    NEOPIXEL_PIN = 2
    NUM_PIXELS = 10
    TIMEZONE_OFFSET = -8
    NTP_SERVER = "pool.ntp.org"
    DEFAULT_BRIGHTNESS = 50
    DEFAULT_MODE = "binary"
    COLORS = {
        'off': (0, 0, 0),
        'on': (255, 20, 147),
        'dim': (50, 5, 30),
        'accent': (0, 255, 25)
    }

# Make TIMEZONE_OFFSET mutable globally
TIMEZONE_OFFSET = TIMEZONE_OFFSET

# Hardware setup
np = neopixel.NeoPixel(Pin(NEOPIXEL_PIN), NUM_PIXELS)
rtc = RTC()
onboard_led = Pin("LED", Pin.OUT)

# Global state
current_time = None
display_mode = DEFAULT_MODE
brightness = DEFAULT_BRIGHTNESS
wifi_connected = False
web_server_running = False
clock_running = False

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
        
        # Hours (0-11) - first 4 pixels (pixels 0-3)
        for h in range(4):
            if (display_hours >> h) & 1:  # Check bit h
                color = COLORS['on']
                if brightness < 100:
                    color = tuple(int(c * brightness / 100) for c in color)
                new_buffer[h] = color
            else:
                new_buffer[h] = COLORS['off']
        
        # Minutes (0-59) - next 6 pixels (pixels 4-9)
        for m in range(6):
            if (minutes >> m) & 1:  # Check bit m
                color = COLORS['on']
                if brightness < 100:
                    color = tuple(int(c * brightness / 100) for c in color)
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
        for i in range(NUM_PIXELS):
            hue = (i * 360 // NUM_PIXELS + time.ticks_ms() // 50) % 360
            rgb = self.hsv_to_rgb(hue, 100, brightness)
            np[i] = rgb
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
    """Auto-detect timezone based on IP location with DST support"""
    global TIMEZONE_OFFSET
    
    if not TIMEZONE_API_AVAILABLE or not wifi_connected:
        print("Timezone auto-detection not available")
        return False
    
    try:
        print("🌍 Auto-detecting timezone...")
        
        # Use worldtimeapi.org for automatic timezone detection
        # This service detects timezone based on IP and handles DST automatically
        response = urequests.get("http://worldtimeapi.org/api/ip", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            
            # Extract timezone info
            timezone_name = data.get('timezone', 'Unknown')
            utc_offset = data.get('utc_offset', '+00:00')
            dst_active = data.get('dst', False)
            
            # Parse UTC offset (format: +05:30 or -08:00)
            sign = 1 if utc_offset[0] == '+' else -1
            hours = int(utc_offset[1:3])
            minutes = int(utc_offset[4:6])
            
            # Convert to hours (including minutes as decimal)
            detected_offset = sign * (hours + minutes / 60.0)
            
            # Update global timezone
            TIMEZONE_OFFSET = int(detected_offset)  # Round to nearest hour for simplicity
            
            print(f"✅ Timezone detected: {timezone_name}")
            print(f"   UTC offset: {utc_offset} (DST: {'Yes' if dst_active else 'No'})")
            print(f"   Set to: UTC{TIMEZONE_OFFSET:+d}")
            
            response.close()
            return True
            
        else:
            print(f"❌ Timezone API error: {response.status_code}")
            response.close()
            return False
            
    except Exception as e:
        print(f"❌ Timezone detection failed: {e}")
        try:
            response.close()
        except:
            pass
        return False

def sync_time():
    """Synchronize time with NTP server"""
    global current_time
    
    if not NTP_AVAILABLE:
        print("NTP not available - using default time")
        # Set a reasonable default time if NTP is not available
        rtc.datetime((2025, 8, 2, 0, 12, 0, 0, 0))  # year, month, day, weekday, hour, minute, second, subsecond
        current_time = time.localtime(time.time() + TIMEZONE_OFFSET * 3600)
        print(f"Default time set: {current_time[3]:02d}:{current_time[4]:02d}:{current_time[5]:02d}")
        return True
    
    if wifi_connected:
        try:
            print("Syncing time with NTP...")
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
            print(f"Time synced: {current_time[3]:02d}:{current_time[4]:02d}:{current_time[5]:02d}")
            return True
        except Exception as e:
            print(f"NTP sync failed: {e}")
            return False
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

def webpage():
    """Generate the main web interface HTML"""
    current_time = get_current_time()
    time_str = f"{current_time[0]:02d}:{current_time[1]:02d}:{current_time[2]:02d}"
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Pimple Pink Binary Clock</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body {{
                background: #000;
                color: #00ff19;
                font-family: 'Courier New', monospace;
                padding: 20px;
                margin: 0;
            }}
            .header {{
                text-align: center;
                border: 2px solid #00ff19;
                padding: 20px;
                margin-bottom: 20px;
                background: rgba(0, 255, 25, 0.1);
            }}
            .status {{
                border: 1px solid #00ff19;
                padding: 15px;
                margin: 10px 0;
                background: rgba(0, 255, 25, 0.05);
            }}
            .controls {{
                display: flex;
                flex-wrap: wrap;
                gap: 10px;
                margin: 20px 0;
            }}
            button {{
                background: #000;
                color: #00ff19;
                border: 2px solid #00ff19;
                padding: 10px 20px;
                font-family: inherit;
                cursor: pointer;
                transition: all 0.3s;
            }}
            button:hover {{
                background: #00ff19;
                color: #000;
            }}
            .time-display {{
                font-size: 2em;
                text-align: center;
                margin: 20px 0;
                color: #ff1493;
            }}
            .slider-container {{
                margin: 20px 0;
            }}
            .slider {{
                width: 100%;
                background: #333;
                outline: none;
            }}
            select {{
                background: #000;
                color: #00ff19;
                border: 2px solid #00ff19;
                padding: 5px;
                font-family: inherit;
            }}
        </style>
        <script>
            let currentTimezone = {TIMEZONE_OFFSET};
            
            function updateClock() {{
                fetch('/status')
                    .then(response => response.json())
                    .then(data => {{
                        document.getElementById('time').textContent = data.time;
                        document.getElementById('mode-status').textContent = data.mode;
                        document.getElementById('brightness-status').textContent = data.brightness + '%';
                        document.getElementById('brightness-slider').value = data.brightness;
                        document.getElementById('brightness-label').textContent = 'Brightness: ' + data.brightness + '%';
                    }})
                    .catch(err => console.log('Update failed:', err));
            }}
            
            setInterval(updateClock, 1000);
            
            function sendCommand(cmd) {{
                fetch('/' + cmd)
                    .then(() => updateClock())
                    .catch(err => console.log('Command failed:', err));
            }}
            
            function setBrightness(value) {{
                sendCommand('brightness/' + value);
            }}
            
            function setTimezone() {{
                const tz = document.getElementById('timezone').value;
                sendCommand('timezone/' + tz);
            }}
            
            // Auto-detect timezone on load
            window.onload = function() {{
                const detectedTZ = Intl.DateTimeFormat().resolvedOptions().timeZone;
                const tzOffset = new Date().getTimezoneOffset() / -60; // Convert to hours, flip sign
                document.getElementById('detected-tz').textContent = detectedTZ + ' (UTC' + (tzOffset >= 0 ? '+' : '') + tzOffset + ')';
                updateClock();
            }}
        </script>
    </head>
    <body>
        <div class="header">
            <h1>Pimple Pink Binary Clock</h1>
            <p>Binary Clock Control Panel</p>
        </div>
        
        <div class="time-display" id="time">
            {time_str}
        </div>
        
        <div class="status">
            <h2>System Status</h2>
            <p>WiFi: Connected</p>
            <p>Current Time: <span id="time">{time_str}</span></p>
            <p>Display Mode: <span id="mode-status">{display_mode}</span></p>
            <p>Brightness: <span id="brightness-status">{brightness}%</span></p>
            <p>Timezone: UTC{TIMEZONE_OFFSET:+d} (includes DST)</p>
            <p>Browser timezone: <span id="detected-tz">Detecting...</span></p>
        </div>
        
        <div class="controls">
            <button onclick="sendCommand('mode/binary')">Binary Mode</button>
            <button onclick="sendCommand('mode/rainbow')">Rainbow Mode</button>
            <button onclick="sendCommand('sync')">Sync Time</button>
            <button onclick="sendCommand('timezone/auto')" style="background: #0066cc; border-color: #0066cc;">🌍 Auto Timezone</button>
            <button onclick="sendCommand('clear')">Clear Display</button>
            <button onclick="sendCommand('stop')" style="background: #cc0000; border-color: #cc0000;">Stop System</button>
        </div>
        
        <div class="slider-container">
            <label for="brightness-slider" id="brightness-label">Brightness: {brightness}%</label>
            <input type="range" id="brightness-slider" class="slider" min="10" max="100" value="{brightness}"
                   onchange="setBrightness(this.value)">
        </div>
        
        <div class="slider-container">
            <label for="timezone">Timezone Offset (hours from UTC):</label>
            <select id="timezone" onchange="setTimezone()">
                <option value="-12">UTC-12 (Baker Island)</option>
                <option value="-11">UTC-11 (American Samoa)</option>
                <option value="-10">UTC-10 (Hawaii)</option>
                <option value="-9">UTC-9 (Alaska)</option>
                <option value="-8" {'selected' if TIMEZONE_OFFSET == -8 else ''}>UTC-8 (Pacific Time)</option>
                <option value="-7" {'selected' if TIMEZONE_OFFSET == -7 else ''}>UTC-7 (Mountain Time)</option>
                <option value="-6" {'selected' if TIMEZONE_OFFSET == -6 else ''}>UTC-6 (Central Time)</option>
                <option value="-5" {'selected' if TIMEZONE_OFFSET == -5 else ''}>UTC-5 (Eastern Time)</option>
                <option value="-4" {'selected' if TIMEZONE_OFFSET == -4 else ''}>UTC-4 (Atlantic Time)</option>
                <option value="-3" {'selected' if TIMEZONE_OFFSET == -3 else ''}>UTC-3 (Argentina)</option>
                <option value="-2" {'selected' if TIMEZONE_OFFSET == -2 else ''}>UTC-2 (Mid-Atlantic)</option>
                <option value="-1" {'selected' if TIMEZONE_OFFSET == -1 else ''}>UTC-1 (Azores)</option>
                <option value="0" {'selected' if TIMEZONE_OFFSET == 0 else ''}>UTC+0 (London/GMT)</option>
                <option value="1" {'selected' if TIMEZONE_OFFSET == 1 else ''}>UTC+1 (Central Europe)</option>
                <option value="2" {'selected' if TIMEZONE_OFFSET == 2 else ''}>UTC+2 (Eastern Europe)</option>
                <option value="3" {'selected' if TIMEZONE_OFFSET == 3 else ''}>UTC+3 (Moscow)</option>
                <option value="4" {'selected' if TIMEZONE_OFFSET == 4 else ''}>UTC+4 (Dubai)</option>
                <option value="5" {'selected' if TIMEZONE_OFFSET == 5 else ''}>UTC+5 (Pakistan)</option>
                <option value="6" {'selected' if TIMEZONE_OFFSET == 6 else ''}>UTC+6 (Bangladesh)</option>
                <option value="7" {'selected' if TIMEZONE_OFFSET == 7 else ''}>UTC+7 (Thailand)</option>
                <option value="8" {'selected' if TIMEZONE_OFFSET == 8 else ''}>UTC+8 (China/Singapore)</option>
                <option value="9" {'selected' if TIMEZONE_OFFSET == 9 else ''}>UTC+9 (Japan/Korea)</option>
                <option value="10" {'selected' if TIMEZONE_OFFSET == 10 else ''}>UTC+10 (Australia East)</option>
                <option value="11" {'selected' if TIMEZONE_OFFSET == 11 else ''}>UTC+11 (Solomon Islands)</option>
                <option value="12" {'selected' if TIMEZONE_OFFSET == 12 else ''}>UTC+12 (New Zealand)</option>
            </select>
        </div>
        
        <div class="status">
            <h3>Binary Time Display</h3>
            <p>First 4 LEDs: Hours (1-12) in binary</p>
            <p>Last 6 LEDs: Minutes (0-59) in binary</p>
            <p>Pink pixels = 1, Dark pixels = 0</p>
            <p>Total: 10 LEDs</p>
        </div>
    </body>
    </html>
    """
    return html

def handle_simple_request(client_socket):
    """Handle simple web requests"""
    global display_mode, brightness, TIMEZONE_OFFSET
    
    try:
        request = client_socket.recv(1024).decode()
        print(f"Request: {request.split()[0:2] if request else 'Empty'}")
        
        if 'GET /' in request and not any(x in request for x in ['/mode/', '/brightness/', '/sync', '/clear', '/status', '/timezone']):
            # Main page
            response_body = webpage()
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n{response_body}"
            
        elif 'GET /status' in request:
            # Status endpoint for AJAX updates
            current_time = get_current_time()
            time_str = f"{current_time[0]:02d}:{current_time[1]:02d}:{current_time[2]:02d}"
            response_body = f'{{"time": "{time_str}", "mode": "{display_mode}", "brightness": {brightness}, "clock_running": {clock_running}}}'
            response = f"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n\r\n{response_body}"
            
        elif 'GET /mode/' in request:
            # Change display mode
            if '/mode/binary' in request:
                display_mode = 'binary'
            elif '/mode/rainbow' in request:
                display_mode = 'rainbow'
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
            # Sync time
            if sync_time():
                response_body = "Time synchronized"
            else:
                response_body = "Time sync failed"
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\n{response_body}"
            
        elif 'GET /clear' in request:
            # Clear display
            clock.clear_display()
            response_body = "Display cleared"
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\n{response_body}"
            
        elif 'GET /stop' in request:
            # Stop everything and prepare for upload
            stop_everything()
            response_body = "System stopped - ready for upload"
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\n{response_body}"
            
        else:
            # 404 Not Found
            response_body = "Not Found"
            response = f"HTTP/1.1 404 Not Found\r\nContent-Type: text/plain\r\n\r\n{response_body}"
            
        client_socket.send(response.encode())
        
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
        
        # Auto-start clock display (infinite loop)
        print("🕐 Starting binary clock display...")
        print("   View at: http://{ip}")
        print("   Use web interface to control or stop")
        
        # Start infinite clock loop (can be stopped via web interface)
        try:
            global clock_running
            clock_running = True
            while clock_running:
                current_time = get_current_time()
                
                if display_mode == "binary":
                    clock.display_binary_time(current_time[0], current_time[1], current_time[2])
                elif display_mode == "rainbow":
                    clock.display_rainbow()
                    
                # Heartbeat
                if time.ticks_ms() % 2000 < 100:
                    onboard_led.toggle()
                    
                time.sleep(1)
        except KeyboardInterrupt:
            print("\nClock stopped by user (Ctrl+C)")
            stop_everything()
            
    else:
        print("WiFi failed - offline mode")
    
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