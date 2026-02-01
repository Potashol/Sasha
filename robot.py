import time
from Arm_Lib import Arm_Device
import cv2
import numpy as np
import time
import ipywidgets.widgets as widgets
from IPython.display import display
import time
from Arm_Lib import Arm_Device
import cv2
import numpy as np
import math
import ipywidgets.widgets as widgets
from IPython.display import display

Arm = Arm_Device()
time.sleep(.1)


# ------------------ ARM ------------------

def arm_clamp_block(enable):
    if enable == 0:
        Arm.Arm_serial_servo_write(6, 60, 400)
    else:
        Arm.Arm_serial_servo_write(6, 140, 400)
    time.sleep(.5)


def arm_move(p, s_time=500):
    for i in range(5):
        id = i + 1
        if id == 5:
            time.sleep(.1)
            Arm.Arm_serial_servo_write(id, p[i], int(s_time*1.2))
        else:
            Arm.Arm_serial_servo_write(id, p[i], s_time)
        time.sleep(.01)

    time.sleep(s_time/1000)


def arm_move_up():
    Arm.Arm_serial_servo_write(2, 90, 1500)
    Arm.Arm_serial_servo_write(3, 90, 1500)
    Arm.Arm_serial_servo_write(4, 90, 1500)
    time.sleep(.1)


def moving(angle):

    p_mould = [90, 130, 0, 0, 90]
    p_top = [90, 80, 70, 50, 270]

    p_Green = [180, 66, 20, 29, 270]
    p_layer_2 = [90, 60, 22, 40, angle]

    arm_move(p_top, 1000)
    arm_move(p_layer_2, 1000)

    arm_clamp_block(1)

    arm_move(p_top, 1000)
    arm_move(p_Green, 1000)

    arm_clamp_block(0)

    arm_move_up()
    arm_move(p_mould, 1100)


def moving(angle):
    p_mould = [90, 130, 0, 0, 90]
    p_top = [90, 80, 70, 50, 270]

    p_Green = [180, 66, 20, 29, 270]
    p_layer_2 = [90, 60, 22, 40, angle]
    
    
    # p_layer_2 = [90, 60, 22, 40, 180] left
    # p_layer_2 = [90, 60, 22, 40, 110] rigth
    # p_layer_2 = [90, 60, 22, 40, 270] прямо
    # p_layer_2 = [90, 60, 22, 40, 190] перпендикулярно
    
    arm_move(p_top, 1000)
    arm_move(p_layer_2, 1000)
    arm_clamp_block(1)

    arm_move(p_top, 1000)
    arm_move(p_Green, 1000)
    arm_clamp_block(0)

    time.sleep(.1)

    arm_move_up()
    arm_move(p_mould, 1100)


p_mould = [90, 130, 0, 0, 90]

arm_clamp_block(0)
arm_move(p_mould, 1000)
time.sleep(1)

# ------------------ DETECTOR ------------------

def detect_cylinder(frame):

    lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)

    clahe = cv2.createCLAHE(2.0, (8, 8))
    l = clahe.apply(l)

    _, mask = cv2.threshold(l, 200, 255, cv2.THRESH_BINARY)

    kernel = np.ones((7,7), np.uint8)

    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, 2)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, 2)

    edges = cv2.Canny(mask, 50, 150)

    lines = cv2.HoughLinesP(
        edges,
        1,
        np.pi/180,
        80,
        minLineLength=80,
        maxLineGap=15
    )

    best_line = None
    max_len = 0

    if lines is not None:

        for line in lines:

            x1, y1, x2, y2 = line[0]

            length = math.hypot(x2-x1, y2-y1)

            if length > max_len:
                max_len = length
                best_line = (x1,y1,x2,y2)

    result = frame.copy()
    angle = None

    if best_line is not None:

        x1,y1,x2,y2 = best_line

        cv2.line(
            result,
            (x1,y1),
            (x2,y2),
            (0,255,0),
            3
        )

        angle = math.degrees(
            math.atan2(y2-y1, x2-x1)
        )

    return angle, result, mask, edges


image_widget = widgets.Image(format='jpeg', width=640, height=480)
display(image_widget)


def bgr8_to_jpeg(img):
    return bytes(cv2.imencode('.jpg', img)[1])



cap = cv2.VideoCapture(0)

cap.set(cv2.CAP_PROP_FRAME_WIDTH, 600)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 500)
cap.set(cv2.CAP_PROP_AUTOFOCUS, 0)
cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)

search_enabled = True


try:

    while True:

        ret, frame = cap.read()

        if not ret:
            continue


        if search_enabled:

            angle, draw, mask, edges = detect_cylinder(frame)

            if angle is not None:

                print("Угол:", round(angle,2))
                if angle < 0:
                    angle += 180

                if 85 < angle < 95:
                    moving(270)

                elif angle >= 95:
                    moving(120)

                elif angle < 85:
                    moving(180)
                else:
                    moving(190)
                search_enabled = False
                print("Захват выполнен")

            else:
                print("Цилиндр не найден")

                draw = frame.copy()

        image_widget.value = bgr8_to_jpeg(draw)
        time.sleep(0.02)


except KeyboardInterrupt:
    print("Stopped")


cap.release()
del Arm  
