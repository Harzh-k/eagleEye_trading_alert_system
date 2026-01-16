import subprocess
import time
import sys
import os
import signal

# List to keep track of processes
procs = []

def run_command(command, title):
    print(f"🚀 Launching {title}...")
    # shell=False is safer for termination, but strictly requires executable path on Windows
    # We stick to shell=True for ease, but handle KILL manually
    p = subprocess.Popen(
        command,
        shell=True,
        stdout=sys.stdout,
        stderr=sys.stderr
    )
    procs.append(p)
    return p

def kill_process_tree(pid):
    """Forcefully kills a process and all its children on Windows"""
    try:
        subprocess.run(f"taskkill /F /T /PID {pid}", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except:
        pass

def cleanup():
    print("\n🛑 STOPPING ALL SERVICES...")
    for p in procs:
        try:
            kill_process_tree(p.pid)
        except:
            pass
    print("✅ All systems shut down.")

def main():
    print("========================================")
    print("🦅 EAGLE EYE - MASTER STARTUP")
    print("========================================")

    # 1. LAUNCH BACKEND
    print("1️⃣  Starting Backend API (FastAPI)...")
    backend_cmd = f"{sys.executable} -m uvicorn backend.main:app --host 127.0.0.1 --port 8000"
    run_command(backend_cmd, "Backend")
    time.sleep(3)

    # 2. LAUNCH STREAMLIT
    print("2️⃣  Starting Dashboard (Streamlit)...")
    run_command("streamlit run frontend/app.py", "Dashboard")
    time.sleep(2)

    # 3. LAUNCH MONITOR
    print("3️⃣  Starting Live Monitor (Bot)...")
    monitor_cmd = f"{sys.executable} backend/intraday_monitor.py"
    run_command(monitor_cmd, "Monitor")

    print("\n✅ SYSTEM LIVE! Press Ctrl+C to Stop All.")
    print("========================================")

    try:
        while True:
            time.sleep(1)
            # Check if any process died unexpectedly
            for p in procs:
                if p.poll() is not None:
                    # If one crashes, we probably want to stop everything to debug
                    print("⚠️ A component crashed! Shutting down...")
                    cleanup()
                    return
    except KeyboardInterrupt:
        cleanup()

if __name__ == "__main__":
    main()