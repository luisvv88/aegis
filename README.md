# Aegis — Asistente de PC con IA

> Creado por [@luisvv88](https://github.com/luisvv88)

**Aegis** es un asistente de IA experto para Windows con interacción por voz y texto. Utiliza DeepSeek V4 Flash vía OpenRouter, reconocimiento de voz offline (Vosk), síntesis de voz natural (edge-tts) y un conjunto completo de herramientas para automatizar tu PC.

---

## Características

- **Interfaz de chat** — UI moderna en PyQt6 con temas oscuro/claro/púrpura
- **Entrada por voz** — STT offline con Vosk (modelo español incluido)
- **Salida por voz** — TTS con edge-tts, 9 voces en español e inglés
- **Comandos locales** — +50 comandos ejecutados sin llamar a la API (sistema, red, apps, archivos, energía, clima, calculadora, notas, temporizador, capturas, clipboard, conversiones, búsqueda web, ventanas, sonido y más)
- **Llamada de herramientas vía IA** — Para tareas complejas, Aegis usa function calling con DeepSeek
- **Respuestas en streaming** — Salida de token por token en tiempo real
- **Configuración persistente** — Ajustes guardados en `config/config.json`
- **API key por entorno** — Sin secretos en el código, usa `OPENROUTER_API_KEY`

---

## Requisitos

- Python 3.12+
- Windows 10/11 (sounddevice requiere Windows)
- Micrófono (opcional, para entrada por voz)

---

## Instalación

```bash
cd Aegis
pip install -r requirements.txt
```

### Modelo Vosk

Descarga un modelo Vosk y colócalo en `config/vosk_model/`. Para español:

```bash
# La app lo descarga automáticamente al primer inicio si no existe.
# O descárgalo manualmente desde:
# https://alphacephei.com/vosk/models/vosk-model-small-es-0.42.zip
# Extrae en: config/vosk_model/
```

### Clave de API

Establece tu clave de OpenRouter como variable de entorno:

```bash
set OPENROUTER_API_KEY=sk-or-v1-tu-clave-aqui
```

O puedes ponerla directamente en `config/config.json` (este archivo está en `.gitignore` y no se sube al repositorio).

---

## Cómo usar

```bash
python main.py
```

### Entrada de texto
Escribe en la caja de chat y presiona Enter. Aegis responde con texto en streaming.

### Entrada por voz
Haz clic en el botón **Mic** y habla. Aegis transcribe offline mediante Vosk y procesa tu solicitud. Vuelve a hacer clic para detener.

### Configuración
Haz clic en el botón **Config** para configurar:
- Clave de API, URL base, modelo
- Voz (TTS)
- Tema (oscuro/claro/púrpura)
- Activar/desactivar voz
- Tu nombre

---

## Comandos locales (sin IA)

Aegis ejecuta estos comandos **sin llamar a la API** — respuesta instantánea:

### Sistema
| Comando | Ejemplo |
|---------|---------|
| CPU | `cpu`, `procesador` |
| RAM | `ram`, `memoria` |
| Disco | `disco`, `espacio libre` |
| Batería | `bateria`, `battery` |
| Sistema | `sistema`, `specs` |
| Uptime | `uptime`, `tiempo activo` |
| Temperatura | `temperatura`, `temp` |

### Abrir
| Comando | Ejemplo |
|---------|---------|
| Apps | `abre chrome`, `abre notepad`, `abre code` |
| Carpetas | `abre descargas`, `abre documentos` |
| Sitios | `abre youtube`, `abre github`, `abre gmail` |
| Archivos | `abre C:\Users\...` |

### Red
| Comando | Ejemplo |
|---------|---------|
| IP | `ip`, `mi ip` |
| Internet | `internet`, `conexion` |
| MAC | `mac address` |

### Energía
| Comando | Ejemplo |
|---------|---------|
| Apagar | `apagar`, `shutdown` |
| Reiniciar | `reiniciar`, `restart` |
| Bloquear | `bloquear`, `lock` |
| Suspender | `sleep`, `suspender` |
| Cancelar | `cancelar apagado` |

### Procesos
| Comando | Ejemplo |
|---------|---------|
| Listar | `procesos`, `programas abiertos` |
| Matar | `kill chrome`, `mata notepad` |

### Sonido
| Comando | Ejemplo |
|---------|---------|
| Volumen | `volumen 50`, `subir volumen` |
| Silenciar | `mute`, `silenciar` |

### Ventanas
| Comando | Ejemplo |
|---------|---------|
| Minimizar | `minimizar`, `minimize` |
| Maximizar | `maximizar`, `maximize` |
| Cerrar | `cerrar ventana`, `close` |

### Herramientas
| Comando | Ejemplo |
|---------|---------|
| Calculadora | `cuanto es 2+2*3`, `calc 15% de 200` |
| Notas | `nota: comprar leche`, `notas` |
| Timer | `timer 5 minutos`, `temporizador 30s` |
| Captura | `captura de pantalla`, `screenshot` |
| Portapapeles | `clipboard`, `copiar`, `borrar clipboard` |
| Moneda | `dado`, `coin`, `cara o cruz` |
| Azar | `random`, `azar entre 1 y 10` |
| Clima | `clima`, `weather`, `temperatura` |
| Conversión | `100 km a millas`, `5 kg a libras` |
| Moneda | `100 usd a cop`, `50 eur a usd` |
| Búsqueda | `busca internet python`, `google noticias` |
| Archivos | `busca factura`, `limpiar temp` |
| Texto | `contar palabras`, `mayusculas`, `base64 encode` |
| Ayuda | `help`, `ayuda`, `comandos` |

### AI tools (function calling)

Si el comando no se reconoce localmente, Aegis usa la IA:

| Herramienta | Descripción |
|-------------|-------------|
| `web_search` | Buscar en la web vía DuckDuckGo |
| `open_website` | Abrir una URL en el navegador |
| `open_app` | Abrir aplicaciones |
| `open_folder` | Abrir carpetas del sistema |
| `run_command` | Ejecutar comandos en terminal |
| `list_files` | Listar contenido de un directorio |
| `read_file` | Leer contenido de un archivo |
| `write_file` | Escribir contenido en un archivo |
| `set_reminder` | Crear un recordatorio temporizado |
| `calculate` | Evaluar expresiones matemáticas |
| `get_time` | Obtener fecha y hora actual |

---

## Prompt del sistema

Aegis usa un prompt maestro que lo hace comportarse como un asistente informático de nivel experto, con conocimientos profundos en hardware, sistemas operativos, redes, programación, ciberseguridad e IA. Siempre responde en el idioma del usuario con diagnósticos estructurados y soluciones claras.

---

## Estructura del proyecto

```
Aegis/
├── main.py                 # Punto de entrada
├── aegis_config.py         # Gestor de configuración (entorno + JSON)
├── aegis_core.py           # Orquestador (IA + herramientas + voz)
├── aegis_provider.py       # Cliente OpenRouter con streaming
├── aegis_stt.py            # Voz a texto offline con Vosk
├── aegis_tts.py            # Salida de voz con edge-tts
├── aegis_tools.py          # Definición y ejecución de herramientas
├── aegis_ui.py             # Interfaz de chat PyQt6
├── config/
│   ├── config.json         # Ajustes persistidos (gitignored)
│   └── vosk_model/         # Modelo offline Vosk (gitignored)
├── .env.example            # Plantilla de clave de API
├── requirements.txt
└── README.md
```

---

## Modelo

Modelo por defecto: `deepseek/deepseek-v4-flash` vía OpenRouter.

Puedes cambiar el modelo, la URL base y la clave de API desde el panel de Configuración.

---

## Licencia

MIT
