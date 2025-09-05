"""
Simple LED test for Pimple Pink Binary Clock
"""
import time
import machine
import neopixel
from machine import Pin

# Configuration
NEOPIXEL_PIN = 2
NUM_PIXELS = 10

# Dual pin configuration
NEOPIXEL_PIN_1 = 2  # First strip - 4 LEDs
NEOPIXEL_PIN_2 = 3  # Second strip - 6 LEDs
NUM_PIXELS_1 = 4
NUM_PIXELS_2 = 6

# Colors
PINK = (255, 20, 147)  # Pimple Pink
GREEN = (0, 255, 25)   # Accent Green
OFF = (0, 0, 0)

# Initialize NeoPixels
np = neopixel.NeoPixel(Pin(NEOPIXEL_PIN), NUM_PIXELS)
onboard_led = Pin("LED", Pin.OUT)

# Initialize dual pin NeoPixels
np1 = neopixel.NeoPixel(Pin(NEOPIXEL_PIN_1), NUM_PIXELS_1)
np2 = neopixel.NeoPixel(Pin(NEOPIXEL_PIN_2), NUM_PIXELS_2)

def clear_all():
    """Clear all LEDs"""
    for i in range(NUM_PIXELS):
        np[i] = OFF
    np.write()

def test_individual_leds():
    """Test each LED individually"""
    print("🔍 Testing individual LEDs...")
    clear_all()
    
    for i in range(NUM_PIXELS):
        print(f"LED {i}")
        np[i] = PINK
        np.write()
        time.sleep(0.2)
        np[i] = OFF
        np.write()
        time.sleep(0.1)

def test_all_pink():
    """Test all LEDs pink"""
    print("💖 All LEDs pink...")
    for i in range(NUM_PIXELS):
        np[i] = PINK
    np.write()
    time.sleep(2)

def test_all_green():
    """Test all LEDs green"""
    print("💚 All LEDs green...")
    for i in range(NUM_PIXELS):
        np[i] = GREEN
    np.write()
    time.sleep(2)

def heartbeat_test():
    """Heartbeat pattern"""
    print("❤️  Heartbeat test...")
    for i in range(NUM_PIXELS):
        # Pulse LED
        onboard_led.on()
        
        # Pulse LED
        np[i] = PINK
        np.write()
        time.sleep(0.1)
        
        onboard_led.off()
        np[i] = OFF
        np.write()
        time.sleep(0.4)

def clear_dual_pins():
    """Clear all LEDs on both pins"""
    for i in range(NUM_PIXELS_1):
        np1[i] = OFF
    for i in range(NUM_PIXELS_2):
        np2[i] = OFF
    np1.write()
    np2.write()

def test_hardware_connection():
    """Test basic hardware connection for dual pins"""
    print("🔌 Testing hardware connections...")
    
    # Test Pin 1 - Light up first LED bright white
    print(f"  Testing Pin 1 (GPIO {NEOPIXEL_PIN_1}) - First LED bright white")
    try:
        np1[0] = (255, 255, 255)  # Bright white
        np1.write()
        time.sleep(2)
        np1[0] = OFF
        np1.write()
        print("    Pin 1 test complete")
    except Exception as e:
        print(f"    Pin 1 error: {e}")
    
    time.sleep(0.5)
    
    # Test Pin 2 - Light up first LED bright white
    print(f"  Testing Pin 2 (GPIO {NEOPIXEL_PIN_2}) - First LED bright white")
    try:
        np2[0] = (255, 255, 255)  # Bright white
        np2.write()
        time.sleep(2)
        np2[0] = OFF
        np2.write()
        print("    Pin 2 test complete")
    except Exception as e:
        print(f"    Pin 2 error: {e}")
    
    clear_dual_pins()

def test_dual_pin_individual():
    """Test each LED individually on both pins"""
    print("🔍 Testing dual pin LEDs individually...")
    print(f"  Pin 1 (GPIO {NEOPIXEL_PIN_1}): {NUM_PIXELS_1} LEDs")
    print(f"  Pin 2 (GPIO {NEOPIXEL_PIN_2}): {NUM_PIXELS_2} LEDs")
    clear_dual_pins()
    
    # Test first strip (4 LEDs)
    print("  Testing Pin 1 LEDs (4 LEDs)...")
    for i in range(NUM_PIXELS_1):
        print(f"    Pin 1 LED {i}")
        try:
            np1[i] = PINK
            np1.write()
            time.sleep(0.3)
            np1[i] = OFF
            np1.write()
            time.sleep(0.1)
        except Exception as e:
            print(f"    Error with Pin 1 LED {i}: {e}")
    
    # Test second strip (6 LEDs)
    print("  Testing Pin 2 LEDs (6 LEDs)...")
    for i in range(NUM_PIXELS_2):
        print(f"    Pin 2 LED {i}")
        try:
            np2[i] = GREEN
            np2.write()
            time.sleep(0.3)
            np2[i] = OFF
            np2.write()
            time.sleep(0.1)
        except Exception as e:
            print(f"    Error with Pin 2 LED {i}: {e}")

def test_dual_pin_patterns():
    """Test various patterns on dual pins"""
    print("🎨 Testing dual pin patterns...")
    clear_dual_pins()
    
    # Pattern 1: All pink on pin 1, all green on pin 2
    print("  Pattern 1: Pin 1 Pink, Pin 2 Green")
    for i in range(NUM_PIXELS_1):
        np1[i] = PINK
    for i in range(NUM_PIXELS_2):
        np2[i] = GREEN
    np1.write()
    np2.write()
    time.sleep(2)
    
    clear_dual_pins()
    time.sleep(0.5)
    
    # Pattern 2: Alternating on/off between pins
    print("  Pattern 2: Alternating pins")
    for cycle in range(3):
        # Pin 1 on, Pin 2 off
        for i in range(NUM_PIXELS_1):
            np1[i] = PINK
        for i in range(NUM_PIXELS_2):
            np2[i] = OFF
        np1.write()
        np2.write()
        time.sleep(0.5)
        
        # Pin 1 off, Pin 2 on
        for i in range(NUM_PIXELS_1):
            np1[i] = OFF
        for i in range(NUM_PIXELS_2):
            np2[i] = GREEN
        np1.write()
        np2.write()
        time.sleep(0.5)
    
    clear_dual_pins()
    time.sleep(0.5)
    
    # Pattern 3: Wave effect across both pins
    print("  Pattern 3: Wave effect")
    for wave in range(2):
        # Wave from pin 1 to pin 2
        for i in range(NUM_PIXELS_1):
            clear_dual_pins()
            np1[i] = PINK
            np1.write()
            time.sleep(0.2)
        
        for i in range(NUM_PIXELS_2):
            clear_dual_pins()
            np2[i] = GREEN
            np2.write()
            time.sleep(0.2)
    
    clear_dual_pins()

def run_dual_pin_tests():
    """Run all dual pin tests"""
    print("🎯 Dual Pin LED Tests")
    print("=" * 40)
    print(f"Pin {NEOPIXEL_PIN_1}: {NUM_PIXELS_1} LEDs")
    print(f"Pin {NEOPIXEL_PIN_2}: {NUM_PIXELS_2} LEDs")
    print("=" * 40)
    
    try:
        # Start with hardware connection test
        test_hardware_connection()
        time.sleep(1)
        
        test_dual_pin_individual()
        time.sleep(1)
        
        test_dual_pin_patterns()
        time.sleep(1)
                
        print("✅ Dual pin tests complete!")
        
    except Exception as e:
        print(f"❌ Dual pin test error: {e}")
        clear_dual_pins()

def main():
    """Run all LED tests"""
    print("🎨 Pimple Pink Binary Clock - LED Test")
    print("=" * 40)

    try:
        # print("\n🔸 Running Single Pin Tests...")
        # # Original test sequence
        # test_all_pink()
        # clear_all()
        # time.sleep(0.5)
        
        # test_all_green()
        # clear_all()
        # time.sleep(0.5)
        
        # test_individual_leds()
        # clear_all()
        # time.sleep(0.5)
        
        # heartbeat_test()
        # clear_all()
        
        # print("✅ Single pin tests complete!")
        # time.sleep(2)
        
        print("\n🔸 Running Dual Pin Tests...")
        run_dual_pin_tests()
        
        print("\n🎉 All LED tests complete!")
        
    except Exception as e:
        print(f"❌ LED test error: {e}")
        clear_all()
        clear_dual_pins()

# Convenience functions for direct testing
def test_dual_pins_only():
    """Run only dual pin tests - useful for focused testing"""
    run_dual_pin_tests()

def test_single_pin_only():
    """Run only original single pin tests"""
    print("🔸 Running Single Pin Tests...")
    try:
        test_all_pink()
        clear_all()
        time.sleep(0.5)
        
        test_all_green()
        clear_all()
        time.sleep(0.5)
        
        test_individual_leds()
        clear_all()
        time.sleep(0.5)
        
        heartbeat_test()
        clear_all()
        
        print("✅ Single pin tests complete!")
        
    except Exception as e:
        print(f"❌ Single pin test error: {e}")
        clear_all()

if __name__ == "__main__":
    main()
    
# To run just dual pin tests, uncomment the next line:
# test_dual_pins_only()

# Quick test - uncomment to test if you have LEDs on GPIO 3:
# def quick_gpio3_test():
#     print("Quick GPIO 3 test...")
#     test_strip = neopixel.NeoPixel(Pin(3), 1)
#     test_strip[0] = (255, 255, 255)
#     test_strip.write()
#     time.sleep(2)
#     test_strip[0] = (0, 0, 0)
#     test_strip.write()
# 
# quick_gpio3_test() 