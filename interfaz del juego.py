

import tkinter as tk
from tkinter import ttk, messagebox
import serial, serial.tools.list_ports
import threading, random

FRASES = ['SOS','python','mike','HOLA MUNDO','TECO',
          'Once','PICO W','UPSIDE DOWN','STRANGER','WILL']

class PicoSerial:
    def __init__(self):
        self.ser = None; self.conectado = False

    def listar(self):
        return [p.device for p in serial.tools.list_ports.comports()]

    def conectar(self, puerto):
        try:
            self.ser = serial.Serial(puerto, 115200, timeout=1)
            self.conectado = True; return True
        except Exception as e: return str(e)

    def desconectar(self):
        if self.ser: self.ser.close()
        self.conectado = False

    def enviar(self, msg):
        if self.ser and self.conectado:
            self.ser.write((msg + '\r\n').encode())

    def leer(self, timeout=60):
        if not self.ser: return None
        self.ser.timeout = timeout
        try:
            l = self.ser.readline().decode(errors='ignore').strip()
            return l if l else None
        except: return None

    def flush(self):
        if self.ser: self.ser.reset_input_buffer()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('StrangerTEC Morse')
        self.resizable(False, False)
        self.configure(bg='#f0ece4')
        self.pico = PicoSerial()
        self._build()

    def _build(self):
        BG     = '#f0ece4'
        PANEL  = '#e8e2d8'
        FG     = '#2c2c2c'
        ACCENT = '#c0392b'
        MUTED  = '#888'
        ENTRY_BG = '#faf8f4'

        # ---- Titulo ----
        titulo = tk.Frame(self, bg=ACCENT, pady=10)
        titulo.pack(fill='x')
        tk.Label(titulo, text='StrangerTEC', font=('Georgia', 22, 'bold'),
                 bg=ACCENT, fg='white').pack()
        tk.Label(titulo, text='Traductor de Morse',
                 font=('Georgia', 10, 'italic'), bg=ACCENT, fg='#f5c6c6').pack()

        body = tk.Frame(self, bg=BG, padx=16, pady=10)
        body.pack(fill='both', expand=True)

        # ---- Conexion ----
        sec1 = tk.LabelFrame(body, text='Conexión', bg=BG, fg=MUTED,
                             font=('Georgia', 9), relief='groove', bd=1)
        sec1.pack(fill='x', pady=(0, 8))

        row = tk.Frame(sec1, bg=BG); row.pack(fill='x', padx=10, pady=8)

        tk.Label(row, text='Puerto:', bg=BG, fg=FG,
                 font=('Georgia', 10)).pack(side='left')
        self.cb = ttk.Combobox(row, width=9, state='readonly',
                               font=('Courier', 10))
        self.cb.pack(side='left', padx=(4, 2))
        self._refresh()

        tk.Button(row, text='↺', bg=PANEL, fg=FG, relief='flat', bd=1,
                  font=('Georgia', 10), cursor='hand2',
                  command=self._refresh).pack(side='left', padx=(0, 10))

        self.btn_con = tk.Button(row, text='Conectar', bg=ACCENT, fg='white',
                                 font=('Georgia', 10, 'bold'), relief='flat',
                                 padx=12, cursor='hand2', command=self._toggle_con)
        self.btn_con.pack(side='left')

        self.lbl_con = tk.Label(row, text='Sin conexión', bg=BG, fg=MUTED,
                                font=('Georgia', 9, 'italic'))
        self.lbl_con.pack(side='left', padx=10)

        # ---- Config ----
        sec2 = tk.LabelFrame(body, text='Configuración', bg=BG, fg=MUTED,
                             font=('Georgia', 9), relief='groove', bd=1)
        sec2.pack(fill='x', pady=(0, 8))

        cfg_row = tk.Frame(sec2, bg=BG); cfg_row.pack(fill='x', padx=10, pady=8)

        tk.Label(cfg_row, text='Velocidad:', bg=BG, fg=FG,
                 font=('Georgia', 10)).pack(side='left')
        self.var_u = tk.StringVar(value='A')
        tk.Radiobutton(cfg_row, text='A  (0.2s)', variable=self.var_u, value='A',
                       bg=BG, fg=FG, selectcolor=PANEL,
                       font=('Georgia', 10)).pack(side='left', padx=(6,2))
        tk.Radiobutton(cfg_row, text='B  (0.3s)', variable=self.var_u, value='B',
                       bg=BG, fg=FG, selectcolor=PANEL,
                       font=('Georgia', 10)).pack(side='left', padx=(0,20))

        tk.Label(cfg_row, text='Modo:', bg=BG, fg=FG,
                 font=('Georgia', 10)).pack(side='left')
        self.var_modo = tk.StringVar(value='LED')
        tk.Radiobutton(cfg_row, text='LEDs', variable=self.var_modo, value='LED',
                       bg=BG, fg=FG, selectcolor=PANEL,
                       font=('Georgia', 10)).pack(side='left', padx=(6,2))
        tk.Radiobutton(cfg_row, text='Buzzer', variable=self.var_modo, value='BUZZER',
                       bg=BG, fg=FG, selectcolor=PANEL,
                       font=('Georgia', 10)).pack(side='left')

        # ---- Frase ----
        sec3 = tk.LabelFrame(body, text='Frase a transmitir', bg=BG, fg=MUTED,
                             font=('Georgia', 9), relief='groove', bd=1)
        sec3.pack(fill='x', pady=(0, 8))

        frow = tk.Frame(sec3, bg=BG); frow.pack(fill='x', padx=10, pady=8)
        self.ent_frase = tk.Entry(frow, width=28, bg=ENTRY_BG, fg=ACCENT,
                                  insertbackground=ACCENT,
                                  font=('Courier', 13, 'bold'),
                                  relief='solid', bd=1)
        self.ent_frase.pack(side='left')
        self.ent_frase.insert(0, 'SOS')
        tk.Button(frow, text='Aleatoria', bg=PANEL, fg=FG,
                  font=('Georgia', 9), relief='flat', bd=1,
                  cursor='hand2', command=self._frase_rand).pack(side='left', padx=8)

        # ---- Respuestas ----
        sec4 = tk.LabelFrame(body, text='Respuestas', bg=BG, fg=MUTED,
                             font=('Georgia', 9), relief='groove', bd=1)
        sec4.pack(fill='x', pady=(0, 8))

        r1row = tk.Frame(sec4, bg=BG); r1row.pack(fill='x', padx=10, pady=(8,4))
        tk.Label(r1row, text='Turno 1 — Jugador A (teclado):',
                 bg=BG, fg=FG, font=('Georgia', 9)).pack(anchor='w')
        self.ent_r1 = tk.Entry(r1row, width=38, bg=ENTRY_BG, fg='#27ae60',
                               insertbackground='#27ae60',
                               font=('Courier', 12, 'bold'),
                               relief='solid', bd=1, state='disabled')
        self.ent_r1.pack(fill='x', pady=(2,0))

        r2row = tk.Frame(sec4, bg=BG); r2row.pack(fill='x', padx=10, pady=(4,8))
        tk.Label(r2row, text='Turno 2 — Jugador B (teclado):',
                 bg=BG, fg=FG, font=('Georgia', 9)).pack(anchor='w')
        self.ent_r2 = tk.Entry(r2row, width=38, bg=ENTRY_BG, fg='#e67e22',
                               insertbackground='#e67e22',
                               font=('Courier', 12, 'bold'),
                               relief='solid', bd=1, state='disabled')
        self.ent_r2.pack(fill='x', pady=(2,0))

        # ---- Boton iniciar ----
        self.btn_ini = tk.Button(body, text='▶  Iniciar partida',
                                 bg=ACCENT, fg='white',
                                 font=('Georgia', 12, 'bold'),
                                 relief='flat', pady=8, cursor='hand2',
                                 command=self._iniciar, state='disabled')
        self.btn_ini.pack(fill='x', pady=(0, 8))

        # ---- Estado ----
        self.lbl_est = tk.Label(body, text='Conecta el Pico para comenzar.',
                                bg=BG, fg=MUTED, font=('Georgia', 10, 'italic'),
                                wraplength=420, justify='center')
        self.lbl_est.pack(pady=(0, 6))

        # ---- Puntaje ----
        prow = tk.Frame(body, bg=PANEL, relief='solid', bd=1)
        prow.pack(fill='x', pady=(0, 8))
        self.lbl_pa = tk.Label(prow, text='Jugador A: —', bg=PANEL, fg='#27ae60',
                               font=('Georgia', 11, 'bold'), pady=6)
        self.lbl_pa.pack(side='left', expand=True)
        tk.Label(prow, text='|', bg=PANEL, fg='#ccc').pack(side='left')
        self.lbl_pb = tk.Label(prow, text='Jugador B: —', bg=PANEL, fg='#e67e22',
                               font=('Georgia', 11, 'bold'), pady=6)
        self.lbl_pb.pack(side='left', expand=True)

        # ---- Log ----
        sec5 = tk.LabelFrame(body, text='Log serial', bg=BG, fg=MUTED,
                             font=('Georgia', 9), relief='groove', bd=1)
        sec5.pack(fill='both', expand=True)

        self.txt = tk.Text(sec5, height=8, bg='#faf8f4', fg='#444',
                           font=('Courier', 9), relief='flat',
                           state='disabled', wrap='word')
        sb = tk.Scrollbar(sec5, command=self.txt.yview)
        self.txt.configure(yscrollcommand=sb.set)
        sb.pack(side='right', fill='y')
        self.txt.pack(fill='both', expand=True, padx=4, pady=4)

        tk.Button(body, text='Limpiar log', bg=PANEL, fg=MUTED,
                  font=('Georgia', 8), relief='flat', cursor='hand2',
                  command=self._limpiar).pack(pady=(4, 8))

    # --- Helpers ---
    def _refresh(self):
        ps = self.pico.listar()
        self.cb['values'] = ps
        if ps: self.cb.current(0)

    def _toggle_con(self):
        if self.pico.conectado:
            self.pico.desconectar()
            self.btn_con.config(text='Conectar', bg='#c0392b')
            self.lbl_con.config(text='Sin conexión', fg='#888')
            self.btn_ini.config(state='disabled')
        else:
            p = self.cb.get()
            if not p: messagebox.showerror('Error', 'Selecciona un puerto.'); return
            r = self.pico.conectar(p)
            if r is True:
                self.btn_con.config(text='Desconectar', bg='#555')
                self.lbl_con.config(text='✓ Conectado en ' + p, fg='#27ae60')
                self.btn_ini.config(state='normal')
                self._log('Conectado a ' + p)
            else:
                messagebox.showerror('Error', str(r))

    def _frase_rand(self):
        self.ent_frase.delete(0, tk.END)
        self.ent_frase.insert(0, random.choice(FRASES))

    def _log(self, msg):
        self.after(0, self._log_s, msg)

    def _log_s(self, msg):
        self.txt.config(state='normal')
        self.txt.insert(tk.END, msg + '\n')
        self.txt.see(tk.END)
        self.txt.config(state='disabled')

    def _estado(self, msg):
        self.after(0, lambda: self.lbl_est.config(text=msg))

    def _limpiar(self):
        self.txt.config(state='normal')
        self.txt.delete('1.0', tk.END)
        self.txt.config(state='disabled')

    def _habilitar(self, entry):
        self.after(0, lambda: (
            entry.config(state='normal'),
            entry.delete(0, tk.END),
            entry.focus_set()
        ))

    def _deshabilitar(self, entry):
        self.after(0, lambda: entry.config(state='disabled'))

    def _calc(self, original, respuesta):
        orig = original.upper().replace(' ', '')
        resp = respuesta.upper().replace(' ', '')
        ok = sum(1 for i in range(len(orig)) if i < len(resp) and orig[i] == resp[i])
        return ok, len(orig)

    def _esperar_enter(self, entry):
        resultado = [None]
        ev = threading.Event()
        def on_enter(e):
            resultado[0] = entry.get().strip().upper()
            entry.unbind('<Return>')
            ev.set()
        self.after(0, lambda: entry.bind('<Return>', on_enter))
        ev.wait()
        return resultado[0] or ''

    # --- Juego ---
    def _iniciar(self):
        frase = self.ent_frase.get().strip().upper()
        if not frase:
            messagebox.showwarning('Falta', 'Ingresa una frase.'); return
        self.btn_ini.config(state='disabled')
        self.after(0, lambda: (self.lbl_pa.config(text='Jugador A: —'),
                               self.lbl_pb.config(text='Jugador B: —')))
        threading.Thread(target=self._flujo, args=(frase,), daemon=True).start()

    def _flujo(self, frase):
        p = self.pico

        def enviar(msg):
            p.enviar(msg); self._log('>> ' + msg)

        def esperar(prefijo, timeout=300):
            while True:
                linea = p.leer(timeout)
                if linea is None:
                    self._log('!! Timeout: ' + prefijo); return None
                self._log('<< ' + linea)
                if linea.startswith(prefijo): return linea

        # Sincronizacion
        self._estado('Sincronizando con el Pico...')
        p.flush()
        enviar('START')

        if esperar('CMD:MODE_LOCAL', 15) is None:
            self._estado('Sin respuesta del Pico. Reconecta.')
            self.after(0, lambda: self.btn_ini.config(state='normal')); return

        # Config y frase
        enviar(f'CFG:UNIT={self.var_u.get()};MODO={self.var_modo.get()}')
        enviar(f'PHRASE:{frase}')
        if esperar('OK:PHRASE', 10) is None:
            self._estado('Error al enviar frase.')
            self.after(0, lambda: self.btn_ini.config(state='normal')); return

        # Turno 1
        self._estado('Turno 1 — El Pico está reproduciendo el Morse...')
        esperar('STATUS:DONE_PLAY', 300)

        self._estado('Turno 1 — Jugador B usando el botón físico...')
        sb = esperar('SCORE_B:', 300)
        pts_b1 = 0
        if sb:
            try: pts_b1 = int(sb.split(':')[1].split('/')[0])
            except: pass

        self._estado('Turno 1 — Jugador A: escribe tu respuesta (verde) y presiona Enter')
        self._habilitar(self.ent_r1)
        resp_a1 = self._esperar_enter(self.ent_r1)
        self._deshabilitar(self.ent_r1)

        pts_a1, total = self._calc(frase, resp_a1)
        enviar(f'SCORE_A:{pts_a1}/{total}')
        self.after(0, lambda: self.lbl_pa.config(text=f'Jugador A  T1: {pts_a1}/{total}'))
        self.after(0, lambda: self.lbl_pb.config(text=f'Jugador B  T1: {pts_b1}/{total}'))

        # Turno 2
        self._estado('Turno 2 — El Pico está reproduciendo el Morse...')
        esperar('TURNO:2', 15)
        esperar('STATUS:DONE_PLAY', 300)

        self._estado('Turno 2 — Jugador A usando el botón físico...')
        sa2 = esperar('SCORE_A2:', 300)
        pts_a2 = 0
        if sa2:
            try: pts_a2 = int(sa2.split(':')[1].split('/')[0])
            except: pass

        self._estado('Turno 2 — Jugador B: escribe tu respuesta (naranja) y presiona Enter')
        self._habilitar(self.ent_r2)
        resp_b2 = self._esperar_enter(self.ent_r2)
        self._deshabilitar(self.ent_r2)

        pts_b2, total = self._calc(frase, resp_b2)
        enviar(f'SCORE_B2:{pts_b2}/{total}')

        # Resultado
        esperar('TOTAL_A:', 10)
        esperar('TOTAL_B:', 10)
        gn = esperar('WINNER:', 10)
        gn = gn[7:] if gn else '?'

        ta = pts_a1 + pts_a2
        tb = pts_b1 + pts_b2
        self.after(0, lambda: self.lbl_pa.config(text=f'Jugador A: {ta}/{total*2}'))
        self.after(0, lambda: self.lbl_pb.config(text=f'Jugador B: {tb}/{total*2}'))

        if   gn == 'A': msg = f'Gana Jugador A   ({ta} vs {tb})'
        elif gn == 'B': msg = f'Gana Jugador B   ({tb} vs {ta})'
        else:           msg = f'Empate   ({ta} puntos cada uno)'

        self._estado(msg)
        self._log('=== ' + msg + ' ===')
        self.after(0, lambda: self.btn_ini.config(state='normal'))


if __name__ == '__main__':
    App().mainloop()
