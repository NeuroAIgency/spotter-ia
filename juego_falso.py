# Hace de Assetto Corsa Rally: publica las mismas páginas de memoria. Se ejecuta con una copia de python llamada acr.exe.
import mmap, struct, time, math
P, G, S = (mmap.mmap(-1, n, tagname="Local\\acpmf_" + q) for n, q in ((800, "physics"), (1552, "graphics"), (820, "static")))
def w(b, o, t, n): b[o:o + 2 * n] = t.encode("utf-16-le").ljust(2 * n, b"\0")
LARGO, INI = 1500.0, 224.0; w(S, 68, "Hyundai i20N Rally2", 33); w(S, 134, "Alsace Obersteigen", 33); S[520:524] = struct.pack("<f", INI + LARGO + 150)
t0 = time.time(); p = 0; metro = INI; reloj = 0.0; antes = t0; vivo = True
while time.time() - t0 < 100:
    a = time.time(); t = a - t0; dt, antes = a - antes, a; pausa = 38 < t < 44; v = 0 if t < 20 or pausa else 40.0 if metro < INI + LARGO + 120 else 0
    metro += v * dt
    if v and metro < INI + LARGO: reloj += dt
    parado = pausa or metro >= INI + LARGO + 120
    p += 1; b = bytearray(800); struct.pack_into("<i", b, 0, p)
    if not parado:
        struct.pack_into("<3fii2f", b, 4, .8, 0, 20, 4, 5200, .1, v * 3.6); struct.pack_into("<4f", b, 88, 29, 29, 28, 28); struct.pack_into("<4f", b, 152, *[340.0] * 4); struct.pack_into("<3f", b, 208, .5, .01, .02); struct.pack_into("<2f", b, 288, 288, 293); struct.pack_into("<i", b, 588, 8000)
        g = bytearray(1552); struct.pack_into("<i", g, 0, p); r = round(reloj * 1000); g[12:42] = f"{r // 60000:02d}:{r % 60000 // 1000:02d}.{r % 1000:03d}".encode("utf-16-le").ljust(30, b"\0"); struct.pack_into("<f", g, 156, metro); struct.pack_into("<3f", g, 256, metro, 5, math.sin(metro / 50) * 80); G[:] = bytes(g)
    P[:] = bytes(b); time.sleep(.01)
