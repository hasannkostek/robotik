"""
Hareket Kontrolcusu - Canli Varlik Simulasyonu
===============================================
Bu controller, Zone 1'deki bir "insan" / "canli varlik" simule eder.
Robot yerinde ileri-geri sallanarak kameranin hareket algilamasini saglar.
"""

import math
from controller import Robot

TIME_STEP = 32

robot = Robot()

left_motor  = robot.getDevice("left wheel motor")
right_motor = robot.getDevice("right wheel motor")

left_motor.setPosition(float("inf"))
right_motor.setPosition(float("inf"))
left_motor.setVelocity(0.0)
right_motor.setVelocity(0.0)

print("[CANLI VARLIK] Hareket simulasyonu basliyor - Zone 1'de hareket var!")

t = 0.0
while robot.step(TIME_STEP) != -1:
    t += TIME_STEP / 1000.0
    # Yerinde ileri-geri sallanma (donme hareketi)
    speed = 3.0 * math.sin(t * 2.5)
    left_motor.setVelocity(speed)
    right_motor.setVelocity(-speed)
