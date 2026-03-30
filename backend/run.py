import os

from app import create_app

APP_ENV = os.getenv("APP_ENV", "development")
app = create_app(APP_ENV)

if __name__ == '__main__':
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "5000"))
    app.run(debug=bool(app.config.get("DEBUG")), host=host, port=port)