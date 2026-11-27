import os
import subprocess
import time

WORK = r"C:\qb_tmp"
XF = r"C:\Users\Egor\Documents\Default Project\Zipline_QuietBlade\QBlade\XFoil.exe"

p = subprocess.Popen([XF], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                     stderr=subprocess.STDOUT, text=True, cwd=WORK, bufsize=1)


def send(s, delay=0.4):
    p.stdin.write(s + "\n")
    p.stdin.flush()
    time.sleep(delay)


send("LOAD")
send("v13.dat", 1.0)
send("")
send("OPER", 0.8)
send("RE 60000")
send("MACH 0")
send("ITER 200")
send("Visc", 0.5)
send("ASeq -10 20 1", 12.0)
send("PWRT", 1.0)
send("v13_polar.txt", 1.0)
send("")
send("QUIT", 0.5)
try:
    p.wait(timeout=20)
except subprocess.TimeoutExpired:
    p.kill()
out = p.stdout.read()
print(out[-3500:])
for f in ("v13_polar.txt", "v13_polar.dat"):
    fp = os.path.join(WORK, f)
    if os.path.exists(fp):
        print("FOUND", fp, os.path.getsize(fp))
