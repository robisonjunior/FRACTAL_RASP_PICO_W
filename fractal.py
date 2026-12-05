from machine import Pin, SPI, ADC, PWM, freq
from st7796 import ST7796
import micropython
import time
import math

# Overclock seguro do RP2040 para 250 MHz
freq(250_000_000)

# Mantem LED1 RGB (GP12) apagado
Pin(12, Pin.OUT, value=0)
led_d1 = Pin(16, Pin.OUT, value=0)
led_d2 = Pin(17, Pin.OUT, value=0)

buzzer = PWM(Pin(13))
buzzer.duty_u16(0)

def bip(f=1600, ms=25):
    buzzer.freq(f)
    buzzer.duty_u16(15000)
    time.sleep_ms(ms)
    buzzer.duty_u16(0)

# Display ST7796S a 62.5 MHz
spi = SPI(0, baudrate=62_500_000, polarity=0, phase=0, sck=Pin(2), mosi=Pin(3), miso=Pin(4))
tft = ST7796(spi, cs=Pin(5), dc=Pin(6), rst=Pin(7))

joy_x = ADC(Pin(26))
joy_y = ADC(Pin(27))
joy_sw = Pin(22, Pin.IN, Pin.PULL_UP)
btn1 = Pin(15, Pin.IN, Pin.PULL_UP)  # Alterna modo de animacao (Morfose <-> Zoom infinito)
btn2 = Pin(14, Pin.IN, Pin.PULL_UP)  # Troca paleta de cores

# Resolucao interna 106x160 -> expandida 3x para preencher 318x480 a alta taxa de quadros
W, H = 106, 160
mapa_iter = bytearray(W * H)
linha_buf = bytearray(320 * 2)

@micropython.viper
def calcular_julia_dinamico(buf: ptr8, x0: int, y0: int, dx: int, dy: int, max_it: int, jx: int, jy: int):
    idx: int = 0
    cy: int = y0
    for _ in range(160):
        cx: int = x0
        for _ in range(106):
            zr: int = cx
            zi: int = cy
            it: int = 0
            while it < max_it:
                zr2: int = (zr * zr) >> 12
                zi2: int = (zi * zi) >> 12
                if zr2 + zi2 > 16384:
                    break
                zi = ((zr * zi) >> 11) + jy
                zr = zr2 - zi2 + jx
                it += 1

            buf[idx] = 63 if it == max_it else ((it * 2) % 63)
            idx += 1
            cx += dx
        cy += dy

@micropython.viper
def expandir_linha_3x(src: ptr8, dst: ptr8, pal: ptr8, offset: int):
    s_idx: int = offset
    d_idx: int = 0
    for _ in range(106):
        c: int = src[s_idx] << 1
        hi: int = pal[c]
        lo: int = pal[c + 1]
        # Triplica cada pixel horizontalmente (106 * 3 = 318 px)
        dst[d_idx] = hi
        dst[d_idx + 1] = lo
        dst[d_idx + 2] = hi
        dst[d_idx + 3] = lo
        dst[d_idx + 4] = hi
        dst[d_idx + 5] = lo
        s_idx += 1
        d_idx += 6

def gerar_paleta(tema=0, shift=0):
    pal = bytearray(64 * 2)
    for i in range(63):
        t = ((i + shift) % 63) / 63.0 * 6.283185
        if tema == 0:    # Neon Psicodelico
            r = int((math.sin(t) * 0.5 + 0.5) * 31)
            g = int((math.sin(t + 2.094) * 0.5 + 0.5) * 63)
            b = int((math.sin(t + 4.188) * 0.5 + 0.5) * 31)
        elif tema == 1:  # Plasma Eletrico
            r = int((math.sin(t * 2.0) * 0.5 + 0.5) * 31)
            g = int((math.cos(t) * 0.5 + 0.5) * 45)
            b = int((math.sin(t + 1.57) * 0.5 + 0.5) * 31)
        else:            # Fogo / Lava
            v = (i + shift) % 63
            r = min(31, v)
            g = max(0, min(63, (v - 18) * 2))
            b = max(0, min(31, (v - 42) * 2))
        cor = (r << 11) | (g << 5) | b
        pal[i * 2] = (cor >> 8) & 0xFF
        pal[i * 2 + 1] = cor & 0xFF
    # Interior do fractal (agora colorido escuro pulsante em vez de preto morto)
    pal[126] = 0x08
    pal[127] = 0x21
    return pal

def desenhar_quadro(paleta):
    tft.set_window(0, 0, 319, 479)
    tft.dc(1)
    tft.cs(0)
    for y in range(160):
        expandir_linha_3x(mapa_iter, linha_buf, paleta, y * 106)
        # Triplica cada linha verticalmente (160 * 3 = 480 px)
        spi.write(linha_buf)
        spi.write(linha_buf)
        spi.write(linha_buf)
    tft.cs(1)

angulo = 0.0
fase_cor = 0
tema = 0
modo_zoom_auto = False
zoom = 1.0
zoom_dir = 1.04

print("Fractal em metamorfose ativa! BTN1 = Zoom continuo | BTN2 = Cores | Joystick = Distorcao manual")

while True:
    ESCALA = 4096

    # Le joystick para somar distorcao manual ao movimento automatico
    offset_jx = ((joy_y.read_u16() - 32768) / 32768.0) * 0.35
    offset_jy = ((joy_x.read_u16() - 32768) / 32768.0) * 0.35

    # Orbita matematica que faz o fractal girar, abrir e fechar as espirais em tempo real
    jx_f = 0.7885 * math.cos(angulo) + offset_jx
    jy_f = 0.7885 * math.sin(angulo) + offset_jy

    if modo_zoom_auto:
        zoom *= zoom_dir
        if zoom > 6.5 or zoom < 0.85:
            zoom_dir = 1.0 / zoom_dir

    dx = int((2.8 / (106 * zoom)) * ESCALA)
    dy = int((4.2 / (160 * zoom)) * ESCALA)
    x0 = -53 * dx
    y0 = -80 * dy

    # Recalcula a geometria nova a cada quadro
    calcular_julia_dinamico(mapa_iter, x0, y0, dx, dy, 36, int(jx_f * ESCALA), int(jy_f * ESCALA))
    pal = gerar_paleta(tema, fase_cor)
    desenhar_quadro(pal)

    # Avanca angulo geometrico e fase de cor
    angulo += 0.065
    fase_cor = (fase_cor + 2) % 63
    led_d1.value(not led_d1.value())  # Pisca D1 no ritmo dos quadros

    # BTN1 (GP15): Liga/desliga mergulho de zoom automatico pulsante
    if btn1.value() == 0:
        modo_zoom_auto = not modo_zoom_auto
        if not modo_zoom_auto:
            zoom = 1.0
        bip(1500, 30)
        time.sleep_ms(150)

    # BTN2 (GP14): Troca tema de cores
    if btn2.value() == 0:
        tema = (tema + 1) % 3
        bip(2000, 30)
        time.sleep_ms(150)

    # Clique no joystick: Congela/solta a forma geometrica atual
    if joy_sw.value() == 0:
        bip(1000, 40)
        time.sleep_ms(250)
        while joy_sw.value() == 1:
            pal = gerar_paleta(tema, fase_cor)
            desenhar_quadro(pal)
            fase_cor = (fase_cor + 2) % 63
        bip(1800, 40)
        time.sleep_ms(250)