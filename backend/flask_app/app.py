"""Flask geliştirme sunucusu giriş noktası: python -m backend.flask_app.app"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Doğrudan `python backend/flask_app/app.py` olarak çalıştırılırsa proje kökünü ekle
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.flask_app import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    print(f"Flask sunucusu çalışıyor: http://127.0.0.1:{port}", flush=True)
    app.run(host="127.0.0.1", port=port, debug=False)
