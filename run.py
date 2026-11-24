"""Entrypoint utama untuk menjalankan Dashboard Lab AI Worm & MCP Tool-Hijacking."""

import uvicorn

if __name__ == "__main__":
    print("=" * 68)
    print("  AI WORM & MCP TOOL-HIJACKING — CONTROLLED LOCAL SECURITY LAB")
    print("  Dashboard URL : http://127.0.0.1:8000")
    print("  Ollama Engine : http://localhost:11434")
    print("  Scope         : 100% Lokal & Etis (*.corp.lab / data dummy)")
    print("=" * 68)
    uvicorn.run("app.server:app", host="127.0.0.1", port=8000, reload=False)
