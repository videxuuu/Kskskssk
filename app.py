#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VIDEX REC v1.0 — grabador HLS con DVR (un solo archivo, sin base de datos)

  Iniciar :  /?p=EVENTO&u=iniciar&cp=CANAL        (+ &k=CLAVE si REC_KEY está definida)
  Detener :  /?p=EVENTO&u=detener
  Estado  :  /?u=estado   ó   /?p=EVENTO&u=estado
  Borrar  :  /?p=EVENTO&u=borrar&k=CLAVE          (solo si REC_KEY está definida)
  Opciones de iniciar:  &nuevo=1 (borra lo grabado y empieza de cero)
                        &src=URL (otro origen, solo con clave)

  Se crea  grabaciones/EVENTO/  con  1.ts 2.ts 3.ts …  +  index.m3u8 (DVR completo) + live.m3u8 (ventana en vivo)
    http://HOST:8080/EVENTO/index.m3u8   → atrasar / adelantar / volver al live (mientras graba)
                                           y al terminar queda como VOD con ENDLIST (repetición)
    http://HOST:8080/EVENTO/live.m3u8    → solo en vivo (ventana corta, sin atrasar)
    http://HOST:8080/ver/EVENTO          → reproductor de prueba con -60 / -15 / +15 / +60 / EN VIVO

  Firma: si defines REC_SECRET (el mismo ACCESS_SECRET de tu proxy), el .py firma solo la URL del origen:
      key = HMAC-SHA256(REC_SECRET, "CANAL|expires")   →  ...index.m3u8?key=KEY&expires=TIMESTAMP
  y la vuelve a firmar cada ~20 min / ante fallos, así la grabación no se corta cuando vence.

  Cron (el .py graba solo; el cron solo "toca el botón"), ejemplo partido a las 19:00 y corte a las 21:30:
      0 19 * * *   curl -s 'http://127.0.0.1:8080/?p=liga1&u=iniciar&cp=disney17&k=CLAVE'
      30 21 * * *  curl -s 'http://127.0.0.1:8080/?p=liga1&u=detener&k=CLAVE'

  Instalar:   pip install requests   (Arch: pacman -S python-requests)
  Ejecutar:   python3 videx_rec.py
  systemd (/etc/systemd/system/videx-rec.service):
      [Unit]
      Description=VIDEX REC
      After=network-online.target
      [Service]
      WorkingDirectory=/opt/videx-rec
      Environment=REC_KEY=pon-una-clave
      Environment=REC_SOURCE=https://eu-servidor1.ultra1.my.id/latamplay/{cp}/index.m3u8
      Environment=REC_SECRET=tu-ACCESS_SECRET
      ExecStart=/usr/bin/python3 /opt/videx-rec/videx_rec.py
      Restart=always
      [Install]
      WantedBy=multi-user.target
  Si se reinicia el servicio, las grabaciones en curso se reanudan solas (queda un corte/discontinuity).
"""
import hashlib
import hmac
import json
import logging
import math
import os
import re
import shutil
import signal
import threading
import time
import unicodedata
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urljoin, urlparse

import requests

# ═══════════════════════════ CONFIG (también por variables de entorno) ═══════════════════════════
HOST            = os.environ.get("REC_HOST", "0.0.0.0")
PORT            = int(os.environ.get("REC_PORT", "8080"))        # 8080 / 8443 / 2053 pasan por Cloudflare
DATA_DIR        = os.environ.get("REC_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "grabaciones"))
PUBLIC_URL      = os.environ.get("REC_PUBLIC_URL", "")           # ej. https://rec.videx.lol  (vacío = se deduce del Host)
CONTROL_KEY     = os.environ.get("REC_KEY", "")                  # vacío = iniciar/detener abiertos a cualquiera
SOURCE_TEMPLATE = os.environ.get("REC_SOURCE", "https://eu-servidor1.ultra1.my.id/latamplay/{cp}/index.m3u8")
ACCESS_SECRET   = "CAMBIA_ESTO_POR_TU_SECRET_SEGURO"                                         # ← PEGA AQUÍ el ACCESS_SECRET real de tu servidor (o usa la variable REC_SECRET)
SECRET          = os.environ.get("REC_SECRET", ACCESS_SECRET)    # vacío = no firma
SIGN_TTL        = int(os.environ.get("REC_SIGN_TTL", "3600"))    # s de validez de cada firma
RESOLVE_EVERY   = 1200                                           # s: se vuelve a pedir/firmar la playlist principal
UA              = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"

LIVE_WINDOW     = 10          # segmentos que lleva live.m3u8
START_SEGS      = 6           # al iniciar, cuántos segmentos del final de la playlist se toman (colchón hacia atrás)
IDLE_STOP       = 900         # s sin segmentos nuevos → se finaliza solo (cubre entretiempo)
MAX_RECORD      = 6 * 3600    # tope de tiempo por sesión de grabación
MAX_ACTIVAS     = 10          # grabaciones simultáneas
KEEP_HOURS      = 72          # borra grabaciones finalizadas con más de N horas (0 = nunca)

log = logging.getLogger("rec")
REC = {}
REC_LOCK = threading.RLock()


# ═══════════════════════════ utilidades ═══════════════════════════
def slug(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()
    s = re.sub(r"\s+", "-", s.strip())
    return re.sub(r"[^A-Za-z0-9_\-]", "", s)[:80]


def atomic_write(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(data)
    os.replace(tmp, path)


def sign_url(url, cp=""):
    """Añade ?key=HMAC&expires=TS (mismo esquema del proxy: hmac_sha256(secret, canal|expires)). Sin REC_SECRET devuelve la URL tal cual."""
    if not SECRET or re.search(r"[?&]key=", url): return url
    stream = cp or (re.search(r"/([A-Za-z0-9_\-]+)/index\.m3u8", url) or [None, ""])[1]
    exp = int(time.time()) + SIGN_TTL
    key = hmac.new(SECRET.encode(), ("%s|%d" % (stream, exp)).encode(), hashlib.sha256).hexdigest()
    return "%s%skey=%s&expires=%d" % (url, "&" if "?" in url else "?", key, exp)


ATTR_RE = re.compile(r'([A-Z0-9\-]+)=("[^"]*"|[^,]*)')


def attrs(line):
    return {k: v.strip('"') for k, v in ATTR_RE.findall(line.split(":", 1)[1])}


def parse_playlist(text, base):
    lines = [l.strip() for l in text.replace("\r", "\n").split("\n") if l.strip()]
    if not lines or not lines[0].startswith("#EXTM3U"):
        return None
    out = {"master": False, "variants": [], "target": 6, "seq": 0, "segs": [], "ended": False, "ext_media": False, "fmp4": False}
    dur = None; disc = False; key = None; bw = None
    for l in lines:
        if l.startswith("#EXT-X-STREAM-INF"):
            out["master"] = True
            try: bw = int(attrs(l).get("BANDWIDTH", "0") or 0)
            except ValueError: bw = 0
        elif l.startswith("#EXT-X-MEDIA:"):
            a = attrs(l)
            if a.get("TYPE") in ("AUDIO", "SUBTITLES") and a.get("URI"): out["ext_media"] = True
        elif l.startswith("#EXT-X-TARGETDURATION:"):
            try: out["target"] = int(float(l.split(":", 1)[1]))
            except ValueError: pass
        elif l.startswith("#EXT-X-MEDIA-SEQUENCE:"):
            try: out["seq"] = int(l.split(":", 1)[1])
            except ValueError: pass
        elif l.startswith("#EXTINF:"):
            try: dur = float(l.split(":", 1)[1].split(",", 1)[0])
            except ValueError: dur = 0.0
        elif l.startswith("#EXT-X-DISCONTINUITY") and not l.startswith("#EXT-X-DISCONTINUITY-SEQUENCE"):
            disc = True
        elif l.startswith("#EXT-X-KEY:"):
            a = attrs(l)
            key = None if a.get("METHOD", "NONE") == "NONE" else {"METHOD": a.get("METHOD"), "IV": a.get("IV", ""),
                                                                   "URI": urljoin(base, a["URI"]) if a.get("URI") else ""}
        elif l.startswith("#EXT-X-MAP:"):
            out["fmp4"] = True
        elif l.startswith("#EXT-X-ENDLIST"):
            out["ended"] = True
        elif not l.startswith("#"):
            if bw is not None:
                out["variants"].append((bw, urljoin(base, l))); bw = None
            elif dur is not None:
                out["segs"].append({"url": urljoin(base, l), "d": dur, "disc": disc, "key": key})
                dur = None; disc = False
    return out


# ═══════════════════════════ grabador ═══════════════════════════
class Recorder:
    def __init__(self, name, cp="", src=""):
        self.name, self.cp, self.src = name, cp, src
        self.dir = os.path.join(DATA_DIR, name)
        self.lock = threading.RLock()
        self.segs = []; self.next_n = 1; self.keys = {}; self.bytes = 0
        self.status = "detenido"; self.reason = ""; self.t_start = time.time(); self.t_end = 0
        self.last_seq = None; self.last_new = time.time(); self.last_error = ""; self.warn = ""
        self.seen = deque(maxlen=400); self.retries = {}; self.run_t0 = time.time()
        self.stop_evt = threading.Event(); self.finish_reason = None; self.th = None
        self._load()

    # ── persistencia ──
    def _load(self):
        try:
            with open(os.path.join(self.dir, "meta.json"), encoding="utf-8") as f:
                m = json.load(f)
        except (OSError, ValueError):
            return
        self.cp = m.get("cp", self.cp); self.src = m.get("src", self.src)
        self.segs = m.get("segs", []); self.next_n = m.get("next_n", len(self.segs) + 1)
        self.keys = m.get("keys", {}); self.bytes = m.get("bytes", 0)
        self.status = m.get("status", "detenido"); self.reason = m.get("reason", "")
        self.t_start = m.get("t_start", time.time()); self.t_end = m.get("t_end", 0)

    def _save(self):
        with self.lock:
            os.makedirs(self.dir, exist_ok=True)
            atomic_write(os.path.join(self.dir, "meta.json"), json.dumps({
                "evento": self.name, "cp": self.cp, "src": self.src, "status": self.status, "reason": self.reason,
                "t_start": self.t_start, "t_end": self.t_end, "next_n": self.next_n, "keys": self.keys,
                "bytes": self.bytes, "segs": self.segs}, ensure_ascii=False))
            if self.segs:
                live = self.status == "grabando"
                atomic_write(os.path.join(self.dir, "index.m3u8"), self._m3u8(0, live, True))
                atomic_write(os.path.join(self.dir, "live.m3u8"), self._m3u8(max(0, len(self.segs) - LIVE_WINDOW), live, False))

    def _m3u8(self, start, live, full):
        segs = self.segs[start:]
        tgt = max([int(math.ceil(s["d"])) for s in segs] + [1])
        L = ["#EXTM3U", "#EXT-X-VERSION:3", "#EXT-X-TARGETDURATION:%d" % tgt, "#EXT-X-MEDIA-SEQUENCE:%d" % segs[0]["n"]]
        dseq = sum(1 for s in self.segs[:start] if s["disc"])
        if dseq: L.append("#EXT-X-DISCONTINUITY-SEQUENCE:%d" % dseq)
        if full: L.append("#EXT-X-PLAYLIST-TYPE:" + ("EVENT" if live else "VOD"))
        if live: L.append("#EXT-X-START:TIME-OFFSET=-12,PRECISE=NO")
        prev_k = None
        for s in segs:
            if s["disc"]: L.append("#EXT-X-DISCONTINUITY")
            k = s.get("k")
            if k != prev_k:
                L.append(k if k else "#EXT-X-KEY:METHOD=NONE"); prev_k = k
            L.append("#EXTINF:%.3f," % s["d"]); L.append("%d.ts" % s["n"])
        if not live: L.append("#EXT-X-ENDLIST")
        return "\n".join(L) + "\n"

    # ── control ──
    def start(self):
        with self.lock:
            self.status = "grabando"; self.reason = ""; self.t_end = 0; self.last_error = ""
            self.last_new = time.time(); self.run_t0 = time.time(); self.last_seq = None
            self.finish_reason = None; self.stop_evt.clear(); self.retries.clear()
            self._save()
        self.th = threading.Thread(target=self._thread, daemon=True, name="rec-" + self.name)
        self.th.start()

    def stop(self, reason="detenido"):
        self.finish_reason = reason; self.stop_evt.set()
        if self.th and self.th.is_alive(): self.th.join(25)
        if self.status == "grabando": self._finish(reason)

    def halt(self):  # apagado del servicio: no finaliza, queda "grabando" para reanudar al volver
        self.stop_evt.set()
        if self.th and self.th.is_alive(): self.th.join(10)

    def _finish(self, reason):
        with self.lock:
            self.status = "finalizado"; self.reason = reason; self.t_end = time.time(); self._save()
        log.info("[%s] finalizado (%s) · %d segs", self.name, reason, len(self.segs))

    def info(self):
        with self.lock:
            total = sum(s["d"] for s in self.segs)
            return {"evento": self.name, "canal": self.cp, "estado": self.status, "motivo": self.reason,
                    "segmentos": len(self.segs), "duracion_s": int(total), "mb": round(self.bytes / 1048576, 1),
                    "sin_datos_s": int(time.time() - self.last_new) if self.status == "grabando" else None,
                    "inicio": int(self.t_start), "fin": int(self.t_end) or None,
                    "error": self.last_error, "aviso": self.warn}

    # ── hilo de grabación ──
    def _thread(self):
        try:
            self._run()
        except Exception as e:  # nunca dejar un "grabando" zombi
            log.exception("[%s] fallo inesperado", self.name)
            self.last_error = str(e)[:200]; self.finish_reason = self.finish_reason or "error"
        finally:
            if self.finish_reason: self._finish(self.finish_reason)

    def _run(self):
        S = requests.Session(); S.headers["User-Agent"] = UA
        media_url = None; fails = 0; t_res = 0.0
        log.info("[%s] grabando canal=%s src=%s", self.name, self.cp, self.src)
        while not self.stop_evt.is_set():
            t0 = time.time(); wait = 2.0
            try:
                if media_url and time.time() - t_res > RESOLVE_EVERY: media_url = None   # renueva firma/token
                if not media_url:
                    media_url = self._resolve(S); t_res = time.time()
                r = S.get(media_url, timeout=(5, 10)); r.raise_for_status()
                pl = parse_playlist(r.text, r.url)
                if not pl or pl["master"]:
                    media_url = None; raise ValueError("el origen no devolvió una playlist de segmentos")
                if pl["fmp4"]: self.warn = "origen fMP4 (EXT-X-MAP) no soportado: solo se guardan segmentos .ts"
                fails = 0; self.last_error = ""
                self._ingest(S, pl)
                if pl["ended"]:
                    self.finish_reason = "origen-terminado"; break
                wait = max(1.0, min(4.0, pl["target"] / 2.0))
            except Exception as e:
                fails += 1; self.last_error = str(e)[:200]; wait = min(6.0, 1.0 + fails)
                if "403" in self.last_error and not SECRET:
                    self.last_error += " · el origen exige firma: falta ACCESS_SECRET / REC_SECRET"
                if fails >= 3: media_url = None   # re-resolver (la URL/token puede haber vencido)
            now = time.time()
            if now - self.last_new > IDLE_STOP: self.finish_reason = "sin-señal"; break
            if now - self.run_t0 > MAX_RECORD: self.finish_reason = "límite-de-tiempo"; break
            self.stop_evt.wait(max(0.3, wait - (time.time() - t0)))

    def _resolve(self, S):
        r = S.get(sign_url(self.src, self.cp), timeout=(5, 12)); r.raise_for_status()
        pl = parse_playlist(r.text, r.url)
        if not pl: raise ValueError("la fuente no devolvió un m3u8: " + r.text[:60].replace("\n", " "))
        if not pl["master"]: return r.url
        if not pl["variants"]: raise ValueError("master sin variantes")
        if pl["ext_media"]: self.warn = "master con audio/subtítulos separados: solo se graba la variante de video"
        return max(pl["variants"], key=lambda v: v[0])[1]   # mayor BANDWIDTH

    def _ingest(self, S, pl):
        seq0 = pl["seq"]; last = self.last_seq
        items = [(seq0 + i, s) for i, s in enumerate(pl["segs"])]
        force_disc = False
        if last is None:
            items = items[-START_SEGS:]; force_disc = bool(self.segs)        # reanudando: marca corte
        elif items and items[-1][0] < last:
            force_disc = True                                                  # el origen reinició su secuencia
        else:
            items = [x for x in items if x[0] > last]
            if items and items[0][0] > last + 1: force_disc = True            # se perdieron segmentos
        for seq, s in items:
            path = urlparse(s["url"]).path
            if path in self.seen:
                self.last_seq = seq; continue
            ok = False
            for _ in range(2):
                try:
                    self._grab(S, s, seq, force_disc); ok = True; break
                except Exception as e:
                    self.last_error = "seg %d: %s" % (seq, str(e)[:120]); time.sleep(0.4)
            if ok:
                force_disc = False; self.retries.pop(path, None)
            else:
                c = self.retries.get(path, 0) + 1; self.retries[path] = c
                if c < 3: break                      # reintenta en la próxima vuelta, conservando el orden
                self.last_seq = seq; force_disc = True   # se rinde con este: queda un corte

    def _download(self, S, url, dest, is_key=False):
        tmp = dest + ".part"; size = 0; first = True
        with S.get(url, stream=True, timeout=(5, 15)) as r:
            r.raise_for_status()
            with open(tmp, "wb") as f:
                for chunk in r.iter_content(65536):
                    if not chunk: continue
                    if first and not is_key:
                        first = False
                        if chunk[:1] in (b"<", b"{") or chunk[:7] == b"#EXTM3U":
                            raise ValueError("el origen devolvió texto en vez de video")
                    f.write(chunk); size += len(chunk)
        if size < (1 if is_key else 500):
            os.remove(tmp); raise ValueError("descarga vacía")
        os.replace(tmp, dest)
        return size

    def _grab(self, S, s, seq, disc):
        kline = None; k = s["key"]
        if k and k.get("URI"):
            kn = self.keys.get(k["URI"])
            if not kn:
                kn = "key%d.key" % (len(self.keys) + 1)
                self._download(S, k["URI"], os.path.join(self.dir, kn), is_key=True)
                self.keys[k["URI"]] = kn
            kline = '#EXT-X-KEY:METHOD=%s,URI="%s"' % (k["METHOD"], kn)
            if k.get("IV"): kline += ",IV=%s" % k["IV"]
        n = self.next_n
        size = self._download(S, s["url"], os.path.join(self.dir, "%d.ts" % n))
        with self.lock:
            self.segs.append({"n": n, "d": round(s["d"], 3), "disc": bool(disc or s["disc"]), "k": kline})
            self.next_n = n + 1; self.bytes += size; self.last_seq = seq; self.last_new = time.time()
            self.seen.append(urlparse(s["url"]).path)
            self._save()


# ═══════════════════════════ acciones de control ═══════════════════════════
def links(base, name):
    return {"m3u8": "%s/%s/index.m3u8" % (base, name), "live": "%s/%s/live.m3u8" % (base, name), "ver": "%s/ver/%s" % (base, name)}


def do_iniciar(base, name, cp, src, nuevo):
    with REC_LOCK:
        r = REC.get(name)
        if r and r.status == "grabando":
            return 200, dict(ok=True, ya_grabando=True, **dict(r.info(), **links(base, name)))
        if sum(1 for x in REC.values() if x.status == "grabando") >= MAX_ACTIVAS:
            return 429, {"ok": False, "error": "máximo de grabaciones simultáneas (%d)" % MAX_ACTIVAS}
        if r and nuevo:
            shutil.rmtree(r.dir, ignore_errors=True); r = None
        if not r and not cp:
            return 400, {"ok": False, "error": "falta cp (canal)"}
        if not r:
            r = Recorder(name, cp, src or SOURCE_TEMPLATE.format(cp=cp)); REC[name] = r
        else:  # reanudar un evento ya finalizado (2.º tiempo, etc.)
            if cp: r.cp = cp; r.src = src or SOURCE_TEMPLATE.format(cp=cp)
            elif src: r.src = src
        if not r.src: r.src = SOURCE_TEMPLATE.format(cp=r.cp)
        r.start()
        return 200, dict(ok=True, ya_grabando=False, **dict(r.info(), **links(base, name)))


def do_detener(name):
    r = REC.get(name)
    if not r: return 404, {"ok": False, "error": "evento no existe"}
    if r.status != "grabando": return 200, dict(ok=True, **r.info())
    r.stop("detenido")
    return 200, dict(ok=True, **r.info())


def do_borrar(name):
    with REC_LOCK:
        r = REC.get(name)
        if not r: return 404, {"ok": False, "error": "evento no existe"}
        if r.status == "grabando": r.stop("detenido")
        shutil.rmtree(r.dir, ignore_errors=True); REC.pop(name, None)
    return 200, {"ok": True, "borrado": name}


# ═══════════════════════════ servidor HTTP ═══════════════════════════
PLAYER = """<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__T__</title><style>body{margin:0;background:#000;color:#fff;font:14px system-ui}video{width:100%;max-height:80vh;background:#000}
.b{display:flex;gap:6px;flex-wrap:wrap;padding:8px;align-items:center}button{background:#222;color:#fff;border:0;border-radius:6px;padding:10px 14px;font-size:14px}
button.l{background:#c00}#i{margin-left:auto;opacity:.8}</style></head><body>
<video id="v" controls autoplay muted playsinline></video>
<div class="b"><button onclick="g(-60)">⏪ 60s</button><button onclick="g(-15)">⏪ 15s</button><button onclick="g(15)">15s ⏩</button>
<button onclick="g(60)">60s ⏩</button><button class="l" onclick="lv()">🔴 EN VIVO</button><span id="i"></span></div>
<script src="https://cdn.jsdelivr.net/npm/hls.js@1.5.17/dist/hls.min.js"></script><script>
var v=document.getElementById('v'),src='__SRC__',h=null;
function end(){return v.seekable.length?v.seekable.end(v.seekable.length-1):0}
function g(s){v.currentTime=Math.max(0,Math.min(end(),v.currentTime+s))}
function lv(){v.currentTime=(h&&h.liveSyncPosition)||Math.max(0,end()-3);v.play()}
if(window.Hls&&Hls.isSupported()){h=new Hls({liveSyncDurationCount:3,backBufferLength:Infinity});h.loadSource(src);h.attachMedia(v)}else v.src=src;
setInterval(function(){var d=end()-v.currentTime;document.getElementById('i').textContent=d<12?'EN VIVO':'-'+Math.floor(d/60)+':'+('0'+Math.floor(d%60)).slice(-2)},500);
</script></body></html>"""

CT = {"m3u8": "application/vnd.apple.mpegurl", "ts": "video/mp2t", "key": "application/octet-stream"}
FILE_RE = re.compile(r"/([A-Za-z0-9_\-]+)/(index\.m3u8|live\.m3u8|\d+\.ts|key\d+\.key)")


def key_ok(q):
    return (not CONTROL_KEY) or hmac.compare_digest(q.get("k", [""])[0], CONTROL_KEY)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "VidexRec/1.0"

    def log_message(self, *a): pass

    def _head(self, code, ctype, length, cache="no-store"):
        self.send_response(code)
        self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", cache)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.end_headers()

    def _json(self, code, obj):
        b = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self._head(code, "application/json; charset=utf-8", len(b))
        if self.command != "HEAD": self.wfile.write(b)

    def _base(self):
        if PUBLIC_URL: return PUBLIC_URL.rstrip("/")
        proto = self.headers.get("X-Forwarded-Proto") or ("https" if '"https"' in self.headers.get("CF-Visitor", "") else "http")
        return "%s://%s" % (proto, self.headers.get("Host", "localhost"))

    def do_OPTIONS(self): self._head(204, "text/plain", 0)
    def do_HEAD(self): self.do_GET()

    def do_GET(self):
        try:
            u = urlparse(self.path); path = u.path; q = parse_qs(u.query)
            m = FILE_RE.fullmatch(path)
            if m: return self._file(m.group(1), m.group(2))
            m = re.fullmatch(r"/ver/([A-Za-z0-9_\-]+)", path)
            if m:
                body = PLAYER.replace("__T__", m.group(1)).replace("__SRC__", "/%s/index.m3u8" % m.group(1)).encode("utf-8")
                self._head(200, "text/html; charset=utf-8", len(body))
                if self.command != "HEAD": self.wfile.write(body)
                return
            if path in ("/", "/rec", "/control"): return self._control(q)
            self._json(404, {"ok": False, "error": "no encontrado"})
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            log.exception("error en request")
            try: self._json(500, {"ok": False, "error": "interno"})
            except Exception: pass

    def _file(self, name, fn):
        fp = os.path.join(DATA_DIR, name, fn)
        try: st = os.stat(fp)
        except OSError: return self._json(404, {"ok": False, "error": "no existe"})
        ext = fn.rsplit(".", 1)[1]
        self._head(200, CT[ext], st.st_size, "no-cache, no-store, must-revalidate" if ext == "m3u8" else "public, max-age=3600")
        if self.command == "HEAD": return
        with open(fp, "rb") as f:
            shutil.copyfileobj(f, self.wfile, 262144)

    def _control(self, q):
        name = slug(q.get("p", [""])[0]); act = q.get("u", [""])[0].lower()
        cp = re.sub(r"[^A-Za-z0-9_\-]", "", q.get("cp", [""])[0]); base = self._base()
        if act == "estado":
            if name:
                r = REC.get(name)
                if not r: return self._json(404, {"ok": False, "error": "evento no existe"})
                return self._json(200, dict(ok=True, **dict(r.info(), **links(base, name))))
            return self._json(200, {"ok": True, "eventos": [dict(r.info(), **links(base, r.name)) for r in REC.values()]})
        if act in ("iniciar", "detener", "borrar"):
            if not name: return self._json(400, {"ok": False, "error": "falta p (evento)"})
            if not key_ok(q) or (act == "borrar" and not CONTROL_KEY):
                return self._json(403, {"ok": False, "error": "clave inválida"})
            if act == "iniciar":
                src = q.get("src", [""])[0] if CONTROL_KEY else ""
                if src and not re.match(r"https?://", src): src = ""
                return self._json(*do_iniciar(base, name, cp, src, q.get("nuevo", [""])[0] in ("1", "true", "si")))
            if act == "detener": return self._json(*do_detener(name))
            return self._json(*do_borrar(name))
        self._json(200, {"ok": True, "uso": "/?p=EVENTO&u=iniciar&cp=CANAL | u=detener | u=estado | u=borrar&k=CLAVE"})


# ═══════════════════════════ mantenimiento / arranque ═══════════════════════════
def janitor():
    while True:
        time.sleep(1800)
        if KEEP_HOURS <= 0: continue
        with REC_LOCK:
            for name, r in list(REC.items()):
                if r.status == "finalizado" and r.t_end and time.time() - r.t_end > KEEP_HOURS * 3600:
                    shutil.rmtree(r.dir, ignore_errors=True); REC.pop(name, None)
                    log.info("[%s] borrado por antigüedad", name)


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    os.makedirs(DATA_DIR, exist_ok=True)
    for name in sorted(os.listdir(DATA_DIR)):
        if os.path.isfile(os.path.join(DATA_DIR, name, "meta.json")):
            r = Recorder(name); REC[name] = r
            if r.status == "grabando":
                log.info("[%s] reanudando tras reinicio", name); r.start()
    threading.Thread(target=janitor, daemon=True).start()
    srv = ThreadingHTTPServer((HOST, PORT), Handler); srv.daemon_threads = True
    def bye(*_): threading.Thread(target=srv.shutdown, daemon=True).start()
    signal.signal(signal.SIGINT, bye); signal.signal(signal.SIGTERM, bye)
    if not SECRET: log.warning("ACCESS_SECRET/REC_SECRET vacío: NO se firman las URLs del origen")
    log.info("VIDEX REC en %s:%d · datos en %s · clave %s", HOST, PORT, DATA_DIR, "ACTIVA" if CONTROL_KEY else "sin clave")
    srv.serve_forever()
    for r in list(REC.values()): r.halt()


if __name__ == "__main__":
    main()
                  
