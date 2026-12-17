# Flask sunucusunu baslatir: python backend/flask_app/app.py
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from backend.flask_app import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    print(f"Flask sunucusu çalışıyor: http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port, debug=False)
