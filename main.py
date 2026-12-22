import os

if __name__ == "__main__":
    os.system("gunicorn config.wsgi:application --bind 0.0.0.0:8000")
