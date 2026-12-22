import os
import subprocess
import sys

def main():
    print("Running database migrations...")
    subprocess.run([sys.executable, "manage.py", "migrate", "--noinput"], check=False)
    
    print("Starting Gunicorn...")
    os.execvp(
        "gunicorn",
        [
            "gunicorn",
            "config.wsgi:application",
            "--bind", "0.0.0.0:8000",
            "--workers", "2",
            "--worker-tmp-dir", "/dev/shm",
            "--no-control-socket",
        ]
    )

if __name__ == "__main__":
    main()
