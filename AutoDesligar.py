import tkinter as tk
from tkinter import messagebox
import os
import sys
import threading
from PIL import Image
import pystray
from winotify import Notification, audio

tempo_restante = 0
timer_ativo = False
icone_bandeja = None

# Timer

def resource_path(relative_path):
    """Retorna o caminho absoluto para o recurso, seja no exe ou no .py"""
    try:
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

def formatar_tempo(segundos):
    h = segundos // 3600
    m = (segundos % 3600) // 60
    s = segundos % 60
    return f"{h:02d}:{m:02d}:{s:02d}"

def atualizar_label():
    if timer_ativo:
        lbl_status.config(text="Timer: Ligado")
    else:
        lbl_status.config(text="Timer: Desligado")
    lbl_tempo.config(text=formatar_tempo(tempo_restante))

def atualizar_tempo():
    global tempo_restante, timer_ativo
    if timer_ativo and tempo_restante > 0:
        tempo_restante -= 1
        atualizar_label()
        if tempo_restante in [1800, 600, 60]:
            notificar_tempo(tempo_restante)
        root.after(1000, atualizar_tempo)
    elif tempo_restante == 0 and timer_ativo:
        desligar_pc()

def iniciar_timer():
    global timer_ativo
    if tempo_restante <= 0:
        return
    if not timer_ativo:
        timer_ativo = True
        atualizar_label()
        toast = Notification(app_id="AutoDesligar", title="Timer iniciado")
        toast.set_audio(audio.Default, loop=False)
        toast.show()
        atualizar_tempo()

def parar_timer():
    global timer_ativo, tempo_restante
    timer_ativo = False
    tempo_restante = 0
    atualizar_label()
    toast = Notification(app_id="AutoDesligar", title="Timer cancelado", msg="O desligamento foi interrompido.")
    toast.set_audio(audio.Default, loop=False)
    toast.show()

def adicionar_tempo(minutos):
    global tempo_restante
    tempo_restante += minutos * 60
    iniciar_timer()

def adicionar_minutos():
    try:
        minutos = int(entry_minutos.get())
        if minutos > 0:
            adicionar_tempo(minutos)
        entry_minutos.delete(0, tk.END)
    except ValueError:
        messagebox.showwarning("Erro", "Digite um número válido de minutos.")

def desligar_pc():
    global timer_ativo
    timer_ativo = False
    atualizar_label()
    os.system("shutdown /s /t 1")
    toast = Notification(app_id="AutoDesligar", title="Desligando...")
    toast.set_audio(audio.Default, loop=False)
    toast.show()

# Icone na bandeja

def ao_fechar():
    global icone_bandeja
    if timer_ativo:
        root.withdraw()
    else:
        try:
            icone_bandeja.stop()
        except:
            pass
        root.destroy()
        sys.exit()

def criar_icone_bandeja():
    global icone_bandeja
    image = Image.open(resource_path("relogio.ico"))

    def mostrar_janela(icon, item=None):
        root.after(0, root.deiconify)

    def sair(icon, item):
        global timer_ativo
        timer_ativo = False
        try:
            icon.stop()
        except:
            pass
        try:
            root.after(0, root.destroy)
        except:
            pass
        sys.exit()

    icone_bandeja = pystray.Icon(
        "Timer",
        image,
        "AutoDesligar",
        menu=pystray.Menu(
            pystray.MenuItem("Abrir", mostrar_janela),
            pystray.MenuItem("Sair", sair)
        )
    )
    icone_bandeja.on_activate = mostrar_janela
    icone_bandeja.run()

# Notificação

def notificar_tempo(segundos):
    if segundos == 1800:
        msg = "Faltam 30 minutos para o desligamento."
    elif segundos == 600:
        msg = "Faltam 10 minutos para o desligamento."
    elif segundos == 60:
        msg = "⚠ Falta 1 minuto! O PC será desligado em breve."
        root.deiconify()
        root.attributes('-topmost', 1)
        root.update()
        root.after(1000, lambda: root.attributes('-topmost', 0))
    else:
        return
    toast = Notification(app_id="AutoDesligar", title="Aviso Timer", msg=msg)
    toast.set_audio(audio.Default, loop=False)
    toast.show()


# ---------------- Interface ----------------
root = tk.Tk()
root.protocol("WM_DELETE_WINDOW", ao_fechar)
root.title("AutoDesligar")
root.geometry("360x380")
root.resizable(False, False)
root.configure(bg="#1e1e1e")
root.iconbitmap(resource_path("relogio.ico"))

threading.Thread(target=criar_icone_bandeja, daemon=True).start()

# Labels
lbl_status = tk.Label(root, text="Timer: Desligado", font=("Segoe UI", 14), bg="#1e1e1e", fg="#aaaaaa")
lbl_status.pack(pady=(20, 5))

lbl_tempo = tk.Label(root, text="00:00:00", font=("Segoe UI", 40, "bold"), bg="#1e1e1e", fg="#00ffa5")
lbl_tempo.pack(pady=(0, 30))

# Botão de parar timer
btn_parar = tk.Button(root, text="Parar Timer", bg="#ff4d6d", fg="#ffffff",
                      font=("Segoe UI", 12, "bold"), bd=0, relief="flat",
                      activebackground="#ff7080", activeforeground="#ffffff", command=parar_timer)
btn_parar.pack(pady=(0, 20), ipadx=20, ipady=10)

# Botões automáticos
frame_auto = tk.Frame(root, bg="#1e1e1e")
frame_auto.pack(pady=5)

btn_styles = [
    ("1 Hora", 60, "#4d79ff"),
    ("30 Min", 30, "#ff704d"),
    ("10 Min", 10, "#ffa64d"),
    ("1 Min", 1, "#ffff4d")
]

for i, (text, mins, color) in enumerate(btn_styles):
    btn = tk.Button(frame_auto, text=text, bg=color, fg="#000000" if color == "#ffff4d" else "#ffffff",
                    font=("Segoe UI", 10, "bold"), bd=0, relief="flat",
                    activebackground=color, activeforeground="#ffffff" if color != "#ffff4d" else "#000000",
                    command=lambda m=mins: adicionar_tempo(m))
    btn.grid(row=0, column=i, padx=5, ipadx=10, ipady=8, sticky="nsew")

# Entrada manual
frame_manual = tk.Frame(root, bg="#1e1e1e")
frame_manual.pack(pady=20)

entry_minutos = tk.Entry(frame_manual, width=10, font=("Segoe UI", 12), justify="center", bg="#2e2e2e", fg="#ffffff", bd=0)
entry_minutos.pack(side=tk.LEFT, padx=(0, 10), ipady=8)

btn_minutos = tk.Button(frame_manual, text="Adicionar Minutos", bg="#1abc9c", fg="#ffffff",
                        font=("Segoe UI", 10, "bold"), bd=0, relief="flat",
                        activebackground="#33d9b2", activeforeground="#ffffff",
                        command=adicionar_minutos)
btn_minutos.pack(side=tk.LEFT, ipadx=10, ipady=8)

root.mainloop()
