import machine, time, utime, sys, select

# ===================== PINES =====================
PIN_F1=0; PIN_F2=1; PIN_F3=2
PIN_BUZZER=4; PIN_BOTON=16
PIN_SW_S2=17; PIN_SW_S1=18
PIN_SR2_DAT=19; PIN_SR1_DAT=26; PIN_SR_CLK=27

# ===================== CODIGO MORSE =====================
MORSE = {
    'A':'.-',   'B':'-...', 'C':'-.-.', 'D':'-..',
    'E':'.',    'F':'..-.', 'G':'--.',  'H':'....',
    'I':'..',   'J':'.---', 'K':'-.-',  'L':'.-..',
    'M':'--',   'N':'-.',   'O':'---',  'P':'.--.',
    'Q':'--.-', 'R':'.-.',  'S':'...',  'T':'-',
    'U':'..-',  'V':'...-', 'W':'.--',  'X':'-..-',
    'Y':'-.--', 'Z':'--..',
    '1':'.----','2':'..---','3':'...--','4':'....-',
    '5':'.....','6':'-....','7':'--...','8':'---..',
    '9':'----.','0':'-----',
    '+':'.-.-.','-':'-....-'
}
MORSE_INV = {v:k for k,v in MORSE.items()}

# ===================== MAPA DE LEDs =====================
# 74HC164 pines de salida y su bit correspondiente:
#   QA=Pin3  -> bit0   QB=Pin4  -> bit1
#   QC=Pin5  -> bit2   QD=Pin6  -> bit3
#   QE=Pin10 -> bit4   QF=Pin11 -> bit5
#   QG=Pin12 -> bit6   QH=Pin13 -> bit7
#
# Cableado segun esquema fisico:
#   R1: A->Pin3(b0), C->Pin4(b1), E->Pin5(b2), G->Pin6(b3),
#       I->Pin13(b7), K->Pin11(b5)
#   R2: M->Pin3(b0), O->Pin4(b1), Q->Pin5(b2), S->Pin6(b3),
#       U->Pin13(b7), W->Pin12(b6), Y->Pin11(b5)

# Diccionario: letra -> (pin_fila, byte_R1, byte_R2)
LED_MAP = {
    # Fila 1 (F1=GP0) - Registro R1
    'A': (PIN_F1, 0b00000001, 0x00),  # Pin3  = bit0
    'C': (PIN_F1, 0b00000010, 0x00),  # Pin4  = bit1
    'E': (PIN_F1, 0b00000100, 0x00),  # Pin5  = bit2
    'G': (PIN_F1, 0b00001000, 0x00),  # Pin6  = bit3
    'I': (PIN_F1, 0b10000000, 0x00),  # Pin13 = bit7
    'K': (PIN_F1, 0b00100000, 0x00),  # Pin11 = bit5

    # Fila 1 (F1=GP0) - Registro R2
    'M': (PIN_F1, 0x00, 0b00000001),  # Pin3  = bit0
    'O': (PIN_F1, 0x00, 0b00000010),  # Pin4  = bit1
    'Q': (PIN_F1, 0x00, 0b00000100),  # Pin5  = bit2
    'S': (PIN_F1, 0x00, 0b00001000),  # Pin6  = bit3
    'U': (PIN_F1, 0x00, 0b10000000),  # Pin13 = bit7
    'W': (PIN_F1, 0x00, 0b01000000),  # Pin12 = bit6
    'Y': (PIN_F1, 0x00, 0b00100000),  # Pin11 = bit5

    # Fila 2 (F2=GP1) - mismos pines fisicos, distinta fila
    'B': (PIN_F2, 0b00000001, 0x00),
    'D': (PIN_F2, 0b00000010, 0x00),
    'F': (PIN_F2, 0b00000100, 0x00),
    'H': (PIN_F2, 0b00001000, 0x00),
    'J': (PIN_F2, 0b10000000, 0x00),
    'L': (PIN_F2, 0b00100000, 0x00),

    'N': (PIN_F2, 0x00, 0b00000001),
    'P': (PIN_F2, 0x00, 0b00000010),
    'R': (PIN_F2, 0x00, 0b00000100),
    'T': (PIN_F2, 0x00, 0b00001000),
    'V': (PIN_F2, 0x00, 0b10000000),
    'X': (PIN_F2, 0x00, 0b01000000),
    'Z': (PIN_F2, 0x00, 0b00100000),

    # Fila 3 (F3=GP2) - numeros y signos
    '0': (PIN_F3, 0b00000001, 0x00),
    '1': (PIN_F3, 0b00000010, 0x00),
    '2': (PIN_F3, 0b00000100, 0x00),
    '3': (PIN_F3, 0b00001000, 0x00),
    '4': (PIN_F3, 0b10000000, 0x00),
    '5': (PIN_F3, 0b00100000, 0x00),
    '6': (PIN_F3, 0x00, 0b00000001),
    '7': (PIN_F3, 0x00, 0b00000010),
    '8': (PIN_F3, 0x00, 0b00000100),
    '9': (PIN_F3, 0x00, 0b00001000),
    '-': (PIN_F3, 0x00, 0b10000000),
    '+': (PIN_F3, 0x00, 0b01000000),
}

# ===================== HARDWARE =====================
_f1  = machine.Pin(PIN_F1,  machine.Pin.OUT, value=0)
_f2  = machine.Pin(PIN_F2,  machine.Pin.OUT, value=0)
_f3  = machine.Pin(PIN_F3,  machine.Pin.OUT, value=0)
_fp  = {PIN_F1:_f1, PIN_F2:_f2, PIN_F3:_f3}

sr1d = machine.Pin(PIN_SR1_DAT, machine.Pin.OUT, value=0)
sr2d = machine.Pin(PIN_SR2_DAT, machine.Pin.OUT, value=0)
sclk = machine.Pin(PIN_SR_CLK,  machine.Pin.OUT, value=0)

boton = machine.Pin(PIN_BOTON, machine.Pin.IN, machine.Pin.PULL_DOWN)
sw_s1 = machine.Pin(PIN_SW_S1, machine.Pin.IN, machine.Pin.PULL_DOWN)
sw_s2 = machine.Pin(PIN_SW_S2, machine.Pin.IN, machine.Pin.PULL_DOWN)

buzzer = machine.PWM(machine.Pin(PIN_BUZZER))
buzzer.duty_u16(0)

# ===================== LEDs =====================
def _sr(r1, r2):
    """Envia 8 bits a R1 y R2 en paralelo. MSB primero."""
    for i in range(7, -1, -1):
        sr1d.value((r1 >> i) & 1)
        sr2d.value((r2 >> i) & 1)
        sclk.value(1); utime.sleep_us(2)
        sclk.value(0); utime.sleep_us(2)

def leds_apagar():
    _f1.value(0); _f2.value(0); _f3.value(0)
    _sr(0x00, 0x00)

def leds_todos_on():
    _f1.value(1); _f2.value(1); _f3.value(1)
    _sr(0xFF, 0xFF)

def led_char(ch):
    """Enciende fila + columna del caracter segun mapa fisico."""
    leds_apagar()
    ch = ch.upper()
    if ch in LED_MAP:
        pin, r1, r2 = LED_MAP[ch]
        _fp[pin].value(1)
        _sr(r1, r2)

def leds_parpadear(n=3, t=0.1):
    for _ in range(n):
        leds_todos_on(); time.sleep(t)
        leds_apagar();   time.sleep(t)

# ===================== BUZZER =====================
def buzzer_on():
    buzzer.freq(700)
    buzzer.duty_u16(32768)

def buzzer_off():
    buzzer.duty_u16(0)

# ===================== ESTADO GLOBAL =====================
unidad = 0.2
_seed  = utime.ticks_ms()

def _rand(n):
    global _seed
    _seed ^= utime.ticks_us()
    _seed  = ((_seed >> 1) | ((_seed ^ (_seed >> 2)) << 15)) & 0xFFFF
    return _seed % n

# ===================== SERIAL =====================
def serial_enviar(msg):
    sys.stdout.write(msg + '\r\n')

def serial_recibir(timeout_ms=10000):
    inicio = utime.ticks_ms(); linea = ''
    while utime.ticks_diff(utime.ticks_ms(), inicio) < timeout_ms:
        r,_,_ = select.select([sys.stdin],[],[],0.05)
        if r:
            c = sys.stdin.read(1)
            if c in ('\n','\r'):
                if linea: return linea.strip()
            else: linea += c
    return linea.strip() if linea else None

def serial_recibir_indefinido():
    linea = ''
    while True:
        r,_,_ = select.select([sys.stdin],[],[],0.05)
        if r:
            c = sys.stdin.read(1)
            if c in ('\n','\r'):
                if linea: return linea.strip()
            else: linea += c

# ===================== REPRODUCCION MORSE =====================
def reproducir_frase(frase, modo_led=True):
    """
    modo_led=True  -> LED parpadea en Morse, buzzer APAGADO
    modo_led=False -> Buzzer suena en Morse, LEDs APAGADOS
    """
    buzzer_off()
    leds_apagar()

    palabras = frase.upper().split(' ')
    for wi, palabra in enumerate(palabras):
        for ci, ch in enumerate(palabra):
            if ch not in MORSE:
                continue

            codigo = MORSE[ch]

            if modo_led:
                for idx, s in enumerate(codigo):
                    led_char(ch)
                    time.sleep(unidad if s == '.' else unidad * 3)
                    leds_apagar()
                    if idx < len(codigo) - 1:
                        time.sleep(unidad)
            else:
                for idx, s in enumerate(codigo):
                    buzzer_on()
                    time.sleep(unidad if s == '.' else unidad * 3)
                    buzzer_off()
                    if idx < len(codigo) - 1:
                        time.sleep(unidad)

            if ci < len(palabra) - 1:
                time.sleep(unidad * 2)

        if wi < len(palabras) - 1:
            time.sleep(unidad * 6)

    buzzer_off()
    leds_apagar()

# ===================== LECTURA MORSE =====================
def leer_morse():
    resultado = []; seq = []
    umbral_raya = unidad * 1.5
    gap_char    = unidad * 3
    gap_palabra = unidad * 7
    gap_fin     = unidad * 10

    def volcar():
        if seq:
            s = ''.join(seq)
            if s in MORSE_INV: resultado.append(MORSE_INV[s])
            seq.clear()

    t_soltar = utime.ticks_ms(); activo = True
    while activo:
        while not boton.value():
            if utime.ticks_diff(utime.ticks_ms(), t_soltar) / 1000.0 >= gap_fin:
                volcar(); activo = False; break
            utime.sleep_ms(10)
        if not activo: break

        silencio = utime.ticks_diff(utime.ticks_ms(), t_soltar) / 1000.0
        if seq:
            if   silencio >= gap_palabra: volcar(); resultado.append(' ')
            elif silencio >= gap_char:    volcar()

        t_ini = utime.ticks_ms()
        buzzer_on()
        while boton.value(): utime.sleep_ms(5)
        dur = utime.ticks_diff(utime.ticks_ms(), t_ini) / 1000.0
        buzzer_off()
        t_soltar = utime.ticks_ms()

        seq.append('.' if dur < umbral_raya else '-')
        s = ''.join(seq)
        if s in MORSE_INV: led_char(MORSE_INV[s])
        else:              leds_apagar()

    leds_apagar()
    return ''.join(resultado).strip()

# ===================== PUNTAJE =====================
def calcular_puntaje(original, respuesta):
    orig = original.upper().replace(' ','')
    resp = respuesta.upper().replace(' ','')
    ok   = sum(1 for i in range(len(orig)) if i < len(resp) and orig[i] == resp[i])
    return ok, len(orig)

# ===================== FRASES =====================
FRASES = ['SOS','python','mike','HOLA MUNDO','TECO',
          'Once','PICO W','UPSIDE DOWN','STRANGER','WILL']

def frase_aleatoria():
    return FRASES[_rand(len(FRASES))]

# ===================== MODO LOCAL =====================
def juego_local():
    global unidad

    serial_enviar('READY:ESPERANDO_START')
    while True:
        msg = serial_recibir_indefinido()
        if msg == 'START':
            break

    serial_enviar('CMD:MODE_LOCAL')

    cfg = serial_recibir(10000)
    modo_led = True
    if cfg and cfg.startswith('CFG:'):
        for p in cfg[4:].split(';'):
            if p.startswith('UNIT='):
                unidad = 0.2 if p[5:].strip() == 'A' else 0.3
            if p.startswith('MODO='):
                modo_led = (p[5:].strip() != 'BUZZER')

    msg   = serial_recibir(10000)
    frase = msg[7:].strip().upper() if (msg and msg.startswith('PHRASE:')) else frase_aleatoria()
    serial_enviar(f'OK:PHRASE:{frase}')

    # ---- TURNO 1 ----
    serial_enviar('TURNO:1')
    serial_enviar('STATUS:PLAYING')
    reproducir_frase(frase, modo_led)
    serial_enviar('STATUS:DONE_PLAY')

    serial_enviar('STATUS:WAITING_B')
    leds_parpadear(2, 0.15)
    resp_b1      = leer_morse()
    pts_b1,total = calcular_puntaje(frase, resp_b1)
    serial_enviar(f'RESPONSE_B:{resp_b1}')
    serial_enviar(f'SCORE_B:{pts_b1}/{total}')

    msg = serial_recibir(120000)
    pts_a1 = 0
    if msg and msg.startswith('SCORE_A:'):
        try: pts_a1 = int(msg.split(':')[1].split('/')[0])
        except: pass

    # ---- TURNO 2 ----
    serial_enviar('TURNO:2')
    serial_enviar('STATUS:PLAYING')
    reproducir_frase(frase, modo_led)
    serial_enviar('STATUS:DONE_PLAY')

    serial_enviar('STATUS:WAITING_A')
    leds_parpadear(2, 0.15)
    resp_a2      = leer_morse()
    pts_a2,total = calcular_puntaje(frase, resp_a2)
    serial_enviar(f'RESPONSE_A:{resp_a2}')
    serial_enviar(f'SCORE_A2:{pts_a2}/{total}')

    msg = serial_recibir(120000)
    pts_b2 = 0
    if msg and msg.startswith('SCORE_B2:'):
        try: pts_b2 = int(msg.split(':')[1].split('/')[0])
        except: pass

    total_a = pts_a1 + pts_a2
    total_b = pts_b1 + pts_b2
    serial_enviar(f'TOTAL_A:{total_a}/{total*2}')
    serial_enviar(f'TOTAL_B:{total_b}/{total*2}')

    if   total_a > total_b: ganador = 'A'
    elif total_b > total_a: ganador = 'B'
    else:                   ganador = 'EMPATE'
    serial_enviar(f'WINNER:{ganador}')
    leds_parpadear(5 if ganador == 'EMPATE' else 3, 0.1)

# ===================== MAIN =====================
def main():
    for dur in (0.4, 0.2, 0.1):
        leds_todos_on(); time.sleep(dur)
        leds_apagar();   time.sleep(dur / 2)
    serial_enviar('BOOT:STRANGERTEC_READY')

    while True:
        try:
            if sw_s1.value() == 0:
                juego_local()
            else:
                serial_enviar('CMD:MODE_VERSUS')
                serial_enviar('ERROR:VERSUS_NO_IMPLEMENTADO')
                time.sleep(2)
        except Exception as e:
            serial_enviar(f'ERROR:{type(e).__name__}:{e}')
            leds_apagar()
            buzzer_off()
        time.sleep(0.5)

main()

