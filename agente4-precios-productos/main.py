"""
Agente 4 — Rastreador de Precios de Productos
Punto de entrada principal.
"""
import uvicorn
from config import WEB_PORT
from agent_scraper import iniciar_agente

if __name__ == "__main__":
    print("=" * 55)
    print("  💰 AGENTE 4 — Rastreador de Precios de Productos")
    print("=" * 55)
    print(f"  Web: http://localhost:{WEB_PORT}")
    print(f"  BD:  PostgreSQL localhost:5440/precios_db")
    print(f"  Presiona Ctrl+C para detener")
    print("=" * 55)

    iniciar_agente()
    uvicorn.run("web.app:app", host="0.0.0.0", port=WEB_PORT, reload=False)
