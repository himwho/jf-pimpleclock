# Minimal DS3231 real-time-clock driver for MicroPython (JF-Clock board, U4 on I2C0 GP4/GP5).
# Stores local time (the same time the Pico's internal RTC holds).

DS3231_ADDR = 0x68


def _bcd2dec(v):
    return (v >> 4) * 10 + (v & 0x0F)


def _dec2bcd(v):
    return ((v // 10) << 4) | (v % 10)


class DS3231:
    def __init__(self, i2c, addr=DS3231_ADDR):
        self.i2c = i2c
        self.addr = addr

    def present(self):
        try:
            return self.addr in self.i2c.scan()
        except Exception:
            return False

    def lost_power(self):
        """True if the oscillator stopped (coin cell missing/flat), so the stored time is invalid."""
        status = self.i2c.readfrom_mem(self.addr, 0x0F, 1)[0]
        return bool(status & 0x80)

    def datetime(self):
        """Return (year, month, day, weekday, hour, minute, second), weekday 0=Monday."""
        d = self.i2c.readfrom_mem(self.addr, 0x00, 7)
        second = _bcd2dec(d[0] & 0x7F)
        minute = _bcd2dec(d[1] & 0x7F)
        if d[2] & 0x40:  # 12-hour mode
            hour = _bcd2dec(d[2] & 0x1F) % 12 + (12 if d[2] & 0x20 else 0)
        else:
            hour = _bcd2dec(d[2] & 0x3F)
        weekday = (d[3] & 0x07) - 1
        day = _bcd2dec(d[4] & 0x3F)
        month = _bcd2dec(d[5] & 0x1F)
        year = 2000 + _bcd2dec(d[6]) + (100 if d[5] & 0x80 else 0)
        return (year, month, day, weekday, hour, minute, second)

    def set_datetime(self, year, month, day, weekday, hour, minute, second):
        buf = bytes((
            _dec2bcd(second), _dec2bcd(minute), _dec2bcd(hour),
            (weekday % 7) + 1, _dec2bcd(day), _dec2bcd(month), _dec2bcd(year % 100),
        ))
        self.i2c.writeto_mem(self.addr, 0x00, buf)
        # clear the oscillator-stop flag so the time is marked valid
        status = self.i2c.readfrom_mem(self.addr, 0x0F, 1)[0]
        self.i2c.writeto_mem(self.addr, 0x0F, bytes((status & 0x7F,)))
