import os, signal, time, subprocess

pids_to_kill = [38352, 33664, 28472, 32676]
for pid in pids_to_kill:
    print(f"Attempting to kill PID {pid} via taskkill...")
    result = subprocess.run(
        ['cmd', '/c', f'taskkill /F /PID {pid}'],
        capture_output=True, text=True, encoding='utf-8', errors='replace'
    )
    print(f"  {result.stdout.strip()}")
    if result.stderr:
        print(f"  stderr: {result.stderr.strip()}")

time.sleep(3)

# Verify port 8001 is free
result = subprocess.run(['netstat', '-ano'], capture_output=True, text=True, encoding='utf-8', errors='replace')
still_listening = False
for line in result.stdout.split('\n'):
    if '8001' in line and 'LISTENING' in line:
        print("STILL LISTENING:", line)
        still_listening = True
if not still_listening:
    print("Port 8001 is now FREE")
