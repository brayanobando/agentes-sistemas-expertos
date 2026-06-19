"""
Punto de entrada del Agente 2 — Asistente de Investigación Académica
Inicia el agente de búsqueda (hilo daemon) + servidor web FastAPI.
"""
import sys
import uvicorn
from config import WEB_PORT
from agent_research import iniciar_agente, detener_agente

if __name__ == "__main__":
    print("=" * 55)
    print("  📚 AGENTE 2 — Investigación Académica")
    print("=" * 55)
    print(f"  Web: http://localhost:{WEB_PORT}")
    print(f"  BD:  PostgreSQL localhost:5439/academica_db")
    print(f"  Fuentes: ArXiv · Semantic Scholar · OpenAlex")
    print("  Presiona Ctrl+C para detener")
    print("=" * 55)

    iniciar_agente()

    try:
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
