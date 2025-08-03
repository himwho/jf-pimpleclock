#!/usr/bin/env python3
"""
Complete flash erase utility for Pico W
This script helps completely erase the Pico W flash memory
"""

import os
import sys
import time

def check_bootsel_mode():
    """Check if Pico W is in BOOTSEL mode"""
    bootsel_paths = [
        "/Volumes/RPI-RP2",  # macOS
        "/media/*/RPI-RP2",  # Linux
    ]
    
    for path in bootsel_paths:
        if os.path.exists(path):
            return path
    return None

def complete_erase():
    """Complete erase process"""
    print("🧹 Complete Pico W Flash Erase")
    print("=" * 40)
    
    # Check if in BOOTSEL mode
    bootsel_path = check_bootsel_mode()
    if not bootsel_path:
        print("❌ Pico W not found in BOOTSEL mode")
        print()
        print("📋 Instructions:")
        print("1. Disconnect USB cable from Pico W")
        print("2. Hold BOOTSEL button on Pico W")
        print("3. Connect USB cable while holding BOOTSEL")
        print("4. Release BOOTSEL button")
        print("5. Pico W should appear as RPI-RP2 drive")
        print()
        print("Then run this script again.")
        return False
    
    print(f"✅ Found Pico W at: {bootsel_path}")
    
    # Check for flash nuke file
    flash_nuke_url = "https://datasheets.raspberrypi.com/soft/flash_nuke.uf2"
    flash_nuke_file = "flash_nuke.uf2"
    
    if not os.path.exists(flash_nuke_file):
        print(f"📥 Downloading flash nuke from Raspberry Pi...")
        try:
            import urllib.request
            urllib.request.urlretrieve(flash_nuke_url, flash_nuke_file)
            print(f"✅ Downloaded {flash_nuke_file}")
        except Exception as e:
            print(f"❌ Download failed: {e}")
            print()
            print("🔧 Manual alternative:")
            print(f"1. Download: {flash_nuke_url}")
            print(f"2. Save as: {flash_nuke_file}")
            print("3. Run this script again")
            return False
    
    # Step 1: Flash nuke
    print()
    print("🔥 Step 1: Complete flash erase...")
    try:
        import shutil
        nuke_dest = os.path.join(bootsel_path, "flash_nuke.uf2")
        shutil.copy2(flash_nuke_file, nuke_dest)
        print("✅ Flash nuke copied to Pico W")
        print("⏳ Waiting for device to erase and reboot...")
        time.sleep(10)
    except Exception as e:
        print(f"❌ Flash nuke failed: {e}")
        return False
    
    # Step 2: Wait for BOOTSEL mode again
    print()
    print("🔄 Step 2: Waiting for device to re-enter BOOTSEL mode...")
    print("(You may need to manually put it back in BOOTSEL mode)")
    
    for i in range(30):
        bootsel_path = check_bootsel_mode()
        if bootsel_path:
            break
        time.sleep(1)
        if i % 5 == 0:
            print(f"   Still waiting... ({30-i}s remaining)")
    
    if not bootsel_path:
        print("❌ Device did not re-enter BOOTSEL mode")
        print("💡 Manually put device back in BOOTSEL mode, then run: make flash")
        return False
    
    # Step 3: Flash MicroPython
    print()
    print("🐍 Step 3: Installing MicroPython firmware...")
    micropython_file = "RPI_PICO_W-20250415-v1.25.0.uf2"
    
    if not os.path.exists(micropython_file):
        print(f"❌ MicroPython firmware not found: {micropython_file}")
        print("💡 Run: make download-firmware")
        return False
    
    try:
        import shutil
        mp_dest = os.path.join(bootsel_path, micropython_file)
        shutil.copy2(micropython_file, mp_dest)
        print("✅ MicroPython firmware installed")
        print("⏳ Waiting for device to reboot with clean MicroPython...")
        time.sleep(10)
    except Exception as e:
        print(f"❌ MicroPython install failed: {e}")
        return False
    
    print()
    print("🎉 Complete erase and reflash successful!")
    print("📂 Flash memory is now completely clean")
    print("⚡ Ready for fresh upload: make upload")
    return True

if __name__ == "__main__":
    success = complete_erase()
    if success:
        print()
        print("🚀 Next steps:")
        print("   make upload     # Upload your files")
        print("   make monitor    # Watch it start")
        sys.exit(0)
    else:
        sys.exit(1)