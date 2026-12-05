# FRACTAL_RASP_PICO_W — Gerador de Fractais em Tempo Real (GeeekPi EP-0172)

Firmware em **MicroPython** de alta performance para o **Raspberry Pi Pico W** acoplado à placa de desenvolvimento **GeeekPi Pico Breadboard Kit Plus (EP-0172)**. O projeto renderiza o **Conjunto de Julia dinâmico** com metamorfose geométrica contínua, rotação de paleta de cores (*color cycling*) e controle interativo via joystick analógico e botões físicos no display TFT de 3,5 polegadas.

---

## Visão Geral e Arquitetura

Devido à ausência de unidade de ponto flutuante (FPU) por hardware no núcleo ARM Cortex-M0+ do RP2040 e ao limite de 264 KB de SRAM, o motor gráfico foi projetado com três técnicas de otimização:

1. **Núcleo Matemático Nativo (`@micropython.viper`):** As rotinas de iteração complexa ($z_{n+1} = z_n^2 + c$) e de expansão de linha são compiladas diretamente para instruções de máquina ARM Thumb-2, operando com overclock controlado a **250 MHz**.
2. **Aritmética de Ponto Fixo (Q19.12):** Todos os cálculos complexos utilizam inteiros escalados por $2^{12}$ (`4096`), eliminando operações `float` no loop interno.
3. **Transferência SPI em Rajada a 62,5 MHz:** O frame interno de `106 × 160` pontos é expandido em escala `3×` para preencher a resolução nativa de `320 × 480` pixels do controlador **ST7796S** em modo RGB565, enviando linhas inteiras via DMA/SPI.

---

## Mapeamento de Hardware (GeeekPi EP-0172)

| Periférico | Interface / Tipo | Pino no Pico W | Observações Técnicas |
| :--- | :--- | :--- | :--- |
| **Display TFT 3,5" (ST7796S)** | SPI0 (`62,5 MHz`) | `GP2` (SCK), `GP3` (MOSI), `GP5` (CS), `GP6` (DC), `GP7` (RST) | Resolução `320 × 480` pixels (RGB565) |
| **Touch Capacitivo (GT911)** | I2C0 (`100 kHz`) | `GP8` (SDA), `GP9` (SCL), `GP10` (RST), `GP11` (INT) | Endereço I2C `0x5D` ou `0x14` |
| **Joystick Analógico** | ADC / Digital | `GP26` (ADC0 - Eixo Y), `GP27` (ADC1 - Eixo X), `GP22` (Botão SW) | Eixos calibrados com a orientação vertical |
| **Botões Físicos** | Entrada Digital | `GP15` (`BTN1`), `GP14` (`BTN2`) | Pull-up interno ativo (`Pin.PULL_UP`) |
| **LEDs Indicadores** | Saída Digital (3,3 V) | `GP16` (`D1`), `GP17` (`D2`) | `D1` sinaliza sincronismo de quadros |
| **Buzzer Piezoelétrico** | PWM | `GP13` | Feedback sonoro nos comandos |
| **LED1 RGB (WS2812B)** | Saída Digital (Fixo `0 V`) | `GP12` (via jumper `R18 = 0 Ω`) | Mantido em nível baixo fixo (ver nota abaixo) |

### Nota Técnica sobre o LED1 RGB (`GP12` / `R18`)
Na placa **EP-0172**, o chip WS2812B (`LED1`) é alimentado pela linha de **5 V (`VBUS`)**, exigindo um limiar lógico alto mínimo de $0,7 \times V_{DD} = 3,5\text{ V}$ no pino `DIN`, enquanto o pino `GP12` do RP2040 opera em **3,3 V**. Para evitar disparos espúrios e travamento em branco durante o boot, o firmware inicializa `Pin(12, Pin.OUT, value=0)` sem carregar o driver PIO `neopixel`.

---

## Controles Interativos

* **Joystick (Eixos X/Y):** Aplica distorção manual ao parâmetro complexo $c = c_x + i c_y$ em tempo real, alterando a geometria das espirais.
* **Clique no Joystick (`GP22`):** Congela ou retoma a metamorfose geométrica mantendo a animação contínua das cores (*color cycling*).
* **Botão `BTN1` (`GP15`):** Ativa ou desativa o mergulho contínuo (*zoom in / zoom out* automático).
* **Botão `BTN2` (`GP14`):** Alterna entre as três paletas de cores dinâmicas (**Neon Psicodélico**, **Plasma Elétrico** e **Fogo / Lava**).

---

## Estrutura do Repositório

```text
FRACTAL_RASP_PICO_W/
├── main.py          # Firmware principal: Gerador de Fractal Julia dinâmico (@micropython.viper)
├── st7796.py        # Driver MicroPython para o controlador TFT ST7796S (SPI)
├── painel_teste.py  # Rotina de validação de hardware (Touch GT911, Joystick, LEDs D1/D2 e Buzzer)
└── README.md        # Documentação técnica do projeto
```

---

## Instalação e Execução

1. Instale o firmware oficial do **MicroPython** para **Raspberry Pi Pico W** na placa.
2. Abra o **Thonny IDE** conectado à porta serial do Pico W.
3. Transfira os arquivos `st7796.py` e `main.py` para a raiz (`/`) da memória flash interna do Pico W.
4. Reinicie a alimentação da placa: o script `main.py` será executado automaticamente.

---

## Referências

* Documentação oficial do kit: [52Pi Wiki — EP-0172](https://wiki.52pi.com/index.php?title=EP-0172)
* Repositório de referência C/C++ (LVGL): [geeekpi/pico_breakboard_kit](https://github.com/geeekpi/pico_breakboard_kit)

---

**Autor:** Robison Egydio Lopes Junior (`robisonjunior`)