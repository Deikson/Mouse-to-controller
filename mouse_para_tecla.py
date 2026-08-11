import threading
import tkinter as tk
from pynput import mouse, keyboard
import time

keyboard_controller = keyboard.Controller()

ativo = False

# ================= CONFIGURAÇÃO VOLANTE 360° =================
GRAUS_TOTAIS = 360
MEIO_GIRO = GRAUS_TOTAIS / 2        # 180°
GRAUS_POR_PIXEL = 0.30              # AJUSTE CONFORME SEU VOLANTE
ZONA_MORTA_GRAUS = 2                # centro morto
# ============================================================

angulo_volante = 0.0   # -180° até +180°
ultima_pos_x = None

w_pressionado = False
s_pressionado = False

def aplicar_direcao():
    """
    Converte posição absoluta do volante em esterço no jogo
    """
    if abs(angulo_volante) < ZONA_MORTA_GRAUS:
        keyboard_controller.release('a')
        keyboard_controller.release('d')
        return

    # Normaliza de -1 a +1
    normalizado = angulo_volante / MEIO_GIRO
    normalizado = max(-1, min(1, normalizado))

    # Quanto mais vira, mais tempo segura
    tempo = abs(normalizado) * 0.09

    if normalizado < 0:
        keyboard_controller.press('a')
        time.sleep(tempo)
        keyboard_controller.release('a')
    else:
        keyboard_controller.press('d')
        time.sleep(tempo)
        keyboard_controller.release('d')

def on_move(x, y):
    global ultima_pos_x, angulo_volante

    if not ativo:
        ultima_pos_x = x
        return

    if ultima_pos_x is None:
        ultima_pos_x = x
        return

    delta_pixels = x - ultima_pos_x
    ultima_pos_x = x

    delta_graus = delta_pixels * GRAUS_POR_PIXEL
    angulo_volante += delta_graus

    # Limite físico 360°
    angulo_volante = max(-MEIO_GIRO, min(MEIO_GIRO, angulo_volante))

    aplicar_direcao()

def on_click(x, y, button, pressed):
    global w_pressionado, s_pressionado

    if not ativo:
        return

    if button == mouse.Button.left:
        if pressed and not w_pressionado:
            keyboard_controller.press('w')
            w_pressionado = True
        elif not pressed and w_pressionado:
            keyboard_controller.release('w')
            w_pressionado = False

    elif button == mouse.Button.right:
        if pressed and not s_pressionado:
            keyboard_controller.press('s')
            s_pressionado = True
        elif not pressed and s_pressionado:
            keyboard_controller.release('s')
            s_pressionado = False

# 🔘 Tecla I = centralizar volante
def on_press(key):
    global angulo_volante
    try:
        if key.char.lower() == 'i':
            angulo_volante = 0.0
    except:
        pass

def iniciar_listeners():
    mouse.Listener(on_move=on_move, on_click=on_click).start()
    keyboard.Listener(on_press=on_press).start()

def ativar():
    global ativo
    ativo = True
    status_label.config(text="Status: ATIVADO", fg="green")

def desativar():
    global ativo, angulo_volante
    ativo = False
    angulo_volante = 0.0

    for t in ['w', 's', 'a', 'd']:
        try:
            keyboard_controller.release(t)
        except:
            pass

    status_label.config(text="Status: DESATIVADO", fg="red")

def alternar():
    if ativo:
        desativar()
    else:
        ativar()

# ---------------- INTERFACE ---------------- #

janela = tk.Tk()
janela.title("Volante Caseiro – 360° Real")
janela.geometry("420x320")
janela.resizable(False, False)

tk.Label(
    janela,
    text="Volante Caseiro 360° (posição real)",
    font=("Arial", 12, "bold")
).pack(pady=10)

status_label = tk.Label(
    janela,
    text="Status: DESATIVADO",
    fg="red",
    font=("Arial", 11)
)
status_label.pack()

tk.Button(
    janela,
    text="Ativar / Desativar",
    font=("Arial", 11),
    width=30,
    command=alternar
).pack(pady=10)

tk.Label(
    janela,
    text=(
        "360° reais (±180°)\n"
        "Mouse = volante\n"
        "Clique esquerdo: acelerar (W)\n"
        "Clique direito: frear (S)\n"
        "Tecla I: centralizar volante"
    ),
    font=("Arial", 9)
).pack(pady=10)

threading.Thread(target=iniciar_listeners, daemon=True).start()
janela.mainloop()
