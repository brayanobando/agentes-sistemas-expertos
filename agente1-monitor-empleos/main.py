"""
Punto de entrada del Agente 1 — Monitor de Empleos Tech
Inicia el agente scraper (en hilo daemon) + servidor web FastAPI.
"""
import sys
import uvicorn
from config import WEB_PORT
from agent_scraper import iniciar_agente, detener_agente

if __name__ == "__main__":
    print("=" * 55)
    print("  🔍 AGENTE 1 — Monitor de Empleos Tech")
    print("=" * 55)
    print(f"  Web: http://localhost:{WEB_PORT}")
    print(f"  BD:  PostgreSQL localhost:5438/empleos_db")
    print("  Presiona Ctrl+C para detener")
    print("=" * 55)

    # Iniciar el agente de scraping en segundo plano
    iniciar_agente()

    try:
        # Iniciar servidor web
        uvicorn.run(
            "web.app:app",
            host="0.0.0.0",
            port=WEB_PORT,
            reload=False,
            log_level="warning",
        )
    except KeyboardInterrupt:
        print("\n[Sistema] Apagando...")
        detener_agente()
        print("[Sistema] ¡Hasta luego!")
        sys.exit(0)
