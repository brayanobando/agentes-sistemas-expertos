# TAREA PARA HERMES AGENT — Monitor Autónomo de Ofertas de Empleo Tech

## OBJETIVO GENERAL
Construir un sistema completamente funcional que:
1. Rastre automáticamente ofertas de empleo tecnológicas desde múltiples sitios web
2. Almacene los datos en PostgreSQL con pgvector para búsqueda semántica
3. Exponga una interfaz web local en http://localhost:8000

## CONTEXTO DEL ENTORNO
- PostgreSQL ya está corriendo en localhost:5438
- Base de datos: `empleos_db`, usuario: `agente`, contraseña: `agente123`
- La extensión pgvector ya está habilitada
- Las tablas ya están creadas (ver init.sql)
- Sistema operativo: Windows con Docker Desktop
- Python 3.x disponible

## ARCHIVOS QUE DEBES CREAR

### 1. `requirements.txt`
Incluir todas las dependencias necesarias:
- psycopg2-binary (conexión PostgreSQL)
- pgvector (soporte vectorial)
- sentence-transformers (generar embeddings con modelo all-MiniLM-L6-v2)
- requests + beautifulsoup4 (scraping)
- httpx (peticiones HTTP asíncronas)
- fastapi + uvicorn (servidor web)
- apscheduler (tareas programadas automáticas)
- python-dotenv
- jinja2 (templates HTML)
- lxml

### 2. `config.py`
Configuración centralizada:
- Credenciales de base de datos desde variables de entorno con defaults
- URLs de fuentes a raspar
- Intervalo de actualización automática (cada 2 horas)
- Modelo de embeddings a usar

### 3. `database.py`
Módulo de conexión y operaciones con PostgreSQL:
- Función `get_connection()` con pool de conexiones
- Función `insertar_oferta(oferta_dict)` que evite duplicados por URL
- Función `buscar_semantico(query_texto, top_k=10)` usando pgvector cosine similarity
- Función `obtener_estadisticas()` con conteos por fuente y tecnología
- Función `registrar_scraping(fuente, encontradas, nuevas, estado)`

### 4. `embeddings.py`
Módulo para generar embeddings:
- Cargar modelo `all-MiniLM-L6-v2` de sentence-transformers
- Función `generar_embedding(texto)` que combine título + descripción
- Cache de modelo para no recargarlo en cada llamada

### 5. `scrapers/remoteok.py`
Scraper para https://remoteok.com/remote-dev-jobs:
- Usar la API JSON de RemoteOK: https://remoteok.com/api?tag=dev
- Extraer: título, empresa, ubicación, tecnologías (tags), descripción, URL, fecha
- Retornar lista de diccionarios normalizados

### 6. `scrapers/weworkremotely.py`
Scraper para https://weworkremotely.com/categories/remote-programming-jobs:
- Parsear el feed RSS: https://weworkremotely.com/categories/remote-programming-jobs.rss
- Extraer: título, empresa, categoría, descripción, URL, fecha
- Retornar lista de diccionarios normalizados

### 7. `scrapers/jobicy.py`
Scraper para https://jobicy.com/api/v2/remote-jobs?industry=it-programming:
- Usar la API pública de Jobicy
- Extraer: título, empresa, ubicación, tags/tecnologías, descripción, salario, URL
- Retornar lista de diccionarios normalizados

### 8. `agent_scraper.py`
Script principal del agente autónomo:
- Función `ejecutar_scraping_completo()` que:
  1. Llame a los 3 scrapers en paralelo (threading o asyncio)
  2. Para cada oferta nueva: genere su embedding y guárdela en PostgreSQL
  3. Registre el historial de ejecución
  4. Imprima resumen de resultados
- Scheduler con APScheduler que ejecute cada 2 horas automáticamente
- Al iniciar, ejecutar scraping inmediato y luego programar el siguiente

### 9. `web/templates/index.html`
Interfaz web principal con diseño moderno:
- Header con el título "🔍 Monitor de Empleos Tech"
- Barra de búsqueda semántica (buscar por descripción en lenguaje natural)
- Filtros: modalidad (remoto/presencial/híbrido), tecnología, fuente
- Tabla/cards de ofertas con: título, empresa, tecnologías (badges de colores), salario, fecha, fuente, botón "Ver oferta"
- Panel lateral con estadísticas: total ofertas, por fuente, top 10 tecnologías
- Auto-refresh cada 5 minutos con JavaScript
- Diseño responsivo con Bootstrap 5 (CDN)
- Indicador de última actualización

### 10. `web/templates/busqueda.html`
Página de resultados de búsqueda semántica:
- Mostrar resultados con score de similitud
- Resaltar términos buscados
- Botón de volver al inicio

### 11. `web/app.py`
Servidor FastAPI:
- `GET /` → renderizar index.html con todas las ofertas recientes (paginado, 20 por página)
- `GET /buscar?q={query}` → búsqueda semántica y renderizar resultados
- `GET /api/ofertas` → JSON con todas las ofertas (para AJAX)
- `GET /api/estadisticas` → JSON con estadísticas
- `GET /api/estado` → estado del scheduler y última ejecución
- `POST /api/scraping/forzar` → forzar scraping inmediato
- Servir archivos estáticos desde `web/static/`

### 12. `web/static/style.css`
Estilos adicionales:
- Badges de colores para tecnologías (Python=azul, JavaScript=amarillo, etc.)
- Cards de ofertas con hover effect
- Animación de carga

### 13. `main.py`
Punto de entrada principal:
- Iniciar el agente scraper en un hilo separado (daemon thread)
- Iniciar el servidor web FastAPI en el hilo principal
- Manejar Ctrl+C para apagado limpio

### 14. `.env`
Variables de entorno:
```
DB_HOST=localhost
DB_PORT=5438
DB_NAME=empleos_db
DB_USER=agente
DB_PASSWORD=agente123
INTERVALO_HORAS=2
EMBEDDING_MODEL=all-MiniLM-L6-v2
WEB_PORT=8000
```

## INSTRUCCIONES ADICIONALES

### Manejo de duplicados
- Antes de insertar, verificar si ya existe una oferta con la misma URL
- Si existe, actualizar `fecha_scraped` y marcar como activa

### Normalización de tecnologías
- Extraer tecnologías de: tags, título, y descripción
- Normalizar nombres: "javascript" → "JavaScript", "python" → "Python", etc.
- Tecnologías a detectar: Python, JavaScript, TypeScript, React, Node.js, Vue.js, Angular, Django, FastAPI, Flask, PostgreSQL, MySQL, MongoDB, Redis, Docker, Kubernetes, AWS, GCP, Azure, Go, Rust, Java, PHP, Ruby, Swift, Kotlin, C#, .NET

### Generación de embeddings
- Concatenar: f"{titulo} {empresa} {descripcion[:500]}"
- Normalizar el vector antes de guardarlo

### Manejo de errores
- Cada scraper debe tener try/except y retornar lista vacía si falla
- Loggear errores en consola con timestamp
- El sistema no debe caerse si un scraper falla

## CÓMO EJECUTAR AL FINAL
Después de crear todos los archivos:
1. Instalar dependencias: `pip install -r requirements.txt`
2. Ejecutar: `python main.py`
3. Abrir navegador en: http://localhost:8000

## RESULTADO ESPERADO
- Sistema corriendo y mostrando ofertas de empleo tech en tiempo real
- Búsqueda semántica funcionando (ej: "trabajo con machine learning en startup")
- Actualización automática cada 2 horas sin intervención manual
- Al menos 50+ ofertas cargadas en la primera ejecución
