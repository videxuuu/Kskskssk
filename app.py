#!/usr/bin/env python3
"""
LIVE HLS (sin el bot) — solo Python 3 + ffmpeg (para 360p, 480p y 1080p). No necesita pip install.

  Público (firmado):  https://btos9.nogkyn.sbs/V/CANAL/index.m3u8?key=..&expires=..
      index.m3u8 = el reproductor elige entre todas  (auto.m3u8 sigue funcionando igual)
      360.m3u8   = 360p convertido con ffmpeg (solo mientras alguien lo mira)
      480.m3u8   = 480p convertido con ffmpeg
      760.m3u8   = original (también 730.m3u8, 720.m3u8, live.m3u8)
      1080.m3u8  = 1080p convertido con ffmpeg
  Origen (se firma solo): https://eu-servidor1.ultra1.my.id/V/CANAL/index.m3u8?key=..&expires=..
  Los .ts se guardan en ./live/ y se borran solos a los 3 minutos. No usa ningún proveedor externo.

  Firma:  key = hash_hmac('sha256', CANAL . '|' . expires, ACCESS_SECRET)
  Arrancar:      python3 live.py                (puerto 8080; cambia con PORT=9000 python3 live.py)
  Enlace firmado: python3 live.py firmar V espn [segundos]
"""
import hashlib
import hmac
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# ═══════════════════════ LIVE HLS: /V/CANAL/index.m3u8 (auto) · 360 · 480 · 760 · 1080 ═══════════════════════
# Descarga los .ts del origen, los guarda en disco 3 min y los borra solos. No usa ningún proveedor externo.
#   Origen:  https://eu-servidor1.ultra1.my.id/V/CANAL/index.m3u8?key=..&expires=..   (se firma solo)
#   Público: https://btos9.nogkyn.sbs/V/CANAL/live.m3u8?key=..&expires=..             (hay que firmarlo)
# Firma (la misma del proxy PHP):  key = hash_hmac('sha256', CANAL . '|' . expires, ACCESS_SECRET)
# Los dos nombres de la ruta son LIBRES (/loquesea/tambien/index.m3u8): se pide al origen EU exactamente la misma ruta (CANAL = 2.º nombre).
ACCESS_SECRET      = os.environ.get("ACCESS_SECRET", "CAMBIA_ESTO_POR_TU_SECRET_SEGURO")
ACCESS_KEY_ENABLED = os.environ.get("ACCESS_KEY_ENABLED", "1") not in ("0", "no", "false")   # True: exige ?key=&expires=
LIVE_ORIGEN        = os.environ.get("LIVE_ORIGEN", "https://eu-servidor1.ultra1.my.id").rstrip("/")
LIVE_DOMINIO       = os.environ.get("LIVE_DOMINIO", "https://jjsssddff2.nogkyn.sbs").rstrip("/")
LIVE_TTL           = 180      # s que vive cada .ts en disco
LIVE_VENTANA       = 8        # segmentos listados en el m3u8
LIVE_INACTIVO      = 60       # s sin nadie mirando → deja de descargar ese canal y borra su carpeta
LIVE_FIRMA_TTL     = 3600     # s de validez de la firma que se pone al origen
LIVE_DIR           = os.path.join(os.path.dirname(os.path.abspath(__file__)), "live")
LIVE_FFMPEG        = shutil.which("ffmpeg")
# Calidades convertidas con ffmpeg: alto -> bitrate de video en kbps (se cambian con LIVE_480_KBPS, etc.)
LIVE_CALIDADES     = {alto: int(os.environ.get(f"LIVE_{alto}_KBPS", kbps))
                      for alto, kbps in ((360, "600"), (480, "1200"), (1080, "6000"))}
LIVE_UA            = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
# Logo (logo.jpg junto a app.py) superpuesto en las calidades convertidas (360/480/1080). Si no existe el archivo, no se pone nada.
LIVE_LOGO          = os.environ.get("LIVE_LOGO", os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo.jpg"))
LIVE_LOGO_ALTO     = float(os.environ.get("LIVE_LOGO_ALTO", "12"))       # % del alto del video
LIVE_LOGO_MARGEN   = float(os.environ.get("LIVE_LOGO_MARGEN", "2.5"))    # % del alto del video
LIVE_LOGO_OPACIDAD = float(os.environ.get("LIVE_LOGO_OPACIDAD", "1"))    # 0.0 a 1.0
LIVE_LOGO_POS      = os.environ.get("LIVE_LOGO_POS", "tr")               # tr, tl, br, bl (arriba/abajo + derecha/izquierda)
_LIVE = {}
_LIVE_LOCK = threading.Lock()


def live_firma(canal, expires):
    return hmac.new(ACCESS_SECRET.encode(), f"{canal}|{int(expires)}".encode(), hashlib.sha256).hexdigest()


def live_url_firmada(letra, canal, ttl=LIVE_FIRMA_TTL, base=None):
    exp = int(time.time()) + ttl
    return f"{base or LIVE_DOMINIO}/{_live_q(letra)}/{_live_q(canal)}/index.m3u8?key={live_firma(canal, exp)}&expires={exp}"


def _live_firma_ok(canal, q):
    if not ACCESS_KEY_ENABLED:
        return True
    key = (q.get("key", [""])[0] or "").lower()
    try:
        exp = int(q.get("expires", ["0"])[0])
    except ValueError:
        return False
    return bool(key) and exp >= time.time() and hmac.compare_digest(key, live_firma(canal, exp))


def _live_http(url, binario=False, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": LIVE_UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        datos = r.read()
        return (datos if binario else datos.decode("utf-8", "replace")), r.geturl()


def _live_con_firma(url, canal):
    """Añade key/expires a una URL del origen si no los trae."""
    if "key=" in url:
        return url
    exp = int(time.time()) + LIVE_FIRMA_TTL
    return f"{url}{'&' if '?' in url else '?'}key={live_firma(canal, exp)}&expires={exp}"


def _live_nombre_ok(s):
    """Nombre libre (cualquier texto, tildes incluidas) pero sin trucos de ruta."""
    return 0 < len(s) <= 80 and s not in (".", "..") and not re.search(r"[/\\\x00-\x1f\x7f]", s)


def _live_dirname(letra, canal):
    """Carpeta segura en disco para cualquier nombre (la parte hash evita choques entre 'también' y 'tambien')."""
    seguro = re.sub(r"[^A-Za-z0-9_\-]", "_", f"{letra}_{canal}")[:60]
    return f"{seguro}_{hashlib.md5(f'{letra}/{canal}'.encode('utf-8')).hexdigest()[:8]}"


def _live_q(s):
    return urllib.parse.quote(s, safe="")


class _LiveCanal:
    def __init__(self, letra, canal):
        self.letra, self.canal = letra, canal
        self.dir = os.path.join(LIVE_DIR, _live_dirname(letra, canal))
        self.segs = []            # [{"n": seq, "d": dur, "disc": bool, "k": linea_key, "t": hora}]
        self.dseq = 0             # discontinuidades que ya salieron de la lista
        self.next_n = 1
        self.target = 6
        self.visto = time.time()  # última vez que alguien pidió algo
        self.error = ""
        self.lock = threading.Lock()
        self.vivo = True
        self.bw_medido = 0
        self.bw = 0; self.res = ""          # BANDWIDTH / RESOLUTION de la variante original (para auto.m3u8)
        self.pedido = {q: 0.0 for q in LIVE_CALIDADES}   # última vez que pidieron cada calidad (solo se convierte si la miran)
        self.cola = {q: [] for q in LIVE_CALIDADES}
        self.hilos = {}
        os.makedirs(self.dir, exist_ok=True)
        threading.Thread(target=self._bucle, daemon=True, name=f"live-{letra}-{canal}").start()

    def _resolver(self):
        url = _live_con_firma(f"{LIVE_ORIGEN}/{_live_q(self.letra)}/{_live_q(self.canal)}/index.m3u8", self.canal)
        txt, final = _live_http(url)
        if "#EXT-X-STREAM-INF" not in txt:
            return final, txt
        mejor, bw, sig, res, mres = None, -1, False, "", ""   # master: elige la variante de mayor BANDWIDTH
        for l in txt.splitlines():
            l = l.strip()
            if l.startswith("#EXT-X-STREAM-INF"):
                m = re.search(r"BANDWIDTH=(\d+)", l); b = int(m.group(1)) if m else 0; sig = True
                m = re.search(r"RESOLUTION=(\d+x\d+)", l); res = m.group(1) if m else ""
            elif sig and l and not l.startswith("#"):
                if b > bw: mejor, bw, mres = urllib.parse.urljoin(final, l), b, res
                sig = False
        if not mejor:
            raise ValueError("master sin variantes")
        self.bw, self.res = bw, mres
        txt, final = _live_http(_live_con_firma(mejor, self.canal))
        return final, txt

    def _bucle(self):
        ultimo = None; media = None; t_media = 0; fallos = 0; disc_pend = False
        while self.vivo:
            espera = 2.0
            try:
                if time.time() - self.visto > LIVE_INACTIVO:
                    break
                if not media or time.time() - t_media > LIVE_FIRMA_TTL / 2:
                    media, txt = self._resolver(); t_media = time.time()
                else:
                    txt, media = _live_http(_live_con_firma(media, self.canal))
                if not txt.lstrip().startswith("#EXTM3U"):
                    media = None; raise ValueError("el origen no devolvió un m3u8")
                seq = 0; dur = None; disc = False; kline = None; nuevos = []
                for l in txt.splitlines():
                    l = l.strip()
                    if l.startswith("#EXT-X-MEDIA-SEQUENCE:"): seq = int(l.split(":", 1)[1])
                    elif l.startswith("#EXT-X-TARGETDURATION:"): self.target = max(1, int(float(l.split(":", 1)[1])))
                    elif l.startswith("#EXTINF:"): dur = float(l.split(":", 1)[1].split(",")[0])
                    elif l.startswith("#EXT-X-DISCONTINUITY") and not l.startswith("#EXT-X-DISCONTINUITY-SEQ"): disc = True
                    elif l.startswith("#EXT-X-KEY:"):
                        kline = re.sub(r'URI="([^"]+)"', lambda m: 'URI="%s"' % _live_con_firma(urllib.parse.urljoin(media, m.group(1)), self.canal), l)
                    elif l and not l.startswith("#") and dur is not None:
                        nuevos.append((seq, dur, disc, kline, urllib.parse.urljoin(media, l)))
                        seq += 1; dur = None; disc = False
                if ultimo is not None and nuevos and nuevos[-1][0] < ultimo:
                    ultimo = None; disc_pend = True                  # el origen reinició su numeración
                if ultimo is None:
                    nuevos = nuevos[-3:]                             # arranca cerca del vivo
                else:
                    nuevos = [x for x in nuevos if x[0] > ultimo]
                for n, d, dc, kl, u in nuevos:
                    try:
                        datos, _ = _live_http(_live_con_firma(u, self.canal), binario=True, timeout=20)
                    except Exception:
                        try: datos, _ = _live_http(u, binario=True, timeout=20)   # por si el origen no quiere firma en los .ts
                        except Exception as e: self.error = f"seg {n}: {e}"; disc_pend = True; ultimo = n; continue
                    if len(datos) < 500 or datos[:1] in (b"<", b"{"):
                        self.error = f"seg {n}: respuesta inválida"; disc_pend = True; ultimo = n; continue
                    ln = self.next_n; self.next_n += 1          # numeración propia: nunca se repite ni deja huecos
                    fp = os.path.join(self.dir, f"{ln}.ts")
                    with open(fp + ".part", "wb") as f: f.write(datos)
                    os.replace(fp + ".part", fp)
                    self.bw_medido = int(len(datos) * 8 / max(d, 0.5))
                    with self.lock:
                        self.segs.append({"n": ln, "d": d, "disc": dc or disc_pend, "k": kl, "t": time.time()})
                        for q in LIVE_CALIDADES:
                            if not kl and time.time() - self.pedido[q] < LIVE_INACTIVO: self.cola[q].append(ln)
                    disc_pend = False; ultimo = n
                fallos = 0; self.error = ""
                espera = max(1.0, min(4.0, self.target / 2))
            except Exception as e:
                fallos += 1; self.error = str(e)[:200]; espera = min(6.0, 1.0 + fallos)
                if fallos >= 3: media = None
            self._limpiar()
            time.sleep(espera)
        self.vivo = False
        with _LIVE_LOCK:
            if _LIVE.get((self.letra, self.canal)) is self: _LIVE.pop((self.letra, self.canal), None)
        shutil.rmtree(self.dir, ignore_errors=True)

    def _limpiar(self):
        """Borra del disco los .ts con más de LIVE_TTL segundos."""
        limite = time.time() - LIVE_TTL
        with self.lock:
            viejos = [s for s in self.segs if s["t"] < limite]
            self.segs = [s for s in self.segs if s["t"] >= limite]
            self.dseq += sum(1 for s in viejos if s["disc"])
        for s in viejos:
            for fn in [f"{s['n']}.ts"] + [f"{s['n']}_{q}.ts" for q in LIVE_CALIDADES]:
                try: os.remove(os.path.join(self.dir, fn))
                except OSError: pass

    # ── otras calidades con ffmpeg (solo mientras alguien las mira) ──
    def pedir(self, q):
        if not LIVE_FFMPEG:
            return False
        with self.lock:
            if time.time() - self.pedido[q] > LIVE_INACTIVO:         # recién empieza: convierte los últimos 3 ya bajados
                self.cola[q] = [s["n"] for s in self.segs[-3:] if not s["k"] and not s.get(f"v{q}")]
            self.pedido[q] = time.time()
            if not (q in self.hilos and self.hilos[q].is_alive()):
                self.hilos[q] = threading.Thread(target=self._convertir, args=(q,), daemon=True,
                                                 name=f"live{q}-{self.canal}")
                self.hilos[q].start()
        return True

    def _convertir(self, q):
        kbps = LIVE_CALIDADES[q]
        filtro, preset = f"scale=-2:{q}:flags=lanczos", "veryfast"
        if q >= 1080:      # al agrandar se realzan los bordes; superfast para llegar a tiempo
            filtro, preset = filtro + ",unsharp=5:5:0.8:5:5:0.0", "superfast"
        while self.vivo and time.time() - self.pedido[q] < LIVE_INACTIVO:
            with self.lock:
                n = self.cola[q].pop(0) if self.cola[q] else None
                if len(self.cola[q]) > 4: self.cola[q] = self.cola[q][-4:]   # va atrasado: salta al vivo
            if n is None:
                time.sleep(0.3); continue
            src = os.path.join(self.dir, f"{n}.ts"); dst = os.path.join(self.dir, f"{n}_{q}.ts")
            logo = os.path.isfile(LIVE_LOGO)
            if logo:
                lh = max(16, round(q * LIVE_LOGO_ALTO / 100 / 2) * 2); mg = round(q * LIVE_LOGO_MARGEN / 100)
                x = f"{mg}" if LIVE_LOGO_POS[1:] == "l" else f"W-w-{mg}"
                y = f"{mg}" if LIVE_LOGO_POS[:1] == "t" else f"H-h-{mg}"
                fc = (f"[1:v]scale=-2:{lh},format=rgba,colorchannelmixer=aa={LIVE_LOGO_OPACIDAD}[lg];"
                      f"[0:v]{filtro}[bg];[bg][lg]overlay={x}:{y}:eof_action=repeat,format=yuv420p[v]")
                entrada = ["-i", src, "-i", LIVE_LOGO]
                mapeo = ["-filter_complex", fc, "-map", "[v]", "-map", "0:a?"]
            else:
                entrada = ["-i", src]
                mapeo = ["-map", "0:v:0", "-map", "0:a?", "-vf", filtro]
            cmd = [LIVE_FFMPEG, "-hide_banner", "-loglevel", "error", "-y", *entrada, *mapeo,
                   "-c:v", "libx264", "-preset", preset, "-pix_fmt", "yuv420p",
                   "-b:v", f"{kbps}k", "-maxrate", f"{int(kbps * 1.2)}k", "-bufsize", f"{kbps * 2}k",
                   "-c:a", "copy", "-copyts", "-muxdelay", "0", "-muxpreload", "0", "-f", "mpegts", dst + ".part"]
            try:
                r = subprocess.run(cmd, capture_output=True, timeout=40)
                if r.returncode == 0 and os.path.getsize(dst + ".part") > 500:
                    os.replace(dst + ".part", dst)
                    with self.lock:
                        for s in self.segs:
                            if s["n"] == n: s[f"v{q}"] = True
                else:
                    self.error = f"ffmpeg {q}p: " + r.stderr.decode("utf-8", "replace")[-150:]
            except Exception as e:
                self.error = f"ffmpeg {q}p: {e}"
            try: os.remove(dst + ".part")
            except OSError: pass

    def master(self, qs):
        q = f"?{qs}" if qs else ""

        def convertida(alto):
            ancho = round(alto * 16 / 9 / 2) * 2
            return [f"#EXT-X-STREAM-INF:BANDWIDTH={(LIVE_CALIDADES[alto] + 160) * 1000},RESOLUTION={ancho}x{alto}",
                    f"{alto}.m3u8{q}"]

        # el original va primero: arranca al instante, sin esperar ninguna conversion
        L = ["#EXTM3U", f"#EXT-X-STREAM-INF:BANDWIDTH={self.bw or self.bw_medido or 2500000}"
             + (f",RESOLUTION={self.res}" if self.res else ""), f"760.m3u8{q}"]
        if LIVE_FFMPEG:
            L += convertida(360) + convertida(480) + convertida(1080)
        return "\n".join(L) + "\n"

    def m3u8(self, qs, calidad=""):
        with self.lock:
            todos = [s for s in self.segs if s.get(f"v{calidad}")] if calidad else list(self.segs)
            segs = todos[-LIVE_VENTANA:]
            for i in range(len(segs) - 1, 0, -1):        # solo la cola de segmentos seguidos (sin huecos de numeración)
                if segs[i]["n"] != segs[i - 1]["n"] + 1: segs = segs[i:]; break
            dseq = self.dseq + sum(1 for s in todos[:-LIVE_VENTANA] if s["disc"]) if len(todos) > LIVE_VENTANA else self.dseq
        if not segs:
            return None
        tgt = max([int(math.ceil(s["d"])) for s in segs] + [self.target])
        L = ["#EXTM3U", "#EXT-X-VERSION:3", f"#EXT-X-TARGETDURATION:{tgt}", f"#EXT-X-MEDIA-SEQUENCE:{segs[0]['n']}"]
        if dseq: L.append(f"#EXT-X-DISCONTINUITY-SEQUENCE:{dseq}")
        prev_k = None
        for s in segs:
            if s["disc"]: L.append("#EXT-X-DISCONTINUITY")
            if s["k"] != prev_k:
                L.append(s["k"] or "#EXT-X-KEY:METHOD=NONE"); prev_k = s["k"]
            L.append(f"#EXTINF:{s['d']:.3f},")
            L.append(f"{s['n']}{'_' + calidad if calidad else ''}.ts" + (f"?{qs}" if qs else ""))
        return "\n".join(L) + "\n"


def _live_canal(letra, canal):
    with _LIVE_LOCK:
        c = _LIVE.get((letra, canal))
        if not c or not c.vivo:
            c = _LIVE[(letra, canal)] = _LiveCanal(letra, canal)
        c.visto = time.time()
        return c


def _live_atender(h):
    """Atiende /V/CANAL/{auto|360|480|760|1080|730|720|live|index}.m3u8 y /V/CANAL/N.ts · N_360.ts · N_480.ts · N_1080.ts. False si la ruta no es del live.
    index/auto = el reproductor elige · 360/480/1080 = convertido con ffmpeg · 760/730/720/live = original."""
    partes = urllib.parse.urlsplit(h.path)
    m = re.fullmatch(r"/([^/]+)/([^/]+)/((?:auto|360|480|760|1080|730|720|live|index)\.m3u8|\d+(?:_(?:360|480|1080))?\.ts)", partes.path)
    if not m:
        return False
    letra, canal, archivo = urllib.parse.unquote(m.group(1)), urllib.parse.unquote(m.group(2)), m.group(3)
    if not (_live_nombre_ok(letra) and _live_nombre_ok(canal)):
        return False
    q = urllib.parse.parse_qs(partes.query)

    def responder(code, tipo, datos, cache="no-store"):
        h.send_response(code)
        h.send_header("Content-Type", tipo); h.send_header("Content-Length", str(len(datos)))
        h.send_header("Cache-Control", cache); h.send_header("Access-Control-Allow-Origin", "*")
        h.end_headers()
        if h.command != "HEAD": h.wfile.write(datos)

    if not _live_firma_ok(canal, q):
        responder(403, "application/json", b'{"ok":false,"error":"firma invalida o vencida (?key=&expires=)"}')
        return True
    qs = urllib.parse.urlencode({"key": q["key"][0], "expires": q["expires"][0]}) if ACCESS_KEY_ENABLED else ""
    if archivo.endswith(".ts"):
        with _LIVE_LOCK: c = _LIVE.get((letra, canal))
        if c: c.visto = time.time()
        try:
            with open(os.path.join(LIVE_DIR, _live_dirname(letra, canal), archivo), "rb") as f: datos = f.read()
        except OSError:
            responder(404, "application/json", b'{"ok":false,"error":"segmento vencido"}')
            return True
        responder(200, "video/mp2t", datos, "public, max-age=300")
        return True
    c = _live_canal(letra, canal)
    nombre = archivo[:-5]
    pedida = int(nombre) if nombre.isdigit() and int(nombre) in LIVE_CALIDADES else None
    if pedida:
        c.pedir(pedida)
    calidad = str(pedida) if pedida and LIVE_FFMPEG else ""
    if nombre in ("index", "auto"):
        fin = time.time() + 15                     # espera a tener el original para saber su BANDWIDTH/RESOLUTION
        while c.m3u8(qs) is None and time.time() < fin and c.vivo: time.sleep(0.5)
        responder(200, "application/vnd.apple.mpegurl", c.master(qs).encode("utf-8"))
        return True
    txt = c.m3u8(qs, calidad)
    fin = time.time() + (25 if calidad else 15)    # primer espectador: espera a que estén los primeros .ts
    # en las convertidas espera 2 segmentos (con 1 solo el reproductor se traba al empezar)
    minimo = 2 if calidad else 1
    espera2 = time.time() + 10
    while time.time() < fin and c.vivo and (
            txt is None or (txt.count("#EXTINF") < minimo and time.time() < espera2)):
        time.sleep(0.5); txt = c.m3u8(qs, calidad)
    if txt is None:
        responder(503, "application/json", json.dumps({"ok": False, "error": c.error or "aún sin segmentos, reintenta"}).encode())
        return True
    responder(200, "application/vnd.apple.mpegurl", txt.encode("utf-8"))
    return True


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if _live_atender(self):
            return
        datos = b'{"ok":true,"uso":"/V/CANAL/index.m3u8?key=&expires="}' if self.path.split("?")[0] in ("", "/") else b'{"ok":false,"error":"no existe"}'
        self.send_response(200 if b'"ok":true' in datos else 404)
        self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(datos)))
        self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers()
        self.wfile.write(datos)

    def do_HEAD(self):
        if not _live_atender(self):
            self.send_response(404); self.end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*"); self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS"); self.end_headers()

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "firmar":
        print(live_url_firmada(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else LIVE_FIRMA_TTL))
        sys.exit(0)
    puerto = int(os.environ.get("PORT", "8080"))
    shutil.rmtree(LIVE_DIR, ignore_errors=True)          # restos de una ejecución anterior
    print(f"LIVE en http://0.0.0.0:{puerto}/V/CANAL/index.m3u8 · dominio {LIVE_DOMINIO} · origen {LIVE_ORIGEN}")
    print("ffmpeg:", LIVE_FFMPEG or "NO ENCONTRADO (360, 480 y 1080 entregarán el original)")
    if ACCESS_SECRET == "CAMBIA_ESTO_POR_TU_SECRET_SEGURO":
        print("AVISO: cambia ACCESS_SECRET (línea de arriba o variable ACCESS_SECRET)")
    sys.stdout.flush()
    srv = ThreadingHTTPServer(("0.0.0.0", puerto), _Handler)
    srv.daemon_threads = True
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
