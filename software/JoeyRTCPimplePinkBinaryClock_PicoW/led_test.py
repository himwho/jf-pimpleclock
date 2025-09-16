"""
LED Test Mode Module for Pimple Pink Binary Clock
Extracted from main.py to reduce memory usage on Pico W
"""

import time
from config import NUM_PIXELS, COLORS

# LED test mode state
led_test_mode = False
led_states = [(0, 0, 0)] * NUM_PIXELS  # RGB values for each LED
led_test_brightness = 50  # Test mode brightness (0-100)

class LEDTestController:
    """Controller for LED test mode functionality"""
    
    def __init__(self, neopixel_strip, read_dimmer_func, get_total_brightness_func):
        """
        Initialize LED test controller
        
        Args:
            neopixel_strip: The NeoPixel strip object
            read_dimmer_func: Function to read dimmer brightness
            get_total_brightness_func: Function to get total brightness
        """
        self.np = neopixel_strip
        self.read_dimmer_brightness = read_dimmer_func
        self.get_total_brightness = get_total_brightness_func
        
    def display_led_test(self):
        """Display LEDs in test mode with individual control"""
        global led_states, led_test_brightness
        
        # Read dimmer pin to update max brightness
        self.read_dimmer_brightness()
        
        # Get max brightness from dimmer
        max_brightness = getattr(self.read_dimmer_brightness, 'max_brightness', 100)
        
        # Apply test brightness and dimmer to each LED
        for i in range(NUM_PIXELS):
            if i < len(led_states):
                r, g, b = led_states[i]
                # Apply test brightness percentage
                r = int(r * led_test_brightness / 100)
                g = int(g * led_test_brightness / 100)
                b = int(b * led_test_brightness / 100)
                # Apply dimmer max brightness
                r = int(r * max_brightness / 100)
                g = int(g * max_brightness / 100)
                b = int(b * max_brightness / 100)
                self.np[i] = (r, g, b)
            else:
                self.np[i] = (0, 0, 0)
        self.np.write()
    
    def set_led_color(self, led_index, r, g, b):
        """Set individual LED color"""
        global led_states
        
        if 0 <= led_index < NUM_PIXELS:
            led_states[led_index] = (r, g, b)
            self.display_led_test()
            return True
        return False
    
    def set_all_leds(self, r, g, b):
        """Set all LEDs to the same color"""
        global led_states
        
        for i in range(NUM_PIXELS):
            led_states[i] = (r, g, b)
        self.display_led_test()
    
    def clear_all_leds(self):
        """Turn off all LEDs"""
        self.set_all_leds(0, 0, 0)
    
    def set_brightness(self, brightness):
        """Set LED test brightness (0-100)"""
        global led_test_brightness
        
        led_test_brightness = max(1, min(100, brightness))
        self.display_led_test()
        return led_test_brightness
    
    def get_brightness(self):
        """Get current LED test brightness"""
        return led_test_brightness
    
    def get_led_states(self):
        """Get current LED states"""
        return led_states.copy()
    
    def test_led_pink(self, led_index=0):
        """Test a specific LED with pink color"""
        return self.set_led_color(led_index, 255, 20, 147)

def get_led_test_web_ui():
    """Generate LED test mode web UI HTML"""
    return """<div id="lc" class="hide">
<div class="s"><h3 style="color:#ff6600">LED Test Mode</h3>
<div class="grid">
<button class="led" id="l0" onclick="tl(0)">0</button>
<button class="led" id="l1" onclick="tl(1)">1</button>
<button class="led" id="l2" onclick="tl(2)">2</button>
<button class="led" id="l3" onclick="tl(3)">3</button>
<button class="led" id="l4" onclick="tl(4)">4</button>
<button class="led" id="l5" onclick="tl(5)">5</button>
<button class="led" id="l6" onclick="tl(6)">6</button>
<button class="led" id="l7" onclick="tl(7)">7</button>
<button class="led" id="l8" onclick="tl(8)">8</button>
<button class="led" id="l9" onclick="tl(9)">9</button>
</div>
<p>RGB: <input type="number" id="r" min="0" max="255" value="255" style="width:50px"> <input type="number" id="g" min="0" max="255" value="20" style="width:50px"> <input type="number" id="b" min="0" max="255" value="147" style="width:50px"></p>
<div>
<div class="cp" style="background:rgb(255,20,147)" onclick="sp(255,20,147)"></div>
<div class="cp" style="background:rgb(255,0,0)" onclick="sp(255,0,0)"></div>
<div class="cp" style="background:rgb(0,255,0)" onclick="sp(0,255,0)"></div>
<div class="cp" style="background:rgb(0,0,255)" onclick="sp(0,0,255)"></div>
<div class="cp" style="background:rgb(255,255,255)" onclick="sp(255,255,255)"></div>
</div>
<div class="c">
<button onclick="sa(255,20,147)">All Pink</button>
<button onclick="sa(255,255,255)">All White</button>
<button onclick="sa(0,0,0)">All Off</button>
</div>
<p><label>LED Brightness: <input type="range" min="1" max="100" value="50" onchange="s('led_brightness/'+this.value)"></label></p>
</div>
</div>"""

def get_led_test_javascript():
    """Generate LED test mode JavaScript functions"""
    return """function tl(i){const b=document.getElementById('l'+i);const a=b.classList.contains('on');if(a){s('led/'+i+'/0/0/0');b.classList.remove('on');b.style.backgroundColor='#000'}else{const r=document.getElementById('r').value||255;const g=document.getElementById('g').value||20;const bl=document.getElementById('b').value||147;s('led/'+i+'/'+r+'/'+g+'/'+bl);b.classList.add('on');b.style.backgroundColor='rgb('+r+','+g+','+bl+')'}}
function sa(r,g,b){for(let i=0;i<10;i++){s('led/'+i+'/'+r+'/'+g+'/'+b);const bt=document.getElementById('l'+i);if(r===0&&g===0&&b===0){bt.classList.remove('on');bt.style.backgroundColor='#000'}else{bt.classList.add('on');bt.style.backgroundColor='rgb('+r+','+g+','+b+')'}}}
function sp(r,g,b){document.getElementById('r').value=r;document.getElementById('g').value=g;document.getElementById('b').value=b}"""

def handle_led_test_request(request, led_controller):
    """
    Handle LED test related web requests
    
    Args:
        request: HTTP request string
        led_controller: LEDTestController instance
        
    Returns:
        tuple: (handled, response_body, response_headers)
    """
    global led_test_mode
    
    if 'GET /mode/led_test' in request:
        # Enable LED test mode
        led_test_mode = True
        return True, "Mode changed to led_test", "text/plain"
    
    elif 'GET /led/' in request:
        # Control individual LED: /led/INDEX/R/G/B
        try:
            parts = request.split('/')
            if len(parts) >= 6:
                led_index = int(parts[2])
                r = max(0, min(255, int(parts[3])))
                g = max(0, min(255, int(parts[4])))
                b_part = parts[5].split()[0] if parts[5].split() else parts[5]
                b = max(0, min(255, int(b_part)))
                
                if led_controller.set_led_color(led_index, r, g, b):
                    return True, "OK", "text/plain"
                else:
                    return True, f"Invalid LED index: {led_index} (max: {NUM_PIXELS-1})", "text/plain"
            else:
                return True, "Invalid format. Use: /led/INDEX/R/G/B", "text/plain"
        except Exception as e:
            return True, f"Error: {e}", "text/plain"
    
    elif 'GET /led_brightness/' in request:
        # Change LED test brightness
        try:
            parts = request.split('/')
            for i, part in enumerate(parts):
                if part == 'led_brightness' and i + 1 < len(parts):
                    brightness_value = int(parts[i + 1].split()[0])
                    new_brightness = led_controller.set_brightness(brightness_value)
                    return True, "OK", "text/plain"
        except Exception as e:
            return True, f"Error: {e}", "text/plain"
    
    elif 'GET /test_led' in request:
        # Simple LED test endpoint
        try:
            if led_controller.test_led_pink(0):
                return True, "LED 0 set to pink - check your strip!", "text/plain"
            else:
                return True, "LED test failed", "text/plain"
        except Exception as e:
            return True, f"LED test failed: {e}", "text/plain"
    
    # Request not handled by this module
    return False, None, None

def get_mode_state():
    """Get current LED test mode state"""
    return {
        'led_test_mode': led_test_mode,
        'led_test_brightness': led_test_brightness,
        'led_states': led_states.copy()
    }

def set_mode_state(mode_active):
    """Set LED test mode state"""
    global led_test_mode
    led_test_mode = mode_active
