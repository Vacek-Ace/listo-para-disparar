"""Pasa todas las pruebas de la app. Uso: python tests/run_all.py
Requisitos: pip install playwright && python -m playwright install chromium"""
import pathlib, subprocess, sys
here = pathlib.Path(__file__).resolve().parent
fails = 0
for t in sorted(here.glob("test_*.py")):
    r = subprocess.run([sys.executable, str(t)], capture_output=True, text=True)
    ok = r.returncode == 0
    fails += not ok
    n = r.stdout.count("\nOK") + r.stdout.startswith("OK")
    print(f"{'✓' if ok else '✗'} {t.name}  ({n} comprobaciones)")
    if not ok:
        print("\n".join(l for l in (r.stdout + r.stderr).splitlines() if l.startswith("FAIL") or "Error" in l)[:2000])
print("Todo bien" if not fails else f"{fails} archivo(s) con fallos")
sys.exit(1 if fails else 0)
