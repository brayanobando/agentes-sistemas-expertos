# 🔍 Agente 1 — Monitor Autónomo de Ofertas de Empleo Tech

Agente autónomo construido con **Hermes Agent** que rastrea ofertas de empleo tecnológico, las almacena en **PostgreSQL + pgvector** y las muestra en una web local con búsqueda semántica.

---

## 🗂️ Estructura del proyecto

```
agente1-monitor-empleos/
├── docker-compose.yml       ← PostgreSQL + pgvector
├── init.sql                 ← Tablas y extensión pgvector
├── task_for_hermes.md       ← Prompt para Hermes Agent
├── .env                     ← Variables de entorno (Hermes lo crea)
├── requirements.txt         ← Dependencias Python (Hermes lo crea)
├── config.py                ← Configuración central (Hermes lo crea)
├── database.py              ← Módulo PostgreSQL (Hermes lo crea)
├── embeddings.py            ← Generador de vectores (Hermes lo crea)
├── agent_scraper.py         ← Agente con scheduler (Hermes lo crea)
├── main.py                  ← Punto de entrada (Hermes lo crea)
├── scrapers/
│   ├── remoteok.py          ← Hermes lo crea
│   ├── weworkremotely.py    ← Hermes lo crea
│   └── jobicy.py            ← Hermes lo crea
└── web/
    ├── app.py               ← Servidor FastAPI (Hermes lo crea)
    ├── templates/
    │   ├── index.html       ← Hermes lo crea
    │   └── busqueda.html    ← Hermes lo crea
    └── static/
        └── style.css        ← Hermes lo crea
```

---

## 🚀 Pasos para ejecutar

### PASO 1 — Levantar PostgreSQL con Docker
```bash
cd agente1-monitor-empleos
docker-compose up -d
```
Esperar ~10 segundos hasta que PostgreSQL esté listo.

### PASO 2 — Verificar que la BD está corriendo
```bash
docker logs empleos_postgres
```
Debe decir: `database system is ready to accept connections`

### PASO 3 — Dar el prompt a Hermes Agent
Abrir Hermes Agent y pegar el contenido de `task_for_hermes.md`:
```bash
hermes "$(cat task_for_hermes.md)"
```
O si usas la interfaz de Hermes, copiar y pegar el contenido del archivo.

Hermes Agent construirá automáticamente todos los archivos del sistema.

### PASO 4 — Instalar dependencias
```bash
pip install -r requirements.txt
```

### PASO 5 — Ejecutar el sistema
```bash
python main.py
```

### PASO 6 — Ver la web
Abrir en el navegador: **http://localhost:8000**

---

## 🧠 Cómo funciona

| Componente | Tecnología | Función |
|---|---|---|
| Base de datos | PostgreSQL 16 | Almacena todas las ofertas |
| Búsqueda vectorial | pgvector | Búsqueda semántica por similitud |
| Embeddings | sentence-transformers | Convierte texto a vectores |
| Scrapers | requests + BS4 | Extrae datos de 3 sitios web |
| Scheduler | APScheduler | Actualiza automáticamente cada 2h |
| Web API | FastAPI | Sirve datos al navegador |
| Interfaz | Bootstrap 5 | Diseño responsivo |

---

## 🔍 Fuentes de datos

| Sitio | URL | Tipo |
|---|---|---|
| RemoteOK | remoteok.com/api?tag=dev | API JSON |
| WeWorkRemotely | weworkremotely.com/...rss | Feed RSS |
| Jobicy | jobicy.com/api/v2/remote-jobs | API JSON |

---

## 🛑 Parar el sistema

```bash
# Parar el agente Python
Ctrl+C

# Parar PostgreSQL
docker-compose down
```

---

## 📊 Base de datos — Conexión directa

```bash
docker exec -it empleos_postgres psql -U agente -d empleos_db
```

Consultas útiles:
```sql
-- Ver todas las ofertas
SELECT titulo, empresa, fuente FROM v_ofertas_recientes LIMIT 20;

-- Estadísticas por fuente
SELECT fuente, COUNT(*) FROM ofertas_empleo GROUP BY fuente;

-- Top tecnologías
SELECT unnest(tecnologias) as tech, COUNT(*) FROM ofertas_empleo GROUP BY tech ORDER BY count DESC LIMIT 10;
```
