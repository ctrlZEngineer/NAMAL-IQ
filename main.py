"""CampusIQ entry point:  python main.py"""

import getpass
import os
import subprocess
import sys
import threading

import uvicorn

from src.app import create_app

HOST = "127.0.0.1"
PORT = 8000
ADDRESS = f"http://{HOST}:{PORT}"


def create_admin_if_needed(auth):
    """First run: ask for an admin ID and password in the terminal."""
    if auth.is_set_up():
        return
    print("First run: create the admin account.")
    user_id = ""
    while len(user_id) < 3:
        user_id = input("Admin User ID (3+ characters): ").strip()
    while True:
        password = getpass.getpass("Password (8+ characters, hidden while typing): ")
        if len(password) >= 8 and password == getpass.getpass("Repeat password: "):
            break
        print("Too short or the two did not match. Try again.")
    auth.create_admin(user_id, password)
    print("Admin saved.\n")


def open_edge():
    """Open Microsoft Edge on Windows."""
    if sys.platform == "win32":
        try:
            os.startfile("microsoft-edge:" + ADDRESS)
        except OSError:
            subprocess.run(["cmd", "/c", "start", "", ADDRESS], check=False)


def main():
    app = create_app()
    create_admin_if_needed(app.state.auth)
    print("NAMAL IQ is running at", ADDRESS, "(Ctrl+C to stop)")
    if "--no-browser" not in sys.argv:
        threading.Timer(1.5, open_edge).start()
    uvicorn.run(app, host=HOST, port=PORT)


if __name__ == "__main__":
    main()
