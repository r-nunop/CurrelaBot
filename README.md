# CurrelaBot

Bot modular en Python para rastrear ofertas de empleo desde APIs REST configurables en JSON, persistirlas en SQLite sin duplicados, evaluar alertas personalizadas, enviar notificaciones por correo (SMTP) y ejecutarse de forma periódica sin dependencias pesadas.

## Características

- **Fuentes REST configurables en JSON:** soporte para `GET` y `POST`, parámetros de consulta, cuerpo JSON, clave en URL (`{api_key}`) y autenticación HTTP Basic.
- **Asistente interactivo CLI:** creación guiada de nuevas fuentes JSON paso a paso (`add-source`).
- **Persistencia en SQLite:** almacenamiento local con deduplicación y gestión de alertas activas.
- **Notificaciones SMTP:** envío de coincidencias por correo usando variables de entorno (`.env`).
- **Automatización sin dependencias externas:** bucle periódico modular (`currelabot/bot/scheduler.py`) compatible también con `cron`.
- **Estadísticas integradas:** resumen de ofertas totales, desglose por fuente, alertas activas y empresas principales (`stats`).

## Arquitectura del proyecto

```text
CurrelaBot/
├── main.py
├── requirements.txt
├── .env.example
├── .gitignore
├── data/
│   └── sources/          # Configuraciones JSON de cada API (ej. jooble.json, remotive.json)
├── currelabot/
│   ├── cli.py            # Interfaz de línea de comandos (argparse)
│   ├── config.py         # Rutas y carga de variables de entorno (.env)
│   ├── models.py         # Dataclasses del dominio (Offer, Alert, SrcConfig)
│   ├── pipeline.py       # Orquestación: descarga -> SQLite -> matching
│   ├── analytics/
│   │   └── stats.py      # Consultas agregadas y formateo de estadísticas
│   ├── bot/
│   │   └── scheduler.py  # Ejecución periódica sin dependencias externas
│   ├── notifications/
│   │   └── email_sender.py
│   ├── sources/
│   │   ├── base.py
│   │   ├── loader.py     # Carga y construcción de fuentes desde JSON
│   │   ├── rest_api.py   # Conector genérico REST API
│   │   └── writer.py     # Validación y guardado de fuentes JSON
│   ├── storage/
│   │   └── database.py   # Persistencia y consultas SQLite
│   └── utils/
│       └── logger.py
└── tests/
    ├── test_scheduler.py
    ├── test_stats.py
    └── test_writer.py
