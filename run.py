
import os
import sys
import webbrowser
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app

def open_browser():
    time.sleep(1.5)
    webbrowser.open('http://127.0.0.1:5000')

if __name__ == '__main__':
    print("=" * 55)
    print("  🎓 College Management System")
    print("  Starting server at http://127.0.0.1:5000")
    print("  Default Login: admin / admin123")
    print("=" * 55)

    threading.Thread(target=open_browser, daemon=True).start()

    app.run(
        debug=False,
        host='127.0.0.1',
        port=5000,
        use_reloader=False
    )
