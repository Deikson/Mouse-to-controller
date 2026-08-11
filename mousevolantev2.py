import pyvjoy
from pynput import mouse, keyboard
import threading
import time
import tkinter as tk

# =========================
# vJoy
# =========================
j = pyvjoy.VJoyDevice(1)
VJOY_CENTER = 16384

# =========================
# Volante 720°
# =========================
MAX_DEGREES = 360.0
steering_deg = 0.0

active = False

# =========================
# Ajustáveis pelo HUD
# =========================
sensitivity = 0.35
return_speed = 120.0
deadzone_deg = 1.0
curve_exp = 1.8

right_mouse_key_name = "space"   # tecla padrão

RETURN_DELAY = 20

lock = threading.Lock()
keyboard_controller = keyboard.Controller()

last_mouse_x = None
last_move_time = 0

# =========================
# Funções auxiliares
# =========================
def clamp(v, minv, maxv):
    return max(minv, min(maxv, v))

def degrees_to_vjoy(deg):
    if abs(deg) < deadzone_deg:
        deg = 0.0

    norm = abs(deg) / MAX_DEGREES
    norm = norm ** curve_exp

    sign = 1 if deg >= 0 else -1
    return int(VJOY_CENTER + sign * norm * VJOY_CENTER)

def get_key_from_name(name):
    name = name.lower().strip()

    special_keys = {
        "space": keyboard.Key.space,
        "shift": keyboard.Key.shift,
        "ctrl": keyboard.Key.ctrl,
        "alt": keyboard.Key.alt,
        "tab": keyboard.Key.tab,
        "enter": keyboard.Key.enter,
        "esc": keyboard.Key.esc,
        "backspace": keyboard.Key.backspace
    }

    if name in special_keys:
        return special_keys[name]

    if len(name) == 1:
        return name

    return keyboard.Key.space  # fallback

# =========================
# Mouse callbacks
# =========================
def on_move(x, y):
    global steering_deg, last_mouse_x, last_move_time
    if not active:
        return

    last_move_time = time.time()

    if last_mouse_x is None:
        last_mouse_x = x
        return

    dx = x - last_mouse_x
    last_mouse_x = x

    with lock:
        steering_deg += dx * sensitivity
        steering_deg = clamp(steering_deg, -MAX_DEGREES, MAX_DEGREES)

def on_click(x, y, button, pressed):
    if not active:
        return

    # Acelerar
    if button == mouse.Button.left:
        j.set_button(1, pressed)

    # Botão direito → tecla configurável
    elif button == mouse.Button.right:
        key = get_key_from_name(right_mouse_key_name)
        if pressed:
            keyboard_controller.press(key)
        else:
            keyboard_controller.release(key)

# =========================
# Teclado
# =========================
def on_key_press(key):
    global steering_deg
    try:
        if key.char.lower() == 'i':
            with lock:
                steering_deg = 0.0
    except:
        pass

# =========================
# Loop principal
# =========================
def update_loop():
    global steering_deg
    last_time = time.time()

    while True:
        if active:
            with lock:
                now = time.time()
                dt = now - last_time
                last_time = now

                if now - last_move_time > RETURN_DELAY:
                    if steering_deg > 0:
                        steering_deg -= return_speed * dt
                        if steering_deg < 0:
                            steering_deg = 0
                    elif steering_deg < 0:
                        steering_deg += return_speed * dt
                        if steering_deg > 0:
                            steering_deg = 0

                steering_deg = clamp(steering_deg, -MAX_DEGREES, MAX_DEGREES)
                j.set_axis(pyvjoy.HID_USAGE_X, degrees_to_vjoy(steering_deg))

        time.sleep(0.01)

# =========================
# HUD
# =========================
def toggle_active():
    global active, last_mouse_x
    active = not active
    last_mouse_x = None
    status_label.config(
        text="ATIVO (720°)" if active else "DESATIVADO",
        fg="green" if active else "red"
    )

def center_steering():
    global steering_deg
    with lock:
        steering_deg = 0.0

def update_right_mouse_key():
    global right_mouse_key_name
    right_mouse_key_name = key_entry.get()

root = tk.Tk()
root.title("Mouse → Volante 720°")
root.geometry("360x580")
root.resizable(False, False)

tk.Label(root, text="Volante Virtual 720°", font=("Arial", 14, "bold")).pack(pady=8)

status_label = tk.Label(root, text="DESATIVADO", fg="red", font=("Arial", 12))
status_label.pack(pady=5)

tk.Button(root, text="Ativar / Desativar", command=toggle_active, width=34).pack(pady=6)
tk.Button(root, text="Centralizar Volante (I)", command=center_steering, width=34).pack(pady=6)

tk.Label(root, text="Sensibilidade").pack()
tk.Scale(root, from_=0.1, to=1.0, resolution=0.05, orient="horizontal",
         command=lambda v: globals().update(sensitivity=float(v))
).pack(fill="x", padx=20)

tk.Label(root, text="Retorno ao centro").pack()
tk.Scale(root, from_=30, to=300, orient="horizontal",
         command=lambda v: globals().update(return_speed=float(v))
).pack(fill="x", padx=20)

tk.Label(root, text="Zona morta").pack()
tk.Scale(root, from_=0.0, to=5.0, resolution=0.1, orient="horizontal",
         command=lambda v: globals().update(deadzone_deg=float(v))
).pack(fill="x", padx=20)

tk.Label(root, text="Curva do volante").pack()
tk.Scale(root, from_=1.0, to=3.0, resolution=0.1, orient="horizontal",
         command=lambda v: globals().update(curve_exp=float(v))
).pack(fill="x", padx=20)

# Tecla configurável
tk.Label(root, text="Tecla do botão direito do mouse").pack(pady=(10, 0))
key_entry = tk.Entry(root, justify="center")
key_entry.insert(0, right_mouse_key_name)
key_entry.pack(pady=4)

tk.Button(root, text="Aplicar tecla", command=update_right_mouse_key).pack(pady=4)

tk.Label(
    root,
    text="Mouse Esq = Acelerar\nMouse Dir = Tecla configurável\nI = Centralizar volante",
    font=("Arial", 9)
).pack(pady=12)

# =========================
# Threads
# =========================
threading.Thread(target=update_loop, daemon=True).start()
mouse.Listener(on_move=on_move, on_click=on_click).start()
keyboard.Listener(on_press=on_key_press).start()

root.mainloop()
