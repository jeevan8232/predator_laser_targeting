import machine
import utime

# --- 1. HARDWARE PINS ---
pir_l = machine.Pin(12, machine.Pin.IN) 
pir_c = machine.Pin(13, machine.Pin.IN) 
pir_r = machine.Pin(14, machine.Pin.IN) 

trig = machine.Pin(17, machine.Pin.OUT)
echo = machine.Pin(16, machine.Pin.IN)

l_top = machine.Pin(19, machine.Pin.OUT)
l_left = machine.Pin(20, machine.Pin.OUT)
l_right = machine.Pin(21, machine.Pin.OUT)
lasers = [l_top, l_left, l_right]

pan = machine.PWM(machine.Pin(15))
tilt = machine.PWM(machine.Pin(18))
pan.freq(50)
tilt.freq(50)

# --- 2. CORE FUNCTIONS ---
def set_servo(servo, angle):
    """Maps 0-180 degrees to PWM signals."""
    angle = max(10, min(170, angle)) # Safety limits
    duty = int((angle / 180 * 6554) + 1638)
    servo.duty_u16(duty)

def get_distance():
    """Precision microsecond ultrasonic reading."""
    trig.low(); utime.sleep_us(2)
    trig.high(); utime.sleep_us(10)
    trig.low()
    
    timeout_us = 30000 
    start = utime.ticks_us()
    
    while echo.value() == 0:
        if utime.ticks_diff(utime.ticks_us(), start) > timeout_us: return 999
    signaloff = utime.ticks_us()
    
    while echo.value() == 1:
        if utime.ticks_diff(utime.ticks_us(), signaloff) > timeout_us: return 999
    signalon = utime.ticks_us()
    
    return (utime.ticks_diff(signalon, signaloff) * 0.0343) / 2

def dramatic_lock_animation():
    """Cinematic Tri-Laser sequence."""
    l_top.value(1); utime.sleep(0.3)
    l_right.value(1); utime.sleep(0.3)
    l_left.value(1); utime.sleep(0.3)
    
    for _ in range(4): # Spin effect
        l_top.value(1); l_right.value(0); l_left.value(0); utime.sleep(0.08)
        l_top.value(0); l_right.value(1); l_left.value(0); utime.sleep(0.08)
        l_top.value(0); l_right.value(0); l_left.value(1); utime.sleep(0.08)
        
    for l in lasers: l.value(1) # Solid Lock

# --- 3. RADAR TRACKING LOGIC ---
def precision_radar_sweep(start_angle, end_angle, servo_motor):
    """Sweeps a sector to find the edges of an object and returns the center."""
    step = 3 if start_angle < end_angle else -3 
    edge_1, edge_2 = None, None
    end_bound = end_angle + (1 if step > 0 else -1)
    
    for angle in range(start_angle, end_bound, step):
        set_servo(servo_motor, angle)
        utime.sleep(0.04) # Let physical vibrations settle
        
        if get_distance() < 150: # Ignore objects past 150cm
            if edge_1 is None: edge_1 = angle 
            edge_2 = angle     
            
    if edge_1 is not None and edge_2 is not None:
        return (edge_1 + edge_2) // 2
    return None

def execute_hunter_sequence(trigger_side):
    """Manages the X and Y coordinate acquisition."""
    set_servo(tilt, 90); utime.sleep(0.2)
    
    if trigger_side == "CENTER": pan_center = precision_radar_sweep(50, 130, pan)
    elif trigger_side == "LEFT": pan_center = precision_radar_sweep(90, 10, pan)
    else: pan_center = precision_radar_sweep(90, 170, pan)
        
    if pan_center is not None:
        set_servo(pan, pan_center)
        utime.sleep(0.3) 
        tilt_center = precision_radar_sweep(70, 110, tilt)
        if tilt_center is not None:
            set_servo(tilt, tilt_center)
            return True
    return False

# --- 4. MAIN SENTRY LOOP ---
set_servo(pan, 90); set_servo(tilt, 90)
for l in lasers: l.value(0)
utime.sleep(1)

while True:
    trigger_side = None
    if pir_c.value() == 1: trigger_side = "CENTER"
    elif pir_l.value() == 1: trigger_side = "LEFT"
    elif pir_r.value() == 1: trigger_side = "RIGHT"
    
    if trigger_side is not None:
        l_top.value(1); utime.sleep(0.1); l_top.value(0) # Wake up pulse
        
        if execute_hunter_sequence(trigger_side):
            dramatic_lock_animation()
            utime.sleep(3) 
            
        for l in lasers: l.value(0)
        
        utime.sleep(1.5) # Reassess perimeter
        if pir_l.value() == 0 and pir_c.value() == 0 and pir_r.value() == 0:
            set_servo(pan, 90); set_servo(tilt, 90)
            utime.sleep(1)

    utime.sleep(0.1)
