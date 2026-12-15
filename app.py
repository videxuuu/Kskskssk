#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CORS PROXY PRO v3 + VIDEX REC v1.0 — todo en un archivo y un solo puerto (8080 por defecto).
Instalar: pip install -r requirements.txt (requests + neonize)     Ejecutar: python3 app.py

════════ PROXY CORS ════════


USO
  /cors?url=URL&origin=https://sitio.com            (recomendada, URL codificada)
  /cors/https://host/ruta.m3u8?origin=...           (forma /URL)  |  /URL?origin=...

PARAMETROS
  url          enlace http/https a traer (solo IPs publicas; se revisa en cada redireccion)
  origin       sitio que se manda como Origin y Referer (ej. https://lamovie.org)
  m            1 (defecto) reescribe listas .m3u8 para que todo pase por el proxy; 0 = tal cual
  cors_ref     Referer completo (pagina exacta). Si no hay origin, se deduce de aqui
  cors_key     clave del proxy (solo si CORS_CLAVE esta definida; tambien vale la cabecera X-Proxy-Key)
  cors_nc      1 = no usar la cache para esta peticion

ENDPOINTS EXTRA
  /health      estado simple (JSON)        /stats?key=ADMIN   metricas (solo si CORS_ADMIN_CLAVE)

LO QUE HACE
  - Anti-SSRF fuerte: IP validada y fijada (sin DNS rebinding), IPv4-mapped/6to4/NAT64/Teredo, cada salto.
  - Micro-cache LRU con "single-flight": 500 espectadores del mismo directo = 1 sola peticion al origen.
  - Pool de conexiones keep-alive al origen (sin handshake TLS por cada segmento) y DNS en cache.
  - HTTP/1.1 keep-alive con el cliente, chunked cuando el origen no da longitud, gzip en listas.
  - Memoriza por host que combinacion de cabeceras evita el 403 (menos peticiones desperdiciadas).
  - Limite por IP (tasa + simultaneas), tope global de conexiones, clave opcional, lista de sitios
    autorizados, lista blanca/negra de destinos, 304 desde cache, cierre ordenado con SIGTERM.

VARIABLES DE ENTORNO (todas opcionales)
  SERVER_PORT / PORT=8080   CORS_HOST=0.0.0.0     CORS_MAX_SIMULTANEOS=100   CORS_TIMEOUT=25
  CORS_CACHE_MB=64 (0=sin cache)  CORS_CACHE_ITEM_MB=12  CORS_TTL_SEGMENTO=60  CORS_TTL_VOD=60
  CORS_RATE=50 (req/s por IP, 0=sin limite)  CORS_RAFAGA=150  CORS_MAX_POR_IP=30  CORS_MAX_CONEXIONES=512
  CORS_CLAVE=k1,k2          CORS_ORIGENES_PERMITIDOS=midominio.com,*.otro.com
  CORS_DESTINOS_PERMITIDOS=...   CORS_DESTINOS_BLOQUEADOS=...   CORS_PUERTOS=80,443
  CORS_CONFIAR_PROXY=1 (defecto; 0 si NO hay Cloudflare/nginx delante)  CORS_IP_CABECERA=CF-Connecting-IP (defecto; X-Forwarded-For para nginx)
  CORS_PREFIJO=/sub  CORS_URL_BASE=https://proxy.midominio.com   CORS_ADMIN_CLAVE=...
  CORS_VERIFICAR_TLS=1 (0 acepta certificados rotos)  CORS_LOG_ACCESO=1  CORS_LOG_NIVEL=INFO
  CORS_PERMITIR_PRIVADAS=1 (SOLO para pruebas locales: desactiva el anti-SSRF)

════════ GRABADOR ════════


  Iniciar :  /EVENTO?CANAL=on&key=FIRMA&expires=TS      (atajo)   ó   /?p=EVENTO&u=iniciar&cp=CANAL&key=FIRMA&expires=TS
  Apagar  :  /EVENTO?CANAL=off&key=FIRMA&expires=TS     (atajo)   ó   /?p=EVENTO&u=detener&key=FIRMA&expires=TS
  Apagar sin firma :  /EVENTO/CANAL?off=1   (REC_OFF_PUBLICO=0 lo desactiva; el canal debe coincidir con el del evento)
  Estado  :  /?u=estado   ó   /?p=EVENTO&u=estado        (público)
  Borrar  :  /?p=EVENTO&u=borrar&key=FIRMA&expires=TS
  Opciones de iniciar:  &nuevo=1 (borra lo grabado y empieza de cero)  |  &src=URL (otro origen)  |  &q=1080|720|480|360|160|auto (calidad)

  CONTROL FIRMADO (HMAC-SHA256 con REC_CONTROL_SECRET): sin una firma válida NADIE puede iniciar / apagar / borrar.
      key = hex( HMAC_SHA256(secreto, "ACCION|EVENTO|CANAL|SRC|NUEVO|EXPIRES") )
      ACCION = iniciar | detener | borrar.   CANAL, SRC y NUEVO van vacíos si no se usan (NUEVO = "1" si mandas &nuevo=1)
      EVENTO y CANAL solo con letras, números, _ y -.   EXPIRES = timestamp unix (la firma vale hasta entonces, máx REC_FIRMA_MAX = 86400 s)
      La firma queda atada a la acción, al evento, al canal, al src y a nuevo: no sirve para otro evento.
      Payload de ejemplo:  iniciar|liga1|disney17|||1800000000     detener|liga1|disney17|||1800000000     borrar|liga1||||1800000000
      Generar la URL ya firmada desde la consola:
          python3 app.py firmar on liga1 disney17 300       →  /liga1?disney17=on&key=...&expires=...
          python3 app.py firmar off liga1 disney17 300      →  /liga1?disney17=off&key=...&expires=...
          python3 app.py firmar borrar liga1 300
      (REC_KEY y el parámetro &k= ya no existen.)

  CALIDAD:  &q=1080 | 720 | 480 | 360 | 160 | auto   (también vale q=720p; 780 se toma como 720).  Sin q se usa REC_CALIDAD (por defecto auto = la mejor).
      Si el master del origen trae esa altura se toma esa; si no, la más cercana por debajo (o la más baja que haya si todas son mayores).
      Si el master no trae RESOLUTION se elige por orden de bitrate. /?u=estado muestra calidad (pedida) y calidad_real (la que se grabó).
      q NO va dentro de la firma: la misma URL firmada sirve para cualquier calidad.  Atajo:  python3 app.py firmar on liga1 disney17 300 720
      ORIGEN:  REC_ORIGEN=https://eu-servidor1.ultra1.my.id  (la ruta /latamplay/{cp}/index.m3u8 se añade sola; REC_SOURCE la reemplaza entera).

  Se crea  grabaciones/EVENTO/  con  meta.json  +  index.m3u8 (DVR completo) + live.m3u8 (ventana en vivo)   (los .ts viven en WhatsApp, no en disco)
  URLS PÚBLICAS (modo ID: el nombre del evento NO aparece; cada evento tiene un id de 20 hex que se guarda en meta.json y no cambia, ni con nuevo=1):
    https://cors.videxhd.sbs/ID/index.m3u8   → MASTER (lista la calidad grabada)   p. ej. cors.videxhd.sbs/34d0a4f9a743097cbaf1/index.m3u8
    https://cors.videxhd.sbs/ID/720.m3u8     → la lista de esa calidad (DVR completo: atrasar / adelantar / volver al live; al terminar queda VOD con ENDLIST)
                                               el nombre sale de la altura grabada: 1080.m3u8, 720.m3u8, 480.m3u8, 360.m3u8, 160.m3u8 (auto.m3u8 si el origen no la dice)
    https://cors.videxhd.sbs/ID/live.m3u8    → solo en vivo (ventana corta, sin atrasar)
    https://cors.videxhd.sbs/ver/ID          → reproductor de prueba con -60 / -15 / +15 / +60 / EN VIVO
    /?p=EVENTO&u=estado devuelve el id y estos enlaces (también vale /?p=ID&u=estado).  REC_RUTA_NOMBRE=0 apaga las rutas viejas /EVENTO/index.m3u8.
  Rutas por nombre (compatibles, siguen activas por defecto):  /EVENTO/index.m3u8 (DVR directo)  /EVENTO/live.m3u8  /ver/EVENTO

  WHATSAPP COMO CDN (solo Python, con neonize): CADA .ts se sube a WhatsApp apenas se baja del origen. Nada queda en disco.
      Subida DIRECTA (por defecto): se sube sin cifrar (upload_newsletter) y WhatsApp devuelve una URL que se abre tal cual. Esa URL es la
      que va en index.m3u8 / live.m3u8.
      Al arrancar se hace UNA prueba (sube 7 KB, los lee de vuelta por la URL pública). Si WhatsApp no la acepta, se sube cifrado (un archivo por .ts)
      y este programa lo lee, lo descifra y lo sirve en /EVENTO/N.ts (la URL cifrada de WhatsApp no abre en un navegador).
      Si WhatsApp se cae, el .ts se guarda en disco como respaldo y se re-sube solo al volver (el m3u8 pasa a su URL de WhatsApp).
      Al terminar el evento index.m3u8 queda con ENDLIST (repetición completa). Ya NO se arma ningún mp4.   (consulta /?u=estado: ts_locales debe ser 0, modo_whatsapp dice cómo sube)
      VINCULAR:     abre /botqr en el navegador (QR, o código por número si estás en el mismo teléfono)
      PROBAR:       python3 app.py probar-wa          (QR en consola; sube un archivo de prueba y lo lee de vuelta)
      Variables: REC_WA=0 (desactiva)  REC_WA_SESION=videx-wa.sqlite3  REC_WA_DIRECTO=1 (0 = siempre cifrado)
                 REC_WA_CACHE_MB=128  REC_FFMPEG=/ruta/ffmpeg
                 REC_WA_TS_CORS=1  (el m3u8 lista los .ts por /cors?url=…, solo si el navegador bloquea la URL de WhatsApp por CORS)
      REC_UPLOADERS=wa (por defecto). "local" entra solo como respaldo si WhatsApp falla; mjj, litterbox, uguu, tmpfiles, 0x0 y catbox siguen
      disponibles como opción vieja (no se usan salvo que los pongas en REC_UPLOADERS).

  LOGO INCRUSTADO EN LOS .ts:  pon logo.png (o logo.jpg) junto a app.py (o REC_LOGO=/ruta/logo.png). Cada segmento se re-codifica con ffmpeg (x264) y el logo
      queda dentro del video; el audio se copia igual. Sin logo.png o sin ffmpeg se graba normal (sin logo). Origen cifrado con AES-128: sin logo.
      REC_LOGO=0 (apaga)  REC_LOGO_PCT=7 (alto del logo = 7% del alto del video: siempre pequeño, en 720p o en 1080p)  REC_LOGO_ALTO=0 (alto fijo en px; si > 0 manda sobre PCT)
      REC_LOGO_POS=x:y  (por defecto ARRIBA A LA DERECHA, tapando la marca del canal; arriba a la izquierda = 20:20)
      REC_LOGO_CRF=20 (calidad, menor = mejor)  REC_LOGO_PRESET=veryfast (ultrafast si el servidor no da abasto)  REC_LOGO_PARALELO=2 (ffmpeg a la vez)  REC_LOGO_HILOS=1 (hilos de cada ffmpeg)
      Probar:  python3 app.py probar-logo     (crea prueba-logo.ts con un video de prueba)

  SECRETOS (son DOS distintos):  REC_SECRET / línea ACCESS_SECRET = secreto del ORIGEN (firma la URL de eu-servidor1…)
                                 REC_CONTROL_SECRET              = secreto de CONTROL (firma iniciar / apagar / borrar)
  Probar el origen:  python3 app.py probar CANAL     (dice si el secreto del origen es correcto)

  Firma del ORIGEN: si defines REC_SECRET (el mismo ACCESS_SECRET de tu proxy), el .py firma solo la URL del origen:
      key = HMAC-SHA256(REC_SECRET, "CANAL|expires")   →  ...index.m3u8?key=KEY&expires=TIMESTAMP
  y la vuelve a firmar cada ~20 min / ante fallos, así la grabación no se corta cuando vence.

  Cron (el .py graba solo; el cron solo "toca el botón"), ejemplo partido a las 19:00 y corte a las 21:30:
      0 19 * * *   curl -s "http://127.0.0.1:8080$(python3 /opt/videx-rec/app.py firmar on liga1 disney17 120)"
      30 21 * * *  curl -s "http://127.0.0.1:8080$(python3 /opt/videx-rec/app.py firmar off liga1 disney17 120)"

  Instalar:   pip install -r requirements.txt   (y ffmpeg del sistema: apt install ffmpeg / pacman -S ffmpeg)
  Ejecutar:   python3 app.py
  systemd (/etc/systemd/system/videx-rec.service):
      [Unit]
      Description=VIDEX REC
      After=network-online.target
      [Service]
      WorkingDirectory=/opt/videx-rec
      Environment=REC_CONTROL_SECRET=pon-un-secreto-largo
      Environment=REC_SOURCE=https://eu-servidor1.ultra1.my.id/latamplay/{cp}/index.m3u8
      Environment=REC_SECRET=tu-ACCESS_SECRET
      ExecStart=/usr/bin/python3 /opt/videx-rec/app.py
      Restart=always
      [Install]
      WantedBy=multi-user.target
  Si se reinicia el servicio, las grabaciones en curso se reanudan solas (queda un corte/discontinuity).
"""

from __future__ import annotations

import collections
import gzip
import hmac
import http.client
import ipaddress
import json
import logging
import os
import re
import select
import signal
import socket
import ssl
import sys
import threading
import time
import urllib.parse
import zlib
import base64
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import hashlib
import math
import shutil
import unicodedata
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import parse_qs, urljoin, urlparse

import requests

VERSION = "3.0"
log = logging.getLogger("cors")

# ============================================================ configuracion


def _env(nombre: str, defecto: str = "") -> str:
    return os.environ.get(nombre, defecto).strip()


def _num(nombre: str, defecto, minimo=0, tipo=int):
    try:
        v = tipo(_env(nombre, str(defecto)))
    except ValueError:
        v = defecto
    return max(minimo, v)


def _bool(nombre: str, defecto: bool = False) -> bool:
    return _env(nombre, "1" if defecto else "0").lower() in ("1", "true", "si", "yes", "on")


def _lista(nombre: str) -> list:
    return [x.lower() for x in re.split(r"[,\s]+", _env(nombre)) if x]


def _patrones(nombre: str) -> list:
    return [p for p in (re.sub(r"^https?://", "", x).strip("/") for x in _lista(nombre)) if p]


class _Config:
    def __init__(self):
        self.host = _env("CORS_HOST", _env("REC_HOST", "0.0.0.0"))
        self.puerto = _num("SERVER_PORT", _num("PORT", _num("REC_PORT", 8080, 1), 1), 1)
        self.max_simultaneos = _num("CORS_MAX_SIMULTANEOS", 100, 1)
        self.timeout = _num("CORS_TIMEOUT", 25, 1)
        self.timeout_conexion = _num("CORS_TIMEOUT_CONEXION", 8, 1)
        self.keepalive = _num("CORS_KEEPALIVE", 30, 1)
        self.max_conexiones = _num("CORS_MAX_CONEXIONES", 512, 1)
        self.m3u8_max = 8 * 1024 * 1024
        self.cache_mb = _num("CORS_CACHE_MB", 64, 0)
        self.cache_item = int(_num("CORS_CACHE_ITEM_MB", 12, 1) * 1024 * 1024)
        self.ttl_segmento = _num("CORS_TTL_SEGMENTO", 60, 1, float)
        self.ttl_vod = _num("CORS_TTL_VOD", 60, 1, float)
        self.ttl_master = _num("CORS_TTL_MASTER", 10, 1, float)
        self.ttl_error = _num("CORS_TTL_ERROR", 2, 0, float)
        self.ttl_max_otro = _num("CORS_TTL_MAX_OTRO", 300, 1, float)
        self.ignorar_cc = _bool("CORS_IGNORAR_CACHE_CONTROL")
        self.rate = _num("CORS_RATE", 50, 0, float)
        self.rafaga = _num("CORS_RAFAGA", 150, 1, float)
        self.max_por_ip = _num("CORS_MAX_POR_IP", 30, 0)
        self.pool_max = _num("CORS_POOL_MAX", 64, 0)
        self.pool_idle = _num("CORS_POOL_IDLE", 20, 1, float)
        self.dns_ttl = _num("CORS_DNS_TTL", 60, 1, float)
        self.claves = [x for x in re.split(r"[,\s]+", _env("CORS_CLAVE")) if x]
        self.origenes_ok = _patrones("CORS_ORIGENES_PERMITIDOS")
        self.destinos_ok = _patrones("CORS_DESTINOS_PERMITIDOS")
        self.destinos_no = _patrones("CORS_DESTINOS_BLOQUEADOS")
        self.puertos_ok = {int(x) for x in _lista("CORS_PUERTOS") if x.isdigit()}
        self.permitir_privadas = _bool("CORS_PERMITIR_PRIVADAS")
        self.verificar_tls = _bool("CORS_VERIFICAR_TLS", True)
        self.confiar_proxy = _bool("CORS_CONFIAR_PROXY", True)  # por defecto: detras de Cloudflare
        self.ip_cabecera = _env("CORS_IP_CABECERA", "CF-Connecting-IP")
        self.proxy_saltos = _num("CORS_PROXY_SALTOS", 1, 1)
        self.prefijo = _env("CORS_PREFIJO")
        self.url_base = _env("CORS_URL_BASE")
        self.admin_clave = _env("CORS_ADMIN_CLAVE")
        self.log_acceso = _bool("CORS_LOG_ACCESO")
        self.log_nivel = _env("CORS_LOG_NIVEL", "INFO").upper()
        self.ua = _env(
            "CORS_UA",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
        )


CFG = _Config()


class _Stats:
    def __init__(self):
        self._c = collections.Counter()
        self._l = threading.Lock()
        self.inicio = time.time()

    def inc(self, clave: str, n: int = 1):
        with self._l:
            self._c[clave] += n

    def snap(self) -> dict:
        with self._l:
            return dict(self._c)


STATS = _Stats()

# ============================================================ red: anti-SSRF, DNS, conexiones

_NAT64 = ipaddress.ip_network("64:ff9b::/96")
_BOM = b"\xef\xbb\xbf"


def _ip_publica(ip) -> bool:
    if CFG.permitir_privadas:
        return True
    if ip.version == 6:
        if ip.ipv4_mapped is not None:
            return _ip_publica(ip.ipv4_mapped)
        if ip.sixtofour is not None:
            return _ip_publica(ip.sixtofour)
        if ip.teredo is not None:
            return False
        if ip in _NAT64:
            return _ip_publica(ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF))
    return ip.is_global and not ip.is_multicast


def _coincide(valor: str, patrones: list) -> bool:
    valor = (valor or "").lower()
    for p in patrones:
        if p == "*" or valor == p:
            return True
        if p.startswith("*.") and (valor == p[2:] or valor.endswith(p[1:])):
            return True
    return False


class _Resolver:
    """getaddrinfo con cache corta. Todas las IPs devueltas deben ser publicas."""

    def __init__(self):
        self._c = {}
        self._l = threading.Lock()

    def resolver(self, host: str) -> list:
        h = host.lower()
        ahora = time.monotonic()
        with self._l:
            e = self._c.get(h)
            if e and e[0] > ahora:
                return e[1]
        try:
            infos = socket.getaddrinfo(h, None, type=socket.SOCK_STREAM)
        except (socket.gaierror, UnicodeError):
            raise ValueError("el host no resuelve")
        v4, v6 = [], []
        for info in infos:
            ip = ipaddress.ip_address(info[4][0].split("%")[0])
            if not _ip_publica(ip):
                raise ValueError("destino no permitido")
            lista = v4 if ip.version == 4 else v6
            if str(ip) not in lista:
                lista.append(str(ip))
        ips = v4 + v6
        if not ips:
            raise ValueError("el host no resuelve")
        with self._l:
            if len(self._c) > 2048:
                self._c.clear()
            self._c[h] = (ahora + CFG.dns_ttl, ips)
        return ips


RESOLVER = _Resolver()


def _conectar(host: str, puerto: int, timeout) -> socket.socket:
    """Conecta SOLO a IPs ya validadas (evita DNS rebinding) y prueba varias si una falla."""
    ultimo = None
    for ip in RESOLVER.resolver(host)[:4]:
        try:
            s = socket.create_connection((ip, puerto), CFG.timeout_conexion)
        except OSError as e:
            ultimo = e
            continue
        s.settimeout(timeout)
        try:
            s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        except OSError:
            pass
        return s
    raise ultimo or OSError("sin ruta al host")


_SSL = ssl.create_default_context()
if not CFG.verificar_tls:
    _SSL.check_hostname = False
    _SSL.verify_mode = ssl.CERT_NONE


class _ConHTTP(http.client.HTTPConnection):
    def connect(self):
        self.sock = _conectar(self.host, self.port, self.timeout)


class _ConHTTPS(http.client.HTTPSConnection):
    def connect(self):
        s = _conectar(self.host, self.port, self.timeout)
        try:
            self.sock = self._context.wrap_socket(s, server_hostname=self.host)
        except Exception:
            s.close()
            raise


def _cerrar(con):
    try:
        con.close()
    except Exception:
        pass


def _viva(con) -> bool:
    """Una conexion inactiva que se vuelve 'legible' ya la cerro el otro lado."""
    s = con.sock
    if s is None:
        return False
    try:
        return not select.select([s], [], [], 0)[0]
    except Exception:
        return False


class _Pool:
    """Conexiones keep-alive al origen, por (esquema, host, puerto)."""

    def __init__(self):
        self._d = {}
        self._n = 0
        self._l = threading.Lock()

    def tomar(self, clave):
        ahora = time.monotonic()
        descartar, con = [], None
        with self._l:
            lista = self._d.get(clave)
            while lista:
                c, t = lista.pop()
                self._n -= 1
                if ahora - t <= CFG.pool_idle and _viva(c):
                    con = c
                    break
                descartar.append(c)
            if lista is not None and not lista:
                self._d.pop(clave, None)
        for c in descartar:
            _cerrar(c)
        return con

    def devolver(self, clave, con):
        with self._l:
            if self._n < CFG.pool_max:
                self._d.setdefault(clave, []).append((con, time.monotonic()))
                self._n += 1
                return
        _cerrar(con)

    def barrer(self):
        ahora, viejos = time.monotonic(), []
        with self._l:
            for clave in list(self._d):
                vivos = []
                for c, t in self._d[clave]:
                    if ahora - t > CFG.pool_idle:
                        viejos.append(c)
                        self._n -= 1
                    else:
                        vivos.append((c, t))
                if vivos:
                    self._d[clave] = vivos
                else:
                    del self._d[clave]
        for c in viejos:
            _cerrar(c)

    def cerrar_todo(self):
        with self._l:
            todo = [c for v in self._d.values() for c, _ in v]
            self._d.clear()
            self._n = 0
        for c in todo:
            _cerrar(c)

    @property
    def inactivas(self) -> int:
        return self._n


POOL = _Pool()

_RECONEXION_OK = (BrokenPipeError, ConnectionResetError, ConnectionAbortedError,
                  http.client.RemoteDisconnected, http.client.CannotSendRequest,
                  http.client.BadStatusLine, ssl.SSLError)


def _host_ascii(h: str) -> str:
    try:
        h.encode("ascii")
        return h
    except UnicodeEncodeError:
        try:
            return h.encode("idna").decode("ascii")
        except UnicodeError:
            raise ValueError("host no valido")


def _validar_destino(p):
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ValueError("url no valida")
    if p.username or p.password:
        raise ValueError("url con credenciales no permitida")
    h = p.hostname.lower()
    if CFG.destinos_no and _coincide(h, CFG.destinos_no):
        raise ValueError("destino bloqueado")
    if CFG.destinos_ok and not _coincide(h, CFG.destinos_ok):
        raise ValueError("destino no permitido")
    puerto = p.port or (443 if p.scheme == "https" else 80)  # p.port lanza ValueError si es invalido
    if CFG.puertos_ok and puerto not in CFG.puertos_ok:
        raise ValueError("puerto no permitido")


def _abrir(p, cab: dict, metodo: str):
    """Una peticion a un host (sin seguir redirecciones), reutilizando conexion si hay."""
    https = p.scheme == "https"
    host = _host_ascii(p.hostname)
    puerto = p.port or (443 if https else 80)
    clave = (p.scheme, host, puerto)
    ruta = urllib.parse.quote(p.path or "/", safe="/%:@!$&'()*+,;=-._~")
    if p.query:
        ruta += "?" + urllib.parse.quote(p.query, safe="/%:@!$&'()*+,;=-._~?[]")
    for intento in (0, 1):
        con = POOL.tomar(clave) if intento == 0 else None
        reutilizada = con is not None
        if con is None:
            kw = {"timeout": CFG.timeout}
            if https:
                kw["context"] = _SSL
            con = (_ConHTTPS if https else _ConHTTP)(host, puerto, **kw)
        try:
            con.request(metodo, ruta, headers=cab)
            resp = con.getresponse()
            STATS.inc("pool_reutilizada" if reutilizada else "pool_nueva")
            return con, resp, clave
        except Exception as e:
            _cerrar(con)
            if reutilizada and isinstance(e, _RECONEXION_OK):
                continue  # el origen cerro la conexion en reposo: reintenta con una nueva
            raise
    raise ConnectionError("no se pudo abrir la conexion")


def _listo(resp) -> bool:
    return resp.isclosed() and not resp.will_close


def _soltar(con, resp, clave):
    """Devuelve la conexion al pool si la respuesta se leyo entera; si no, la cierra."""
    try:
        if not resp.isclosed():
            resp.read(32768)
        ok = _listo(resp) and con.sock is not None
    except Exception:
        ok = False
    if ok:
        POOL.devolver(clave, con)
    else:
        _cerrar(con)


def _pedir(url: str, cab: dict, metodo: str):
    """Sigue hasta 5 redirecciones; cada salto se valida. Devuelve (con, resp, clave_pool, url_final)."""
    for _ in range(6):
        p = urllib.parse.urlsplit(url)
        _validar_destino(p)
        con, resp, clave = _abrir(p, cab, metodo)
        destino = resp.getheader("Location")
        if resp.status in (301, 302, 303, 307, 308) and destino:
            _soltar(con, resp, clave)
            url = urllib.parse.urljoin(url, destino)
            continue
        return con, resp, clave, url
    raise ValueError("demasiadas redirecciones")


# ---------- cabeceras de navegador y memoria de "que variante evita el 403"

_SEC = {
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "sec-ch-ua": '"Chromium";v="124", "Google Chrome";v="124", "Not-A.Brand";v="99"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
}


def _variantes(url: str, origin: str, referer: str, cli) -> list:
    p = urllib.parse.urlsplit(url)
    propio = f"{p.scheme}://{p.netloc.rsplit('@', 1)[-1]}"
    ref = referer or ((origin + "/") if origin else propio + "/")

    def armar(origin_h, referer_h, con_sec):
        c = {
            "User-Agent": CFG.ua,
            "Accept": cli.get("Accept") or "*/*",
            "Accept-Language": cli.get("Accept-Language") or "es-419,es;q=0.9,en;q=0.8",
            "Accept-Encoding": "identity",
        }
        if con_sec:
            c.update(_SEC)
            sitio = origin_h or referer_h
            mismo = (not sitio) or urllib.parse.urlsplit(sitio).netloc == p.netloc
            c["Sec-Fetch-Site"] = "same-origin" if mismo else "cross-site"
        if origin_h:
            c["Origin"] = origin_h
        if referer_h:
            c["Referer"] = referer_h
        for k in ("Range", "If-Range", "If-None-Match", "If-Modified-Since"):
            v = cli.get(k)
            if v:
                c[k] = v
        return c

    candidatas = [
        ("base", armar(origin or None, ref, True)),
        ("sin_origin", armar(None, ref, True)),
        ("ref_propio", armar(None, propio + "/", True)),
        ("simple", armar(None, ref, False)),
        ("simple_propio", armar(None, propio + "/", False)),
        ("minima", armar(None, None, False)),
    ]
    vistas, salida = [], []
    for nombre, cab in candidatas:
        if cab not in vistas:
            vistas.append(cab)
            salida.append((nombre, cab))
    return salida


class _MemoriaVariantes:
    def __init__(self):
        self._d = {}
        self._l = threading.Lock()

    def obtener(self, host):
        with self._l:
            e = self._d.get(host)
            if e and e[1] > time.monotonic():
                return e[0]
            self._d.pop(host, None)
            return None

    def recordar(self, host, nombre):
        with self._l:
            if len(self._d) > 1024:
                self._d.clear()
            self._d[host] = (nombre, time.monotonic() + 600)

    def olvidar(self, host):
        with self._l:
            self._d.pop(host, None)


MEM_VARIANTE = _MemoriaVariantes()


def _pedir_con_variantes(ped, cli, metodo: str):
    """Si el origen da 403 prueba otras cabeceras; recuerda la que funciono para ese host."""
    vs = _variantes(ped.url, ped.origin, ped.referer, cli)
    host = urllib.parse.urlsplit(ped.url).hostname or ""
    nombres = [n for n, _ in vs]
    orden = list(range(len(vs)))
    pref = MEM_VARIANTE.obtener(host)
    if pref in nombres:
        i = nombres.index(pref)
        orden = [i] + [k for k in orden if k != i]
    for n, i in enumerate(orden):
        con, resp, clave, final = _pedir(ped.url, vs[i][1], metodo)
        if resp.status != 403 or n == len(orden) - 1:
            if resp.status != 403 and i != 0:
                MEM_VARIANTE.recordar(host, vs[i][0])
            else:
                MEM_VARIANTE.olvidar(host)
            return con, resp, clave, final
        _soltar(con, resp, clave)
        STATS.inc("reintentos_403")


# ============================================================ cache, single-flight, limites

_NEGATIVOS = {403, 404, 410, 429, 500, 502, 503, 504}
_PENDIENTE = object()
_EXT_SEGMENTO = (".ts", ".m4s", ".m4a", ".m4v", ".mp4", ".aac", ".ac3", ".eac3", ".mp3", ".cmfv",
                 ".cmfa", ".cmft", ".vtt", ".webvtt", ".srt", ".key", ".bin", ".fmp4")
_TIPO_SEGMENTO = ("video/mp2t", "video/mp4", "video/iso.segment", "video/mpeg", "audio/",
                  "application/mp4", "text/vtt")


class _Entrada:
    __slots__ = ("estado", "cab", "cuerpo", "creada", "expira", "etag", "gz", "comprimible")


def _entrada(estado, cab, cuerpo, ttl, comprimible=False, etag="") -> _Entrada:
    e = _Entrada()
    e.estado, e.cab, e.cuerpo = estado, cab, cuerpo
    e.creada = time.monotonic()
    e.expira = e.creada + ttl
    e.etag, e.gz, e.comprimible = etag, None, comprimible
    return e


class _Cache:
    """LRU por bytes con caducidad."""

    def __init__(self, max_bytes: int):
        self.max_bytes = max_bytes
        self._d = collections.OrderedDict()
        self.bytes = 0
        self._l = threading.Lock()

    def __len__(self):
        return len(self._d)

    def obtener(self, k):
        with self._l:
            e = self._d.get(k)
            if e is None:
                return None
            if e.expira <= time.monotonic():
                del self._d[k]
                self.bytes -= len(e.cuerpo)
                return None
            self._d.move_to_end(k)
            return e

    def poner(self, k, e: _Entrada) -> bool:
        n = len(e.cuerpo)
        if n > self.max_bytes:
            return False
        with self._l:
            viejo = self._d.pop(k, None)
            if viejo is not None:
                self.bytes -= len(viejo.cuerpo)
            self._d[k] = e
            self.bytes += n
            while self.bytes > self.max_bytes and self._d:
                _, x = self._d.popitem(last=False)
                self.bytes -= len(x.cuerpo)
        return True

    def barrer(self):
        ahora = time.monotonic()
        with self._l:
            for k in [k for k, e in self._d.items() if e.expira <= ahora]:
                self.bytes -= len(self._d.pop(k).cuerpo)


CACHE = _Cache(CFG.cache_mb * 1024 * 1024) if CFG.cache_mb > 0 else None


class _Vuelos:
    """Single-flight: el primero que pide un recurso va al origen; los demas esperan su resultado."""

    def __init__(self):
        self._d = {}
        self._l = threading.Lock()

    def iniciar(self, clave):
        with self._l:
            ev = self._d.get(clave)
            if ev is not None:
                return ev, False
            ev = self._d[clave] = threading.Event()
            return ev, True

    def terminar(self, clave, ev):
        with self._l:
            if self._d.get(clave) is ev:
                del self._d[clave]
        ev.set()


VUELOS = _Vuelos()


class _Conocidos:
    """URLs que aparecieron dentro de una lista .m3u8 reescrita: son segmentos aunque se disfracen."""

    def __init__(self, maximo=20000):
        self._d = collections.OrderedDict()
        self._max = maximo
        self._l = threading.Lock()

    def anotar(self, url):
        h = hash(url)
        with self._l:
            self._d[h] = 1
            self._d.move_to_end(h)
            if len(self._d) > self._max:
                self._d.popitem(last=False)

    def __contains__(self, url):
        with self._l:
            return hash(url) in self._d


CONOCIDOS = _Conocidos()


class _Limitador:
    """Cubo de tokens + simultaneas por IP de cliente."""

    def __init__(self):
        self._d = {}
        self._l = threading.Lock()

    def entrar(self, ip):
        ahora = time.monotonic()
        with self._l:
            b = self._d.get(ip)
            if b is None:
                if len(self._d) > 20000:
                    self._podar(ahora)
                b = self._d[ip] = [CFG.rafaga, ahora, 0]
            if CFG.rate > 0:
                b[0] = min(CFG.rafaga, b[0] + (ahora - b[1]) * CFG.rate)
            b[1] = ahora
            if CFG.max_por_ip and b[2] >= CFG.max_por_ip:
                return "demasiadas conexiones simultaneas"
            if CFG.rate > 0:
                if b[0] < 1:
                    return "demasiadas peticiones, baja el ritmo"
                b[0] -= 1
            b[2] += 1
            return None

    def salir(self, ip):
        with self._l:
            b = self._d.get(ip)
            if b and b[2] > 0:
                b[2] -= 1

    def _podar(self, ahora):
        for ip in [i for i, b in self._d.items() if b[2] == 0 and ahora - b[1] > 60]:
            del self._d[ip]
        if len(self._d) > 20000:
            for ip in [i for i, b in self._d.items() if b[2] == 0]:
                del self._d[ip]


LIMITADOR = _Limitador()
_SEM = threading.Semaphore(CFG.max_simultaneos)

# ============================================================ listas HLS


def _ttl_lista(texto: str):
    """Cuanto tiempo se puede reutilizar una lista (None = no cachear)."""
    t = texto.lstrip("\ufeff \t\r\n")
    if not t.startswith("#EXTM3U"):
        return None
    if "#EXT-X-PART-INF" in t or "CAN-BLOCK-RELOAD" in t:
        return None  # HLS de baja latencia: necesita la lista fresca
    if "#EXT-X-ENDLIST" in t:
        return CFG.ttl_vod
    m = re.search(r"#EXT-X-TARGETDURATION:(\d+)", t)
    if not m:
        return CFG.ttl_master  # lista maestra o lista de canales
    return max(1.0, min(int(m.group(1)) / 3.0, 3.0))


_URI_RE = re.compile(r"""URI=(["'])(.*?)\1""")


def _reescribir_m3u8(texto: str, base_url: str, enlace) -> str:
    def prox(u: str) -> str:
        u = u.strip()
        if not u or u.lower().startswith("data:"):
            return u
        absoluta = urllib.parse.urljoin(base_url, u)
        if not absoluta[:8].lower().startswith(("http://", "https://")):
            return u
        CONOCIDOS.anotar(absoluta)
        return enlace(absoluta)

    salida = []
    for linea in texto.splitlines():
        s = linea.strip()
        if not s:
            salida.append(linea)
        elif s.startswith("#"):
            if "URI=" in s:
                linea = _URI_RE.sub(lambda m: "URI=" + m.group(1) + prox(m.group(2)) + m.group(1), linea)
            salida.append(linea)
        else:
            salida.append(prox(s))
    return "\n".join(salida) + "\n"


def _descomprimir(datos: bytes, enc: str, limite: int):
    """Descomprime gzip/deflate con tope de tamano (anti zip-bomb). None si falla."""
    intentos = [31] if enc in ("gzip", "x-gzip") else [zlib.MAX_WBITS, -zlib.MAX_WBITS]
    for wbits in intentos:
        try:
            salida = zlib.decompressobj(wbits).decompress(datos, limite + 1)
        except zlib.error:
            continue
        return salida if len(salida) <= limite else None
    return None


# ============================================================ peticion


class _Pedido:
    __slots__ = ("url", "origin", "referer", "reescribir", "clave", "sin_cache")

    def __init__(self, url, origin, referer, reescribir, clave, sin_cache):
        self.url, self.origin, self.referer = url, origin, referer
        self.reescribir, self.clave, self.sin_cache = reescribir, clave, sin_cache


_RUTAS = {"/cors", "/proxy"}
_SIN_CONTROL = re.compile(r"[\x00-\x1f\x7f]")


def _leer(path: str):
    """Saca los datos de /cors?url=X, /?url=X, /cors/X o /X. None si no es del proxy."""
    ruta, _, qs = path.partition("?")
    partes, origin, referer, clave, m, nc = [], "", "", "", "1", False
    for t in qs.split("&"):
        if t.startswith("origin="):
            origin = urllib.parse.unquote(t[7:])
        elif t in ("m=0", "m=1"):
            m = t[2:]
        elif t.startswith("cors_ref="):
            referer = urllib.parse.unquote(t[9:])
        elif t.startswith("cors_key="):
            clave = urllib.parse.unquote(t[9:])
        elif t.startswith("cors_nc="):
            nc = t[8:] == "1"
        elif t:
            partes.append(t)
    resto = ruta[1:]
    for prefijo in ("cors/", "proxy/"):
        if resto.startswith(prefijo):
            resto = resto[len(prefijo):]
    if re.match(r"(?i)https?(:|%3a)", resto):  # forma /URL
        url = resto + ("?" + "&".join(partes) if partes else "")
    elif ruta.rstrip("/") in _RUTAS or (ruta == "/" and qs.startswith(("url=", "origin="))):
        i = next((n for n, t in enumerate(partes) if t.startswith("url=")), None)
        if i is None:
            return _Pedido("", origin, referer, m != "0", clave, nc)
        url = partes[i][4:]
        if re.match(r"(?i)https?:", url):  # url sin codificar: sus &parametros son suyos
            url = "&".join([url] + partes[i + 1:])
    else:
        return None
    if re.match(r"(?i)https?%3a", url):
        url = urllib.parse.unquote(url)
    url = re.sub(r"(?i)^(https?):/*", r"\1://", url)  # algunos servidores juntan las //
    return _Pedido(url.strip(), origin, referer, m != "0", clave, nc)


def _origen_valido(valor: str) -> str:
    v = (valor or "").strip()
    if not v:
        return ""
    if "://" not in v:
        v = "https://" + v
    p = urllib.parse.urlsplit(v)
    if p.scheme not in ("http", "https") or not re.fullmatch(r"[A-Za-z0-9.\-:\[\]]+", p.netloc or ""):
        raise ValueError("origin no valido")
    return f"{p.scheme}://{p.netloc}"


def _referer_valido(valor: str) -> str:
    v = (valor or "").strip()
    if not v:
        return ""
    if len(v) > 2048 or _SIN_CONTROL.search(v):
        raise ValueError("referer no valido")
    p = urllib.parse.urlsplit(v)
    if p.scheme not in ("http", "https") or not p.netloc:
        raise ValueError("referer no valido")
    return urllib.parse.quote(v, safe="/:?&=%#@!$'()*+,;~-._[]")


def _enlace(base: str, url: str, ped: _Pedido) -> str:
    s = f"{base}?url={urllib.parse.quote(url, safe='')}"
    if ped.origin:
        s += "&origin=" + urllib.parse.quote(ped.origin, safe="")
    if ped.referer:
        s += "&cors_ref=" + urllib.parse.quote(ped.referer, safe="")
    if ped.clave:
        s += "&cors_key=" + urllib.parse.quote(ped.clave, safe="")
    return s


def _clasificar(final: str, tipo: str, por_ext: bool) -> str:
    if por_ext or "mpegurl" in tipo:
        return "lista"
    ruta = urllib.parse.urlsplit(final).path.lower()
    if final in CONOCIDOS or ruta.endswith(_EXT_SEGMENTO) or tipo.startswith(_TIPO_SEGMENTO):
        return "segmento"
    return "otro"


def _ttl_respuesta(estado: int, clase: str, cc: str):
    if not CFG.ignorar_cc and ("no-store" in cc or "private" in cc):
        return None
    if estado in _NEGATIVOS:
        return CFG.ttl_error or None
    if estado != 200:
        return None
    if clase == "lista":
        return _PENDIENTE
    if clase == "segmento":
        return CFG.ttl_segmento
    m = re.search(r"max-age=(\d+)", cc)
    if m and int(m.group(1)) > 0:
        return min(float(m.group(1)), CFG.ttl_max_otro)
    return None


def _etag_coincide(inm: str, etag: str) -> bool:
    def quitar(x: str) -> str:
        return re.sub(r"^W/", "", x.strip())

    return inm.strip() == "*" or quitar(etag) in [quitar(x) for x in inm.split(",")]


_ESCRITURA_ROTA = (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, socket.timeout,
                   TimeoutError, ssl.SSLError)


def _sin_claves(ruta: str) -> str:
    """Oculta k= / key= / cors_key= en los logs."""
    return re.sub(r"([?&](?:k|key|cors_key)=)[^&]*", r"\1***", ruta)


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = CFG.keepalive
    server_version = "cors-proxy/" + VERSION
    sys_version = ""

    # valores por defecto: send_error() puede llamar a end_headers() antes de que
    # _iniciar() corra (peticion mal formada, TLS contra un puerto HTTP, escaneos...)
    _estado = 0
    _bytes = 0
    _cache = "-"
    _vary = ()
    _cabeceras_enviadas = False

    # ---- silencio de la clase base (el log lo hacemos nosotros)
    def log_message(self, *a):
        pass

    def log_request(self, *a):
        pass

    def log_error(self, *a):
        pass

    def version_string(self):
        return self.server_version

    def send_response(self, code, message=None):
        self._estado = code
        STATS.inc(f"http_{code // 100}xx")
        super().send_response(code, message)

    def end_headers(self):
        if self._vary:
            self.send_header("Vary", ", ".join(sorted(self._vary)))
        self._cabeceras_enviadas = True
        super().end_headers()

    # ---- metodos
    def do_GET(self):
        self._despachar()

    do_HEAD = do_OPTIONS = do_GET

    def _no_permitido(self):
        self._iniciar()
        self.close_connection = True  # el cuerpo (si hay) no se lee: no reutilizar la conexion
        self._error(405, "metodo no permitido", {"Allow": "GET, HEAD, OPTIONS"})

    do_POST = do_PUT = do_DELETE = do_PATCH = _no_permitido

    def _iniciar(self):
        self._estado = 0
        self._bytes = 0
        self._cache = "-"
        self._vary = set()
        self._cabeceras_enviadas = False
        self._llamante = self._origen_llamante()

    def _despachar(self):
        t0 = time.monotonic()
        self._iniciar()
        STATS.inc("peticiones")
        STATS.inc("activas")
        try:
            self._atender()
        except _ESCRITURA_ROTA:
            self.close_connection = True
        except Exception:
            log.exception("error interno atendiendo %s", _sin_claves(self.path)[:200])
            self.close_connection = True
            if not self._cabeceras_enviadas:
                try:
                    self._error(500, "error interno")
                except Exception:
                    pass
        finally:
            STATS.inc("activas", -1)
            if CFG.log_acceso:
                log.info("%s %s %s %s %dB %dms cache=%s", self._ip_cliente(), self.command,
                         _sin_claves(self.path)[:160], self._estado, self._bytes,
                         (time.monotonic() - t0) * 1000, self._cache)

    # ---- utilidades de cabeceras
    def _origen_llamante(self) -> str:
        o = (self.headers.get("Origin") or "").strip()
        if not o or o == "null":
            r = (self.headers.get("Referer") or "").strip()
            p = urllib.parse.urlsplit(r) if r else None
            o = f"{p.scheme}://{p.netloc}" if p and p.scheme and p.netloc else ""
        return o

    def _origen_permitido(self) -> bool:
        if not CFG.origenes_ok:
            return True
        if not self._llamante:
            return False
        return _coincide(urllib.parse.urlsplit(self._llamante).hostname or "", CFG.origenes_ok)

    def _ip_cliente(self) -> str:
        ip = self.client_address[0]
        if CFG.confiar_proxy:
            v = self.headers.get(CFG.ip_cabecera) or ""
            partes = [x.strip() for x in v.split(",") if x.strip()]
            if partes:
                cand = partes[-CFG.proxy_saltos] if len(partes) >= CFG.proxy_saltos else partes[0]
                try:
                    ipaddress.ip_address(cand)
                    ip = cand
                except ValueError:
                    pass
        return ip

    def _es_si_mismo(self, url: str) -> bool:
        """True si la url apunta al propio proxy (mismo host y puerto segun la cabecera Host)."""
        try:
            p = urllib.parse.urlsplit(url)
            hp = urllib.parse.urlsplit("//" + (self.headers.get("Host") or ""))
            if (p.hostname or "") != (hp.hostname or "").lower():
                return False
            destino = p.port or (443 if p.scheme == "https" else 80)
            mios = {hp.port} if hp.port else {80, 443}  # sin puerto: detras de un proxy inverso
            return destino in mios
        except ValueError:
            return True

    def _base_proxy(self) -> str:
        if CFG.url_base:
            return CFG.url_base.rstrip("/") + "/cors"
        pref = CFG.prefijo
        if not pref and CFG.confiar_proxy:
            pref = (self.headers.get("X-Forwarded-Prefix") or "").strip()
        pref = "/" + pref.strip("/") if pref.strip("/") else ""
        if not re.fullmatch(r"[A-Za-z0-9/_.\-]*", pref):
            pref = ""
        return pref + "/cors"

    def _cab_cors(self):
        if CFG.origenes_ok and self._llamante and self._origen_permitido():
            self.send_header("Access-Control-Allow-Origin", self._llamante)
            self._vary.add("Origin")
        else:
            self.send_header("Access-Control-Allow-Origin", "*")
        pedidas = self.headers.get("Access-Control-Request-Headers") or ""
        if not re.fullmatch(r"[A-Za-z0-9,\- ]{1,1024}", pedidas):
            pedidas = "Range, Content-Type, Accept, If-Range, If-None-Match, If-Modified-Since, X-Proxy-Key"
        self.send_header("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", pedidas)
        self.send_header("Access-Control-Expose-Headers",
                         "Content-Length, Content-Range, Accept-Ranges, Content-Type, ETag, "
                         "Last-Modified, Age, X-Proxy-Cache")
        self.send_header("Access-Control-Max-Age", "86400")
        self.send_header("Cross-Origin-Resource-Policy", "cross-origin")
        self.send_header("Timing-Allow-Origin", "*")
        self.send_header("X-Content-Type-Options", "nosniff")

    def _responder(self, codigo, cuerpo=b"", tipo="text/plain; charset=utf-8", extra=None,
                   cache="no-store"):
        self.send_response(codigo)
        self._cab_cors()
        if codigo != 204:
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", cache)
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD" and codigo not in (204, 304) and cuerpo:
            self.wfile.write(cuerpo)
            self._bytes += len(cuerpo)

    def _error(self, codigo, texto, extra=None):
        self._responder(codigo, texto.encode("utf-8"), extra=extra)

    def _json(self, datos, codigo=200):
        self._responder(codigo, json.dumps(datos, ensure_ascii=False).encode("utf-8"),
                        "application/json; charset=utf-8")

    # ---- enrutado
    def _atender(self):
        base = self.path.split("?", 1)[0]
        if base in ("/health", "/salud", "/healthz"):
            self._json({"estado": "ok", "version": VERSION})
            return
        if base in ("/stats", "/estadisticas"):
            self._stats()
            return
        if base == "/favicon.ico":
            self._responder(204)
            return
        ped = _leer(self.path)
        if ped is None:
            if self.command == "OPTIONS":
                self._responder(404)
            else:
                self._responder(200, b"Proxy CORS activo. Uso: /cors?url=URL&origin=SITIO")
            return
        if self.command == "OPTIONS":
            extra = {}
            if self.headers.get("Access-Control-Request-Private-Network") == "true":
                extra["Access-Control-Allow-Private-Network"] = "true"
            self._responder(204, extra=extra)
            return
        self._servir(ped)

    def _stats(self):
        k = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get("key", [""])[0]
        k = k or self.headers.get("X-Admin-Key") or ""
        if not CFG.admin_clave or not hmac.compare_digest(k.encode(), CFG.admin_clave.encode()):
            self._error(404, "no encontrado")
            return
        c = STATS.snap()
        aciertos = c.get("cache_hit", 0) + c.get("cache_unido", 0)
        total = aciertos + c.get("cache_miss", 0)
        self._json({
            "version": VERSION,
            "uptime_s": int(time.time() - STATS.inicio),
            "cache": ({"entradas": len(CACHE), "mb": round(CACHE.bytes / 1048576, 2),
                       "limite_mb": CFG.cache_mb, "aciertos": round(aciertos / total, 3) if total else None}
                      if CACHE else None),
            "pool_inactivas": POOL.inactivas,
            "contadores": c,
        })

    def _servir(self, ped: _Pedido):
        if not ped.url:
            self._error(400, "usa /cors?url=URL&origin=SITIO")
            return
        if len(ped.url) > 8192:
            self._error(414, "url demasiado larga")
            return
        if not self._origen_permitido():
            self._error(403, "sitio no autorizado")
            return
        if CFG.claves:
            k = ped.clave or self.headers.get("X-Proxy-Key") or ""
            if not any(hmac.compare_digest(k.encode(), c.encode()) for c in CFG.claves):
                STATS.inc("clave_invalida")
                self._error(401, "clave invalida o ausente")
                return
            ped.clave = k  # se propaga a los enlaces de las listas reescritas
        try:
            ped.origin = _origen_valido(ped.origin)
            ped.referer = _referer_valido(ped.referer)
            if ped.referer and not ped.origin:
                p = urllib.parse.urlsplit(ped.referer)
                ped.origin = f"{p.scheme}://{p.netloc}"
        except ValueError as e:
            self._error(400, str(e))
            return
        if self._es_si_mismo(ped.url):
            self._error(400, "destino no permitido")  # que no se llame a si mismo
            return
        ip = self._ip_cliente()
        motivo = LIMITADOR.entrar(ip)
        if motivo:
            STATS.inc("limitado")
            self._error(429, motivo, {"Retry-After": "1"})
            return
        try:
            self._procesar(ped)
        finally:
            LIMITADOR.salir(ip)

    # ---- cache + single-flight
    def _procesar(self, ped: _Pedido):
        metodo = "HEAD" if self.command == "HEAD" else "GET"
        base = self._base_proxy()
        candidato = (metodo == "GET" and CACHE is not None and not ped.sin_cache
                     and not self.headers.get("Range") and not self.headers.get("If-Range"))
        clave = (ped.url, ped.origin, ped.referer, ped.reescribir, base, ped.clave) if candidato else None
        ev, lider = None, False
        if candidato:
            ent = CACHE.obtener(clave)
            if ent is not None:
                STATS.inc("cache_hit")
                self._enviar_entrada(ent, "HIT")
                return
            ev, lider = VUELOS.iniciar(clave)
            if not lider:
                ev.wait(min(CFG.timeout, 15))
                ent = CACHE.obtener(clave)
                if ent is not None:
                    STATS.inc("cache_unido")
                    self._enviar_entrada(ent, "COALESCED")
                    return
                ev = None  # el lider fallo o no era cacheable: vamos por cuenta propia
            STATS.inc("cache_miss")
        liberar = (lambda: VUELOS.terminar(clave, ev)) if lider else (lambda: None)
        try:
            if not _SEM.acquire(timeout=5):
                STATS.inc("rechazo_ocupado")
                self._error(503, "proxy ocupado", {"Retry-After": "2"})
                return
            try:
                self._al_origen(ped, metodo, base, clave, liberar)
            finally:
                _SEM.release()
        finally:
            liberar()

    def _al_origen(self, ped, metodo, base, clave, liberar):
        try:
            con, resp, clave_pool, final = _pedir_con_variantes(ped, self.headers, metodo)
        except ValueError as e:
            self._error(400, str(e)[:80])
            return
        except (socket.timeout, TimeoutError):
            self._error(504, "el origen tardo demasiado")
            return
        except Exception as e:
            log.warning("fallo %s -> %r", ped.url[:120], e)
            self._error(502, "no pude conectar con el origen")
            return
        STATS.inc("origen_peticiones")
        reutilizable = False
        try:
            reutilizable = self._responder_desde(resp, final, ped, metodo, base, clave, liberar)
        except _ESCRITURA_ROTA:
            self.close_connection = True
        except (http.client.HTTPException, OSError) as e:
            log.debug("origen cortado %s -> %r", ped.url[:120], e)
            self.close_connection = True
            if not self._cabeceras_enviadas:
                self._error(502, "el origen se corto")
        finally:
            if reutilizable:
                POOL.devolver(clave_pool, con)
            else:
                _cerrar(con)

    # ---- respuesta al cliente
    def _responder_desde(self, resp, final, ped, metodo, base, clave, liberar) -> bool:
        estado = resp.status
        tipo = (resp.getheader("Content-Type") or "").lower()
        enc = (resp.getheader("Content-Encoding") or "").lower().strip()
        cc = (resp.getheader("Cache-Control") or "").lower()
        try:
            largo = int(resp.getheader("Content-Length"))
            largo = largo if largo >= 0 else None
        except (TypeError, ValueError):
            largo = None
        por_ext = urllib.parse.urlsplit(final).path.lower().endswith((".m3u8", ".m3u"))
        prefijo = b""

        # 1) listas HLS: reescribir para que todo pase por el proxy
        if (ped.reescribir and metodo == "GET" and estado == 200
                and (por_ext or "mpegurl" in tipo
                     or (enc in ("", "identity") and (not tipo or "text" in tipo or "octet" in tipo)))):
            plano = None
            if enc in ("", "identity"):
                prefijo = resp.read(64)
                if prefijo.lstrip(_BOM + b" \t\r\n").startswith(b"#EXTM3U"):
                    resto = resp.read(CFG.m3u8_max + 1)
                    if len(resto) > CFG.m3u8_max:
                        liberar()
                        self._error(502, "lista demasiado grande")
                        return False
                    plano = prefijo + resto
            elif enc in ("gzip", "x-gzip", "deflate"):
                crudo = resp.read(CFG.m3u8_max + 1)
                if len(crudo) > CFG.m3u8_max:
                    liberar()
                    self._error(502, "lista demasiado grande")
                    return False
                plano = _descomprimir(crudo, enc, CFG.m3u8_max)
                if plano is None or not plano.lstrip(_BOM + b" \t\r\n").startswith(b"#EXTM3U"):
                    plano, prefijo = None, crudo
            if plano is not None:
                return self._enviar_lista(plano, final, ped, base, clave, liberar, resp)

        # 2) contenido cacheable (segmentos, claves, listas sin reescribir, errores del origen)
        if clave is not None and metodo == "GET":
            clase = _clasificar(final, tipo, por_ext)
            ttl = _ttl_respuesta(estado, clase, cc)
            if ttl is not None:
                limite = CFG.cache_item if estado == 200 else 65536
                if largo is None or largo <= limite:
                    buf, fin = bytearray(prefijo), False
                    while len(buf) <= limite:
                        t = resp.read(65536)
                        if not t:
                            fin = True
                            break
                        buf += t
                    if fin and (largo is None or len(buf) == largo):
                        STATS.inc("bytes_origen", len(buf))
                        cuerpo = bytes(buf)
                        if ttl is _PENDIENTE:
                            ttl = _ttl_lista(cuerpo.decode("utf-8", "replace"))
                        cab = [(k, resp.getheader(k)) for k in
                               ("Content-Type", "ETag", "Last-Modified", "Content-Disposition",
                                "Content-Encoding") if resp.getheader(k)]
                        if estado != 200:
                            ccl = "no-store"
                        elif clase == "lista":
                            ccl = "no-cache"
                        else:
                            ccl = resp.getheader("Cache-Control") or "public, max-age=60"
                        cab.append(("Cache-Control", ccl))
                        ent = _entrada(estado, cab, cuerpo, ttl or 0, etag=resp.getheader("ETag") or "")
                        marca = "BYPASS"
                        if ttl and CACHE.poner(clave, ent):
                            marca = "MISS"
                        liberar()
                        self._enviar_entrada(ent, marca)
                        return _listo(resp)
                    prefijo = bytes(buf)  # demasiado grande o cortado: seguimos en streaming

        # 3) streaming directo (videos largos, Range, HEAD, lo no cacheable)
        liberar()
        return self._stream(resp, prefijo, largo, metodo)

    def _enviar_lista(self, plano, final, ped, base, clave, liberar, resp) -> bool:
        texto = plano.decode("utf-8", "replace").lstrip("\ufeff")
        cuerpo = _reescribir_m3u8(texto, final, lambda u: _enlace(base, u, ped)).encode("utf-8")
        STATS.inc("bytes_origen", len(plano))
        STATS.inc("listas_reescritas")
        ttl = _ttl_lista(texto)
        etag = 'W/"%08x-%d"' % (zlib.crc32(cuerpo), len(cuerpo))
        ent = _entrada(200, [("Content-Type", "application/vnd.apple.mpegurl"), ("ETag", etag),
                             ("Cache-Control", "no-cache")], cuerpo, ttl or 0, True, etag)
        marca = "BYPASS"
        if clave is not None and ttl and CACHE.poner(clave, ent):
            marca = "MISS"
        liberar()
        self._enviar_entrada(ent, marca)
        return _listo(resp)

    def _enviar_entrada(self, ent: _Entrada, marca: str):
        """Responde desde memoria (cache o respuesta ya leida entera)."""
        self._cache = marca
        inm = self.headers.get("If-None-Match")
        if ent.estado == 200 and ent.etag and inm and _etag_coincide(inm, ent.etag):
            self.send_response(304)
            self._cab_cors()
            self.send_header("ETag", ent.etag)
            self.send_header("X-Proxy-Cache", marca)
            self.end_headers()
            return
        cuerpo, comprimido = ent.cuerpo, False
        if ent.comprimible:
            self._vary.add("Accept-Encoding")
            if len(cuerpo) >= 1024 and "gzip" in (self.headers.get("Accept-Encoding") or "").lower():
                if ent.gz is None:
                    ent.gz = gzip.compress(cuerpo, 5)
                cuerpo, comprimido = ent.gz, True
        self.send_response(ent.estado)
        self._cab_cors()
        for k, v in ent.cab:
            self.send_header(k, v)
        if comprimido:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Age", str(int(time.monotonic() - ent.creada)))
        self.send_header("X-Proxy-Cache", marca)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(cuerpo)
            self._bytes += len(cuerpo)
            STATS.inc("bytes_cliente", len(cuerpo))

    def _stream(self, resp, prefijo: bytes, largo, metodo: str) -> bool:
        """Pasa la respuesta del origen tal cual, sin guardarla en memoria."""
        self._cache = "BYPASS"
        estado = resp.status
        tipo = (resp.getheader("Content-Type") or "").lower()
        sin_cuerpo = metodo == "HEAD" or estado in (204, 304) or 100 <= estado < 200
        self.send_response(estado)
        self._cab_cors()
        for k in ("Content-Type", "Content-Range", "Accept-Ranges", "ETag", "Last-Modified",
                  "Content-Encoding", "Content-Disposition"):
            v = resp.getheader(k)
            if v:
                self.send_header(k, v)
        chunked = False
        if largo is not None and estado not in (204, 304):
            self.send_header("Content-Length", str(largo))
        elif not sin_cuerpo:
            if self.request_version == "HTTP/1.1":
                self.send_header("Transfer-Encoding", "chunked")
                chunked = True
            else:
                self.send_header("Connection", "close")
        self.send_header("Cache-Control", resp.getheader("Cache-Control") or "public, max-age=60")
        self.send_header("X-Proxy-Cache", "BYPASS")
        if any(t in tipo for t in ("html", "xml", "svg")):
            self.send_header("Content-Security-Policy", "sandbox")  # no ejecutar paginas ajenas con nuestro origen
        self.end_headers()
        if sin_cuerpo:
            resp.read()
            return _listo(resp)
        enviados = 0
        try:
            bloque = prefijo
            while True:
                if bloque:
                    if chunked:
                        self.wfile.write(b"%X\r\n%s\r\n" % (len(bloque), bloque))
                    else:
                        self.wfile.write(bloque)
                    enviados += len(bloque)
                bloque = resp.read(65536)
                if not bloque:
                    break
            if chunked:
                self.wfile.write(b"0\r\n\r\n")
        except (OSError, http.client.HTTPException):
            self.close_connection = True  # sin terminador: el cliente ve el corte
            self._bytes += enviados
            STATS.inc("bytes_cliente", enviados)
            return False
        self._bytes += enviados
        STATS.inc("bytes_cliente", enviados)
        STATS.inc("bytes_origen", enviados)
        if largo is not None and enviados != largo:
            self.close_connection = True  # el origen se corto antes de tiempo
            return False
        return _listo(resp)


# ============================================================ servidor


class _Servidor(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 256
    address_family = socket.AF_INET6 if ":" in CFG.host else socket.AF_INET

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._cupo = threading.BoundedSemaphore(CFG.max_conexiones)

    def process_request(self, request, client_address):
        if not self._cupo.acquire(blocking=False):
            STATS.inc("conexiones_rechazadas")
            try:
                request.sendall(b"HTTP/1.1 503 Service Unavailable\r\nContent-Length: 0\r\n"
                                b"Connection: close\r\nRetry-After: 2\r\n\r\n")
            except OSError:
                pass
            self.shutdown_request(request)
            return
        super().process_request(request, client_address)

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._cupo.release()

    def handle_error(self, request, client_address):
        exc = sys.exc_info()[1]
        if isinstance(exc, (ConnectionError, socket.timeout, ssl.SSLError)):
            return
        log.exception("error en la conexion de %s", client_address[0])


def _mantenimiento():
    while True:
        time.sleep(5)
        try:
            POOL.barrer()
            if CACHE:
                CACHE.barrer()
        except Exception:
            log.exception("error en mantenimiento")


# ═══════════════════════════ CONFIG (también por variables de entorno) ═══════════════════════════
DATA_DIR        = os.environ.get("REC_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "grabaciones"))
PUBLIC_URL      = os.environ.get("REC_PUBLIC_URL", "https://cors.videxhd.sbs")   # dominio que sale en los enlaces
ORIGEN_BASE     = (os.environ.get("REC_ORIGEN", "").strip() or "https://eu-servidor1.ultra1.my.id").rstrip("/")   # servidor de origen
SOURCE_TEMPLATE = os.environ.get("REC_SOURCE", ORIGEN_BASE + "/latamplay/{cp}/index.m3u8")
ACCESS_SECRET   = "CAMBIA_ESTO_POR_TU_SECRET_SEGURO"                                         # secreto del ORIGEN (el mismo ACCESS_SECRET de ultra1); cámbialo aquí y en el origen a la vez, o usa la variable REC_SECRET
SECRET          = os.environ.get("REC_SECRET", ACCESS_SECRET)    # secreto del ORIGEN (firma la URL del m3u8 de origen)
CONTROL_SECRET  = os.environ.get("REC_CONTROL_SECRET", "MiServidor!2026@Ultra#VPS")   # secreto de CONTROL: firma iniciar/apagar/borrar (NO es el del origen)
FIRMA_MAX       = int(os.environ.get("REC_FIRMA_MAX", "86400"))  # s: duración máxima de una firma de control
SIGN_TTL        = int(os.environ.get("REC_SIGN_TTL", "3600"))    # s de validez de cada firma
RESOLVE_EVERY   = 1200                                           # s: se vuelve a pedir/firmar la playlist principal
UA              = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"

LIVE_WINDOW     = 10          # segmentos que lleva live.m3u8
START_SEGS      = 6           # al iniciar, cuántos segmentos del final de la playlist se toman (colchón hacia atrás)
IDLE_STOP       = 900         # s sin segmentos nuevos → se finaliza solo (cubre entretiempo)
MAX_RECORD      = 6 * 3600    # tope de tiempo por sesión de grabación
MAX_ACTIVAS     = 10          # grabaciones simultáneas
KEEP_HOURS      = 72          # borra grabaciones finalizadas con más de N horas (0 = nunca)

# ── Litterbox: los .ts se suben allí y el m3u8 usa la URL completa ──
LITTER_API      = os.environ.get("REC_LITTER_API", "https://litterbox.catbox.moe/resources/internals/api.php")
LITTER_TIME     = os.environ.get("REC_LITTER_TIME", "12h")       # vida de cada archivo: 1h | 12h | 24h | 72h
if LITTER_TIME not in ("1h", "12h", "24h", "72h"): LITTER_TIME = "12h"
# Proveedores en orden de preferencia (REC_UPLOADERS="litterbox,uguu,tmpfiles,0x0,catbox,local"). Si uno falla/bloquea,
# se salta durante un rato y se usa el siguiente. "local" guarda el .ts en disco y lo sirve este mismo programa (nunca falla).
def _asegurar_magic():
    """neonize necesita 'magic' (libmagic del sistema). Si el hosting no la tiene, se usa un detector de tipos en Python puro."""
    try:
        import magic  # noqa: F401
        return
    except ImportError:
        pass
    import types, mimetypes

    def from_buffer(b, mime=False):
        b = bytes(b[:4096])
        for firma, tipo in ((b"\xff\xd8\xff", "image/jpeg"), (b"\x89PNG", "image/png"), (b"GIF8", "image/gif"),
                            (b"%PDF", "application/pdf"), (b"OggS", "audio/ogg"), (b"ID3", "audio/mpeg"),
                            (b"\x1aE\xdf\xa3", "video/webm"), (b"PK\x03\x04", "application/zip")):
            if b.startswith(firma): return tipo
        if b[:4] == b"RIFF" and b[8:12] == b"WEBP": return "image/webp"
        if b[4:8] == b"ftyp": return "video/mp4"
        if len(b) > 188 and b[0] == 0x47 and b[188] == 0x47: return "video/mp2t"
        return "application/octet-stream"

    def from_file(ruta, mime=False):
        with open(ruta, "rb") as f: tipo = from_buffer(f.read(4096))
        return tipo if tipo != "application/octet-stream" else (mimetypes.guess_type(str(ruta))[0] or tipo)

    m = types.ModuleType("magic")
    m.from_buffer, m.from_file = from_buffer, from_file
    sys.modules["magic"] = m


# ── WhatsApp como CDN (neonize). Ver la documentación de arriba. ──
WA_ACTIVO       = os.environ.get("REC_WA", "1") not in ("0", "no", "false")
WA_SESION       = os.environ.get("REC_WA_SESION", "videx-wa.sqlite3")                         # archivo de la sesión de WhatsApp (se crea solo)
WA_DIRECTO      = os.environ.get("REC_WA_DIRECTO", "1") not in ("0", "no", "false")           # subir SIN cifrar (canal): WhatsApp da una URL que se abre directo
WA_TS_CORS      = os.environ.get("REC_WA_TS_CORS", "0") in ("1", "si", "true")                # el m3u8 lista los .ts a través de /cors?url=… (si el navegador bloquea la URL de WhatsApp por CORS)
WA_CACHE_B      = int(float(os.environ.get("REC_WA_CACHE_MB", "128") or 128) * 1048576)        # caché en RAM de lo bajado de WhatsApp
FFMPEG          = os.environ.get("REC_FFMPEG", "") or shutil.which("ffmpeg") or ""
# Logo incrustado en cada .ts (ffmpeg re-codifica el video). Se activa solo si existe logo.png y hay ffmpeg.
def _logo_defecto():
    d = os.path.dirname(os.path.abspath(__file__))
    for n in ("logo.png", "logo.jpg", "logo.jpeg", "logo.webp"):
        if os.path.isfile(os.path.join(d, n)): return os.path.join(d, n)
    return os.path.join(d, "logo.png")


LOGO_PATH       = os.environ.get("REC_LOGO", "").strip() or _logo_defecto()
LOGO_APAGADO    = os.environ.get("REC_LOGO", "").strip().lower() in ("0", "no", "false")
LOGO_ACTIVO     = (not LOGO_APAGADO) and bool(FFMPEG) and os.path.isfile(LOGO_PATH)
LOGO_POS        = os.environ.get("REC_LOGO_POS", "main_w-overlay_w-main_w*0.02:main_h*0.02").strip() or "main_w-overlay_w-main_w*0.02:main_h*0.02"   # x:y (arriba a la derecha por defecto)
LOGO_ALTO       = int(float(os.environ.get("REC_LOGO_ALTO", "0") or 0))                          # alto fijo del logo en px (0 = usar LOGO_PCT)
LOGO_PCT        = float(os.environ.get("REC_LOGO_PCT", "7") or 7)                               # alto del logo = este % del alto del video
LOGO_CRF        = int(float(os.environ.get("REC_LOGO_CRF", "20") or 20))
LOGO_PRESET     = os.environ.get("REC_LOGO_PRESET", "veryfast").strip() or "veryfast"
LOGO_PARALELO   = max(1, int(float(os.environ.get("REC_LOGO_PARALELO", "2") or 2)))
LOGO_HILOS      = max(1, int(float(os.environ.get("REC_LOGO_HILOS", "1") or 1)))                  # hilos de CADA ffmpeg (pocos: los contenedores limitan los hilos)
LOGO_TIMEOUT    = 60
# Proveedores de subida, en orden. Por defecto "wa": cada .ts se sube a WhatsApp apenas se baja (nada queda en disco).
# "local" solo entra como RESPALDO si WhatsApp falla (se re-sube solo al volver). mjj/litterbox/uguu/tmpfiles/0x0/catbox siguen siendo opcionales.
UPLOADERS       = [x.strip().lower() for x in os.environ.get("REC_UPLOADERS", "wa" if WA_ACTIVO else "local").split(",") if x.strip()]
MJJ_TTL         = max(10, min(1440, int(os.environ.get("REC_MJJ_TTL", "1440") or 1440)))   # minutos de vida en mjj.tools (máx. 1440 = 24 h)
UPLOAD_PROXY    = os.environ.get("REC_UPLOAD_PROXY", "")          # opcional: http://user:pass@host:puerto (si el hosting tiene la IP bloqueada)
CATBOX_USERHASH = os.environ.get("REC_CATBOX_USERHASH", "")       # opcional (catbox.moe permanente)
RUTA_NOMBRE    = os.environ.get("REC_RUTA_NOMBRE", "1") not in ("0", "no", "false")   # 0 = solo se sirve por id (/ID/...), no por nombre de evento
OFF_PUBLICO     = os.environ.get("REC_OFF_PUBLICO", "1") not in ("0", "no", "false")   # /EVENTO/CANAL?off=1 apaga SIN firma (0 = desactivar)
BLOCK_COOLDOWN  = 600         # s: un proveedor que responde 403/429/451 se salta este tiempo
SOFT_COOLDOWN   = 30          # s: ante otros fallos (timeout, 5xx) se salta este tiempo
LOCAL_MARK      = "local:"    # valor interno: el segmento quedó en disco, el m3u8 usa la ruta relativa N.ts
UP_STATE        = {"bad": {}, "ok": "", "lock": threading.Lock()}
# Respaldo local: si TODOS los proveedores están en pausa/fallan, el .ts se guarda en disco (nunca se pierde) y
# luego un hilo lo re-sube en segundo plano cuando un proveedor vuelve. REC_RESPALDO_LOCAL=0 para desactivarlo.
RESPALDO_LOCAL  = os.environ.get("REC_RESPALDO_LOCAL", "1") not in ("0", "no", "false")
if RESPALDO_LOCAL and "local" not in UPLOADERS: UPLOADERS.append("local")
RESUBIR_LOCAL   = os.environ.get("REC_RESUBIR", "1") not in ("0", "no", "false")   # re-subir en 2º plano los .ts que quedaron en disco
RATE_COOLDOWN   = 90          # s: primera pausa ante un 429 sin Retry-After (se duplica en 429 seguidos, hasta BLOCK_COOLDOWN)
PROV_MAX_CONC   = {"mjj": int(os.environ.get("REC_MJJ_SIMULTANEOS", "2") or 2)}   # subidas a la vez por proveedor (todas las grabaciones juntas)
PROV_GAP_INI    = {"mjj": float(os.environ.get("REC_MJJ_INTERVALO", "0.7") or 0.7)} # s mínimos entre subidas a un proveedor (se auto-ajusta)
PROV_GAP_MAX    = 8.0
UPLOAD_WORKERS  = 3           # subidas en paralelo por evento
UPLOAD_TRIES    = 3           # intentos por segmento
UPLOAD_MAX_WAIT = 60          # s: si un .ts no termina de subir, se omite (queda un corte) para no frenar el en vivo
MAX_PEND        = 15          # segmentos en memoria esperando subida por evento (si se llena, se espera: el origen puede saltar y habrá corte)

rlog = logging.getLogger("rec")
REC = {}
REC_LOCK = threading.RLock()


# ═══════════════════════════ utilidades ═══════════════════════════
CALIDADES = (1080, 720, 480, 360, 160)


def _calidad(v):
    """'720' | '720p' | '780p' | 'auto'... -> alto en px (0 = la mejor). None si no es una calidad válida."""
    t = re.sub(r"[^0-9a-z]", "", str(v or "").lower())
    if t in ("", "auto", "max", "mejor", "best"): return 0
    t = t.rstrip("p")
    if not t.isdigit(): return None
    n = int(t)
    if n == 780: n = 720                       # 780p es un dedazo común de 720p
    return n if n in CALIDADES else None


CAL_DEFECTO = _calidad(os.environ.get("REC_CALIDAD", "auto")) or 0


def elegir_variante(variants, q):
    """variants = [(bandwidth, url, alto)]. q = alto pedido (0 = la de mayor bitrate). Devuelve la variante elegida."""
    mejor = max(variants, key=lambda v: v[0])
    if not q or len(variants) == 1: return mejor
    con = [v for v in variants if v[2]]
    if len(con) == len(variants):                                  # todas traen RESOLUTION: se busca por altura
        debajo = [v for v in con if v[2] <= q + 16]                # +16: 1088 cuenta como 1080
        h = max(v[2] for v in debajo) if debajo else min(v[2] for v in con)
        return max((v for v in con if v[2] == h), key=lambda v: v[0])
    orden = sorted(variants, key=lambda v: -v[0])                  # sin RESOLUTION: por orden de bitrate (1080 = la más alta)
    return orden[min(CALIDADES.index(q), len(orden) - 1)]


def slug(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()
    s = re.sub(r"\s+", "-", s.strip())
    return re.sub(r"[^A-Za-z0-9_\-]", "", s)[:80]


def _remoto(s):
    """El .ts ya está fuera del disco: en una URL (WhatsApp u otro host), en un descriptor cifrado de WhatsApp o dentro de un bloque viejo."""
    return bool(s.get("u") or s.get("wa") or "b" in s)


def _en_wa(s):
    return bool(s.get("wa") or "b" in s or "whatsapp" in (s.get("u") or ""))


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
    dur = None; disc = False; key = None; bw = None; rh = 0; rw = 0
    for l in lines:
        if l.startswith("#EXT-X-STREAM-INF"):
            out["master"] = True
            a = attrs(l)
            try: bw = int(a.get("BANDWIDTH", "0") or 0)
            except ValueError: bw = 0
            mr = re.match(r"(\d+)x(\d+)", a.get("RESOLUTION", ""))
            rh = int(mr.group(2)) if mr else 0; rw = int(mr.group(1)) if mr else 0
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
                out["variants"].append((bw, urljoin(base, l), rh, rw)); bw = None; rh = 0; rw = 0
            elif dur is not None:
                out["segs"].append({"url": urljoin(base, l), "d": dur, "disc": disc, "key": key})
                dur = None; disc = False
    return out


# ═══════════════════════════ grabador ═══════════════════════════
# ═══════════════════════ WhatsApp como almacén (CDN) ═══════════════════════
APAGANDO = threading.Event()


class _LRUBytes:
    """Caché LRU en memoria con "un solo vuelo": si 20 espectadores piden lo mismo a la vez, se baja una sola vez."""
    def __init__(self, cap):
        self.cap = cap; self.d = collections.OrderedDict(); self.tam = 0
        self.lock = threading.Lock(); self.vuelo = {}

    def get(self, key, cargar):
        with self.lock:
            v = self.d.get(key)
            if v is not None:
                self.d.move_to_end(key); return v
            ev = self.vuelo.get(key)
            lider = ev is None
            if lider: self.vuelo[key] = ev = threading.Event()
        if not lider:
            ev.wait(90)
            with self.lock: v = self.d.get(key)
            return v if v is not None else cargar()         # el líder falló: se intenta por cuenta propia
        try:
            v = cargar()
            if self.cap and len(v) <= self.cap:
                with self.lock:
                    self.d[key] = v; self.tam += len(v)
                    while self.tam > self.cap and len(self.d) > 1:
                        self.tam -= len(self.d.popitem(last=False)[1])
            return v
        finally:
            with self.lock: self.vuelo.pop(key, None)
            ev.set()


class _WhatsApp:
    """Sesión de WhatsApp (neonize) usada SOLO como almacén de archivos: sube bloques y los baja ya descifrados.
    WhatsApp guarda todo cifrado (AES-256-CBC con la mediaKey): por eso la URL que devuelve no abre en un navegador y este
    programa la descifra al servirla. Se lee por rangos HTTP (solo se baja el segmento pedido); si el CDN no los acepta se
    usa la descarga oficial completa de neonize (más lenta, con caché)."""

    def __init__(self):
        self.cli = None; self.listo = threading.Event(); self.err = ""; self.th = None
        self.s = requests.Session(); self.s.headers["User-Agent"] = UA
        self.completos = _LRUBytes(WA_CACHE_B)       # bloques enteros (solo cuando no se pudo leer por rangos)
        self.sin_rangos = 0.0                         # hasta cuándo no se piden rangos al CDN (tras un fallo)
        self.qr = ""; self.nuevo = None               # QR vigente para vincular (vacío si ya está vinculado) y cliente en espera
        self.directo = None; self.directo_retry = 0.0; self.err_directo = ""; self.lock_modo = threading.Lock()   # ¿la subida sin cifrar funciona?

    def estado(self):
        if not WA_ACTIVO: return "desactivado"
        return "conectado" if self.listo.is_set() else "sin conectar" + (": " + self.err if self.err else "")

    # ── sesión ──
    def iniciar(self):
        if not WA_ACTIVO or self.th: return
        self.th = threading.Thread(target=self._run, daemon=True, name="whatsapp"); self.th.start()

    def cerrar(self):
        APAGANDO.set()
        try:
            if self.cli: self.cli.stop()
        except Exception:
            pass

    def _run(self):
        try:
            _asegurar_magic()
            from neonize.client import NewClient
            from neonize.events import ConnectedEv, DisconnectedEv, LoggedOutEv
        except Exception as e:
            self.err = "falta neonize (pip install neonize): %s" % e
            rlog.error("WhatsApp desactivado: %s · los .ts se quedan en disco", self.err); return
        espera = 5
        while not APAGANDO.is_set():
            try:
                cli = NewClient(WA_SESION); self.nuevo = cli
                _qr_consola = cli.event._qr

                def _al_qr(c, datos):                          # guarda el QR para /botqr y lo sigue mostrando en la consola
                    self.qr = datos.decode() if isinstance(datos, (bytes, bytearray)) else str(datos)
                    try: _qr_consola(c, datos)
                    except Exception: pass
                cli.event.qr(_al_qr)

                @cli.event(ConnectedEv)
                def _conectado(c, _ev):
                    self.cli = c; self.err = ""; self.qr = ""; self.listo.set()
                    rlog.info("WhatsApp conectado: ya se pueden subir bloques")

                @cli.event(DisconnectedEv)
                def _desconectado(_c, _ev):
                    self.listo.clear(); rlog.warning("WhatsApp desconectado (se reconecta solo)")

                @cli.event(LoggedOutEv)
                def _fuera(_c, _ev):
                    self.listo.clear()
                    self.err = "sesión cerrada desde el teléfono: borra %s y vuelve a vincular" % WA_SESION
                    rlog.error("WhatsApp: %s", self.err)

                rlog.info("WhatsApp: conectando (sesión %s) · si es la primera vez, escanea el QR con el teléfono", WA_SESION)
                cli.connect()                          # bloquea mientras la sesión viva
            except Exception as e:
                self.err = (str(e) or e.__class__.__name__)[:150]; rlog.error("WhatsApp: %s", self.err)
            self.listo.clear()
            if APAGANDO.wait(espera): break
            espera = min(60, espera * 2)

    def codigo(self, tel):
        """Código de 8 letras para vincular SIN QR (WhatsApp → Dispositivos vinculados → Vincular con el número de teléfono)."""
        if self.listo.is_set(): raise RuntimeError("ya está vinculado")
        if not self.nuevo or not self.qr: raise RuntimeError("todavía conectando: espera unos segundos y reintenta")
        return self.nuevo.PairPhone(re.sub(r"\D", "", tel), True)

    # ── subir ──
    def subir(self, data, espera=45):
        """Sube `data` a WhatsApp. Devuelve el descriptor del archivo (todo lo necesario para leerlo después)."""
        if not self.listo.wait(espera):
            raise RuntimeError("WhatsApp no conectado" + (" (%s)" % self.err if self.err else ""))
        from neonize.utils.enum import MediaType
        r = self.cli.upload(data, MediaType.MediaDocument)
        n = len(data)
        return {"url": r.url, "dp": r.DirectPath, "key": base64.b64encode(r.MediaKey).decode(),
                "enc": base64.b64encode(r.FileEncSHA256).decode(), "sha": base64.b64encode(r.FileSHA256).decode(),
                "len": n, "t": int(time.time())}

    # ── subida SIN cifrar: la URL que devuelve WhatsApp se abre directo (sin mediaKey, sin descifrar) ──
    def subir_directo(self, data, tipo="doc", espera=5):
        """Sube `data` sin cifrar (upload_newsletter). Devuelve {"url": URL directa de WhatsApp, "len": bytes}."""
        if not self.listo.wait(espera):
            raise RuntimeError("WhatsApp no conectado" + (" (%s)" % self.err if self.err else ""))
        from neonize.utils.enum import MediaType
        r = self.cli.upload_newsletter(data, MediaType.MediaVideo if tipo == "video" else MediaType.MediaDocument)
        url = (r.url or "").strip()
        if not url and r.DirectPath: url = "https://mmg.whatsapp.net" + r.DirectPath
        if not url.startswith("https://"): raise ValueError("WhatsApp no devolvió una URL para el archivo")
        return {"url": url, "len": len(data), "t": int(time.time())}

    def _plano(self, url, a, z, total):
        """Bytes [a, z] de una URL abierta (sin descifrar). Pide rango; si el servidor manda el archivo entero solo se acepta si es chico."""
        with self.s.get(url, headers={"Range": "bytes=%d-%d" % (a, z)}, stream=True, timeout=(6, 30)) as r:
            if r.status_code == 206: return r.content
            if r.status_code == 200 and total <= 8 * 1048576: return r.content[a:z + 1]
            raise IOError("la URL de WhatsApp respondió HTTP %d" % r.status_code)

    def verificar_directo(self, b, data):
        """Comprueba, leyendo la URL pública tal cual (sin descifrar), que el principio y el final coinciden con lo subido."""
        n = len(data); k = min(4096, n)
        if self._plano(b["url"], 0, k - 1, n) != data[:k] or self._plano(b["url"], n - k, n - 1, n) != data[n - k:]:
            raise ValueError("la URL directa de WhatsApp no devuelve lo que se subió")

    def bajar_url(self, url):
        """Baja un archivo entero de una URL abierta (un .ts)."""
        r = self.s.get(url, timeout=(6, 40))
        if r.status_code != 200: raise IOError("HTTP %d" % r.status_code)
        return r.content

    def modo(self):
        """True si la subida directa (sin cifrar) funciona: se prueba una vez con un archivo chico y se recuerda. False = se sube cifrado y se sirve descifrando."""
        if not WA_DIRECTO: return False
        if self.directo is True: return True
        if self.directo is False and time.time() < self.directo_retry: return False
        with self.lock_modo:
            if self.directo is True: return True
            if self.directo is False and time.time() < self.directo_retry: return False
            muestra = b"\x47" + os.urandom(188 * 40 - 1)
            try:
                b = self.subir_directo(muestra, espera=5)
                self.verificar_directo(b, muestra)
                self.directo = True; self.err_directo = ""
                rlog.info("WhatsApp: subida directa OK → los .ts se guardan con su URL directa de WhatsApp")
            except Exception as e:
                if not self.listo.is_set(): raise                      # sin conexión no es un veredicto: se reintenta
                self.directo = False; self.directo_retry = time.time() + 600
                self.err_directo = (str(e) or e.__class__.__name__)[:150]
                rlog.warning("WhatsApp: la subida directa NO funciona (%s) → se sube cifrado y se sirve descifrando", self.err_directo)
            return self.directo

    def modo_txt(self):
        if not WA_ACTIVO: return "desactivado"
        if self.directo is True: return "directo (URL abierta de WhatsApp)"
        if self.directo is False: return "cifrado (se sirve descifrando)" + (": " + self.err_directo if self.err_directo else "")
        return "sin comprobar" if WA_DIRECTO else "cifrado (REC_WA_DIRECTO=0)"

    def verificar(self, b, data):
        """Lee de vuelta el principio y el final de lo subido (por la misma ruta que usará el reproductor) y compara."""
        n = len(data); k = min(4096, n)
        if self.leer(b, 0, k - 1) != data[:k] or self.leer(b, n - k, n - 1) != data[n - k:]:
            raise ValueError("lo subido a WhatsApp no coincide al leerlo de vuelta")

    # ── leer ──
    @staticmethod
    def _claves(key_b64):
        """HKDF-SHA256 (sin sal) de la mediaKey → (iv, clave AES, clave MAC). Mismo esquema que WhatsApp: "WhatsApp Document Keys"."""
        prk = hmac.new(b"\0" * 32, base64.b64decode(key_b64), hashlib.sha256).digest()
        t = out = b""; i = 1
        while len(out) < 80:
            t = hmac.new(prk, t + b"WhatsApp Document Keys" + bytes([i]), hashlib.sha256).digest(); out += t; i += 1
        return out[:16], out[16:48], out[48:80]

    def _cdn(self, b, a, z):
        """Bytes [a, z] (inclusive) del archivo descifrado, bajando del CDN SOLO los bloques AES necesarios (CBC permite acceso aleatorio)."""
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
        iv0, ck, _mk = self._claves(b["key"])
        ini = (a // 16) * 16                          # primer bloque AES que hace falta
        fin = (z // 16 + 1) * 16 - 1                  # último byte cifrado que hace falta (inclusive)
        desde = max(0, ini - 16)                      # el bloque cifrado anterior hace de IV
        with self.s.get(b["url"], headers={"Range": "bytes=%d-%d" % (desde, fin)}, stream=True, timeout=(6, 30)) as r:
            if r.status_code != 206:
                raise IOError("el CDN no acepta rangos (HTTP %d)" % r.status_code)
            c = r.content
        if len(c) != fin - desde + 1: raise IOError("el CDN devolvió %d bytes y se pedían %d" % (len(c), fin - desde + 1))
        iv, c = (iv0, c) if ini == 0 else (c[:16], c[16:])
        d = Cipher(algorithms.AES(ck), modes.CBC(iv)).decryptor()
        p = d.update(c) + d.finalize()
        return p[a - ini: z - ini + 1]

    def _completo(self, b):
        """Camino de respaldo: descarga oficial de neonize (bloque entero, descifrado y verificado), con caché."""
        def cargar():
            if not self.listo.wait(30): raise RuntimeError("WhatsApp no conectado: no se puede bajar el bloque")
            from neonize.utils.enum import MediaType, MediaTypeToMMS
            return self.cli.download_media_with_path(
                b["dp"], base64.b64decode(b["enc"]), base64.b64decode(b["sha"]), base64.b64decode(b["key"]),
                b["len"], MediaType.MediaDocument, MediaTypeToMMS.MediaDocument)
        return self.completos.get(b["dp"], cargar)

    def leer(self, b, a, z, ts=False):
        """Bytes [a, z] (inclusive) ya descifrados de un archivo subido. ts=True comprueba que empieza con el byte de sincronía de MPEG-TS."""
        z = min(z, b["len"] - 1)
        if a > z: return b""
        if time.time() >= self.sin_rangos:
            try:
                d = self._cdn(b, a, z)
                if not (ts and d[:1] != b"\x47"): return d
                raise ValueError("el segmento descifrado no empieza con 0x47")
            except Exception as e:
                self.sin_rangos = time.time() + 120
                rlog.warning("lectura por rangos de WhatsApp falló (%s): se usa la descarga completa 2 min", str(e)[:120])
        d = self._completo(b)[a:z + 1]
        if ts and d[:1] != b"\x47": raise ValueError("el segmento bajado de WhatsApp no es MPEG-TS válido")
        return d


WA = _WhatsApp()
WA_SEG = _LRUBytes(WA_CACHE_B)       # segmentos sueltos ya leídos (varios espectadores = una sola lectura)


# ═══════════════════════ control de ritmo por proveedor (compartido por todas las grabaciones) ═══════════════════════
UP_STATE.update(gap={}, next={}, busy={}, strikes={})


def _en_pausa(p):
    with UP_STATE["lock"]: return UP_STATE["bad"].get(p, 0) > time.time()


def _turno(p, limite):
    """Espera un hueco para subir a `p` (máx. simultáneas + intervalo mínimo). False si se pasa del límite o entra en pausa."""
    maxc = PROV_MAX_CONC.get(p, 99)
    while True:
        with UP_STATE["lock"]:
            ahora = time.time()
            if UP_STATE["bad"].get(p, 0) > ahora: return False
            gap = UP_STATE["gap"].setdefault(p, PROV_GAP_INI.get(p, 0.0))
            busy = UP_STATE["busy"].get(p, 0); nxt = UP_STATE["next"].get(p, 0)
            if busy < maxc and ahora >= nxt:
                UP_STATE["busy"][p] = busy + 1; UP_STATE["next"][p] = ahora + gap
                return True
            espera = max(0.05, nxt - ahora) if busy < maxc else 0.2
        if time.time() + espera > limite: return False
        time.sleep(min(espera, 0.5))


def _fin_turno(p, ok, code=0, retry_after=0):
    """Libera el hueco y ajusta el ritmo. Devuelve los segundos de pausa aplicados (0 si no hubo)."""
    with UP_STATE["lock"]:
        UP_STATE["busy"][p] = max(0, UP_STATE["busy"].get(p, 1) - 1)
        ini = PROV_GAP_INI.get(p, 0.0); gap = UP_STATE["gap"].get(p, ini)
        if ok:
            UP_STATE["gap"][p] = max(ini, gap * 0.95); UP_STATE["strikes"][p] = 0
            UP_STATE["bad"].pop(p, None)
            return 0
        ya = UP_STATE["bad"].get(p, 0) > time.time()
        if code == 429:
            st = UP_STATE["strikes"][p] = UP_STATE["strikes"].get(p, 0) + 1
            UP_STATE["gap"][p] = min(PROV_GAP_MAX, max(1.0, gap * 2))            # va más lento al volver
            pausa = retry_after or min(BLOCK_COOLDOWN, RATE_COOLDOWN * 2 ** (st - 1))
        elif code in (401, 403, 451):
            pausa = BLOCK_COOLDOWN
        else:
            pausa = SOFT_COOLDOWN
        if not ya:                                   # no alarga una pausa que otro hilo ya puso
            UP_STATE["bad"][p] = time.time() + pausa
            return pausa
        return 0


# ═══════════════════════════ logo incrustado en los .ts ═══════════════════════════
_LOGO_SEM = threading.Semaphore(LOGO_PARALELO)
_LOGO_LOG = {"t": 0.0}


_LOGO_DIM = {}


def _info_logo(data, nombre="", fresco=False):
    """(alto del logo en px, ancho, alto del video). Alto = REC_LOGO_ALTO si está fijo; si no, LOGO_PCT % del alto real del video."""
    c = None if fresco else _LOGO_DIM.get(nombre)
    if c and time.time() - c[0] < 600: return c[1]
    w = h = 0
    try:
        p = subprocess.run([FFMPEG, "-hide_banner", "-threads", "1", "-i", "pipe:0"], input=data, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=15)
        m = re.search(r"Video:.*?,\s*(\d{3,5})x(\d{3,5})", p.stderr.decode("utf-8", "replace"))
        if m: w, h = int(m.group(1)) // 2 * 2, int(m.group(2)) // 2 * 2
    except Exception:
        pass
    alto = LOGO_ALTO if LOGO_ALTO > 0 else max(16, int(round((h or 720) * LOGO_PCT / 100.0)))
    r = (alto, w, h)
    if h: _LOGO_DIM[nombre] = (time.time(), r)       # si no se pudo medir, no se guarda: se vuelve a intentar
    return r


def _cmd_logo(alto, w=0, h=0, reinit=True):
    x, _, y = LOGO_POS.partition(":")
    ruta = LOGO_PATH.replace("\\", "/").replace("'", "'\\''")
    base = "[0:v]scale=%d:%d[m]" % (w, h) if w > 0 and h > 0 else "[0:v]null[m]"       # tamaño fijo: aunque el origen cambie, la salida no
    fc = "%s;movie='%s',scale=-2:%d,format=rgba[lg];[m][lg]overlay=x=%s:y=%s:format=auto[v]" % (
        base, ruta, alto, x or "main_w-overlay_w-main_w*0.02", y or "main_h*0.02")
    th = str(LOGO_HILOS)
    return ([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-filter_threads", "1", "-filter_complex_threads", "1", "-f", "mpegts"] +
            ([] if reinit else ["-reinit_filter", "0"]) +
            ["-threads", th, "-i", "pipe:0", "-filter_complex", fc, "-map", "[v]", "-map", "0:a?",
             "-threads", th, "-c:v", "libx264", "-preset", LOGO_PRESET, "-crf", str(LOGO_CRF), "-pix_fmt", "yuv420p", "-bf", "0",
             "-c:a", "copy", "-copyts", "-muxdelay", "0", "-muxpreload", "0", "-f", "mpegts", "pipe:1"])


def _aviso_logo(msg, *a):
    if time.time() - _LOGO_LOG["t"] > 30:
        _LOGO_LOG["t"] = time.time(); rlog.warning(msg, *a)


def _poner_logo(data, nombre="", n=0):
    """Incrusta el logo en un .ts (re-codifica el video, copia el audio). Reintenta una vez de otra forma; si aun así falla devuelve el .ts original: nunca se pierde un segmento."""
    if data[:1] != b"\x47": return data
    t0 = time.time(); err = None
    for intento in (0, 1):
        if intento: time.sleep(1.5)
        try:
            alto, w, h = _info_logo(data, nombre, fresco=intento > 0)
            with _LOGO_SEM:
                p = subprocess.run(_cmd_logo(alto, w, h, reinit=intento == 0), input=data, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, timeout=LOGO_TIMEOUT)
            out = p.stdout
            if p.returncode == 0 and len(out) >= 1000 and out[:1] == b"\x47":
                if time.time() - t0 > 8:
                    _aviso_logo("[%s] el logo tarda %.1f s por segmento: baja la carga (REC_LOGO_PRESET=ultrafast, REC_LOGO_CRF=24 o más CPU)", nombre, time.time() - t0)
                return out
            err = RuntimeError("ffmpeg %s: %s" % (p.returncode, re.sub(r"\s+", " ", p.stderr.decode("utf-8", "replace"))[-300:]))
        except Exception as e:
            err = e
    msg = str(err)
    if "temporarily unavailable" in msg.lower() or "thread" in msg.lower():
        msg += "  → el servidor se quedó sin hilos/procesos: baja REC_LOGO_PARALELO a 1 y/o sube el límite de procesos del contenedor"
    _aviso_logo("[%s] %d.ts: no se pudo poner el logo, se sube SIN logo (%s)", nombre, n, msg[:420] or err.__class__.__name__)
    return data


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
        self.pend = deque(); self.pool = None; self.up_error = ""   # segmentos (en memoria) esperando su subida
        self.lost = 0; self.cut_next = False                         # segmentos omitidos por fallo de subida
        self.blocks = {}; self.next_blk = 1                          # bloques en WhatsApp (eventos viejos)
        self.packing = False; self.cerrando = False; self.pack_retry = 0.0; self.pack_error = ""
        self.pack_lock = threading.Lock(); self.resub_lock = threading.Lock()
        self.q = CAL_DEFECTO; self.q_real = ""                       # calidad pedida (alto en px, 0 = auto) y la que se grabó
        self.rid = os.urandom(10).hex(); self.alto = 0; self.ancho = 0; self.bw = 0   # id público (20 hex), alto/ancho/bitrate de la variante grabada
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
        self.blocks = m.get("blocks", {}); self.next_blk = m.get("next_blk", len(self.blocks) + 1)
        self.q = m.get("q", self.q)
        self.alto = m.get("alto", 0); self.ancho = m.get("ancho", 0); self.bw = m.get("bw", 0)
        self.rid = m.get("rid") or self.rid
        if not m.get("rid"):
            try: self._save()                                          # evento anterior a los ids: se le fija uno y se guarda
            except Exception: pass

    def _save(self):
        with self.lock:
            os.makedirs(self.dir, exist_ok=True)
            atomic_write(os.path.join(self.dir, "meta.json"), json.dumps({
                "evento": self.name, "cp": self.cp, "src": self.src, "status": self.status, "reason": self.reason,
                "t_start": self.t_start, "t_end": self.t_end, "next_n": self.next_n, "keys": self.keys,
                "bytes": self.bytes, "segs": self.segs, "blocks": self.blocks, "next_blk": self.next_blk, "q": self.q,
                "rid": self.rid, "alto": self.alto, "ancho": self.ancho, "bw": self.bw}, ensure_ascii=False))
            vis = [s for s in self.segs if not s.get("x")]       # "x" = oculto (su .ts desapareció): no se lista
            if vis:
                live = self.status == "grabando"
                atomic_write(os.path.join(self.dir, "index.m3u8"), self._m3u8(0, live, True))
                atomic_write(os.path.join(self.dir, "live.m3u8"), self._m3u8(max(0, len(vis) - LIVE_WINDOW), live, False))
            elif self.segs:                                       # todo caducó: los m3u8 dejan de existir (404)
                for fn in ("index.m3u8", "live.m3u8"):
                    try: os.remove(os.path.join(self.dir, fn))
                    except OSError: pass

    def _m3u8(self, start, live, full):
        todos = [s for s in self.segs if not s.get("x")]
        segs = todos[start:]
        tgt = max([int(math.ceil(s["d"])) for s in segs] + [1])
        L = ["#EXTM3U", "#EXT-X-VERSION:3", "#EXT-X-TARGETDURATION:%d" % tgt, "#EXT-X-MEDIA-SEQUENCE:%d" % segs[0]["n"]]
        dseq = sum(1 for s in todos[:start] if s["disc"])
        if dseq: L.append("#EXT-X-DISCONTINUITY-SEQUENCE:%d" % dseq)
        if full: L.append("#EXT-X-PLAYLIST-TYPE:" + ("EVENT" if live else "VOD"))
        if live: L.append("#EXT-X-START:TIME-OFFSET=-12,PRECISE=NO")
        prev_k = None
        for s in segs:
            if s["disc"]: L.append("#EXT-X-DISCONTINUITY")
            k = s.get("k")
            if k != prev_k:
                L.append(k if k else "#EXT-X-KEY:METHOD=NONE"); prev_k = k
            L.append("#EXTINF:%.3f," % s["d"]); L.append(self._url_ts(s))
        if not live: L.append("#EXT-X-ENDLIST")
        return "\n".join(L) + "\n"

    def nombre_calidad(self):
        return ("%d.m3u8" % self.alto) if self.alto else "auto.m3u8"

    def master(self):
        """Master para /ID/index.m3u8: una sola variante (la calidad grabada) que apunta a /ID/<alto>.m3u8. None si aún no hay segmentos."""
        with self.lock:
            vis = [s for s in self.segs if not s.get("x")]
            if not vis: return None
            total = sum(s["d"] for s in vis)
            bw = self.bw or (int(self.bytes * 8 / total) if total > 0 and self.bytes else 2000000)
            attr = "BANDWIDTH=%d" % max(bw, 1)
            if self.alto: attr += ",RESOLUTION=%dx%d" % (self.ancho or int(round(self.alto * 16 / 9 / 2.0)) * 2, self.alto)
            attr += ',NAME="%s"' % (("%dp" % self.alto) if self.alto else "auto")
            return "#EXTM3U\n#EXT-X-VERSION:3\n#EXT-X-STREAM-INF:%s\n%s\n" % (attr, self.nombre_calidad())

    @staticmethod
    def _url_ts(s):
        """Línea del m3u8 para un .ts: su URL directa (WhatsApp u otro host) o, si es local / va cifrado, la ruta /EVENTO/N.ts de este servidor."""
        u = s.get("u")
        if not u: return "%d.ts" % s["n"]
        if WA_TS_CORS and "whatsapp" in u: return "%s/cors?url=%s" % (PUBLIC_URL.rstrip("/"), urllib.parse.quote(u, safe=""))
        return u

    # ── control ──
    def start(self):
        with self.lock:
            self.status = "grabando"; self.reason = ""; self.t_end = 0; self.last_error = ""
            self.last_new = time.time(); self.run_t0 = time.time(); self.last_seq = None
            self.finish_reason = None; self.stop_evt.clear(); self.retries.clear()
            self.pool = ThreadPoolExecutor(max_workers=UPLOAD_WORKERS, thread_name_prefix="up-" + self.name)
            self._barrer_ts(); self._save()
        self.th = threading.Thread(target=self._thread, daemon=True, name="rec-" + self.name)
        self.th.start()

    def stop(self, reason="detenido"):
        self.finish_reason = reason; self.stop_evt.set()
        if self.th and self.th.is_alive(): self.th.join(25)
        if self.status == "grabando": self._finish(reason)

    def halt(self):  # apagado del servicio: no finaliza, queda "grabando" para reanudar al volver
        self.stop_evt.set()
        if self.th and self.th.is_alive(): self.th.join(10)
        self._drain(8); self._cerrar_pool()

    def _finish(self, reason):
        self._drain(20)   # espera las subidas pendientes para no perder los últimos segmentos
        with self.lock:
            self.status = "finalizado"; self.reason = reason; self.t_end = time.time(); self._barrer_ts(); self._save()
        self._cerrar_pool()
        rlog.info("[%s] finalizado (%s) · %d segs", self.name, reason, len(self.segs))
        self._lanzar_cierre()

    def info(self):
        with self.lock:
            total = sum(s["d"] for s in self.segs)
            return {"evento": self.name, "canal": self.cp, "estado": self.status, "motivo": self.reason,
                    "segmentos": len(self.segs), "duracion_s": int(total), "mb": round(self.bytes / 1048576, 1),
                    "sin_datos_s": int(time.time() - self.last_new) if self.status == "grabando" else None,
                    "inicio": int(self.t_start), "fin": int(self.t_end) or None,
                    "error": self.last_error, "aviso": self.warn,
                    "ts_subidos": sum(1 for s in self.segs if _remoto(s)),
                    "ts_locales": sum(1 for s in self.segs if not _remoto(s) and not s.get("x")),
                    "ts_en_whatsapp": sum(1 for s in self.segs if _en_wa(s)), "bloques": len(self.blocks),
                    "whatsapp": WA.estado(), "modo_whatsapp": WA.modo_txt(), "error_whatsapp": self.pack_error,
                    "id": self.rid, "alto": self.alto, "logo": LOGO_ACTIVO, "calidad": ("%dp" % self.q) if self.q else "auto", "calidad_real": self.q_real,
                    "subida_con": UP_STATE["ok"], "en_pausa": sorted(p for p, t in UP_STATE["bad"].items() if t > time.time()),
                    "ts_pendientes": len(self.pend), "ts_perdidos": self.lost, "error_subida": self.up_error}

    # ── hilo de grabación ──
    def _thread(self):
        try:
            self._run()
        except Exception as e:  # nunca dejar un "grabando" zombi
            rlog.exception("[%s] fallo inesperado", self.name)
            self.last_error = str(e)[:200]; self.finish_reason = self.finish_reason or "error"
        finally:
            if self.finish_reason: self._finish(self.finish_reason)

    def _run(self):
        S = requests.Session(); S.headers["User-Agent"] = UA
        media_url = None; fails = 0; t_res = 0.0
        rlog.info("[%s] grabando canal=%s src=%s", self.name, self.cp, self.src)
        while not self.stop_evt.is_set():
            self._flush()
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
                if "403" in self.last_error:
                    self.last_error += (" · el origen rechazó la firma: ACCESS_SECRET/REC_SECRET no es el secreto del ORIGEN (prueba: python3 app.py probar %s)" % self.cp
                                        if SECRET else " · el origen exige firma: falta ACCESS_SECRET / REC_SECRET (el secreto del ORIGEN)")
                if fails >= 3: media_url = None   # re-resolver (la URL/token puede haber vencido)
            now = time.time()
            if now - self.last_new > IDLE_STOP: self.finish_reason = "sin-señal"; break
            if now - self.run_t0 > MAX_RECORD: self.finish_reason = "límite-de-tiempo"; break
            self.stop_evt.wait(max(0.3, wait - (time.time() - t0)))

    def _resolve(self, S):
        r = S.get(sign_url(self.src, self.cp), timeout=(5, 12)); r.raise_for_status()
        pl = parse_playlist(r.text, r.url)
        if not pl: raise ValueError("la fuente no devolvió un m3u8: " + r.text[:60].replace("\n", " "))
        if not pl["master"]:
            self.q_real = "única (el origen no ofrece varias calidades)"
            return r.url
        if not pl["variants"]: raise ValueError("master sin variantes")
        if pl["ext_media"]: self.warn = "master con audio/subtítulos separados: solo se graba la variante de video"
        v = elegir_variante(pl["variants"], self.q)
        real = ("%dp" % v[2]) if v[2] else "%d kbps" % (v[0] // 1000)
        if real != self.q_real:
            rlog.info("[%s] calidad: pedida %s → grabando %s (%d variantes en el master)", self.name, ("%dp" % self.q) if self.q else "auto", real, len(pl["variants"]))
        self.q_real = real; self.alto = v[2]; self.ancho = v[3] if len(v) > 3 else 0; self.bw = v[0]
        return v[1]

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
            if len(self.pend) >= MAX_PEND: break   # Litterbox va lento: no acumular más en memoria (se reintenta en la próxima vuelta)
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

    def _bajar(self, S, url):
        """Descarga un segmento A MEMORIA (nada toca el disco) y devuelve los bytes."""
        buf = bytearray(); first = True
        with S.get(url, stream=True, timeout=(5, 15)) as r:
            r.raise_for_status()
            for chunk in r.iter_content(65536):
                if not chunk: continue
                if first:
                    first = False
                    if chunk[:1] in (b"<", b"{") or chunk[:7] == b"#EXTM3U":
                        raise ValueError("el origen devolvió texto en vez de video")
                buf += chunk
        if len(buf) < 500: raise ValueError("descarga vacía")
        return bytes(buf)

    def _grab(self, S, s, seq, disc):
        kline = None; k = s["key"]
        if k and k.get("URI"):
            kn = self.keys.get(k["URI"])
            if not kn:
                kn = "key%d.key" % (len(self.keys) + 1)
                self._download(S, k["URI"], os.path.join(self.dir, kn), is_key=True)   # la clave AES sí queda local (bytes)
                self.keys[k["URI"]] = kn
            kline = '#EXT-X-KEY:METHOD=%s,URI="%s"' % (k["METHOD"], kn)
            if k.get("IV"): kline += ",IV=%s" % k["IV"]
        data = self._bajar(S, s["url"])
        n = self.next_n
        seg = {"n": n, "d": round(s["d"], 3), "disc": bool(disc or s["disc"]), "k": kline, "t": int(time.time()), "s": len(data)}
        with self.lock:
            self.next_n = n + 1; self.bytes += len(data); self.last_seq = seq
            self.seen.append(urlparse(s["url"]).path)
            pool = self.pool
        try:
            fut = pool.submit(self._subir_con_logo if (LOGO_ACTIVO and not kline) else self._subir, n, data)
        except (RuntimeError, AttributeError):    # el pool ya se cerró (se está deteniendo): este segmento no se guarda
            return
        with self.lock: self.pend.append((seg, fut, time.time()))
        fut.add_done_callback(lambda _f: self._flush())

    def _subir_con_logo(self, n, data):
        """Incrusta el logo en el .ts (en un hilo del pool, sin frenar la grabación) y lo sube."""
        return self._subir(n, _poner_logo(data, self.name, n))

    # ── subida de segmentos (desde memoria) con varios proveedores y respaldo ──
    @staticmethod
    def _limpia(txt):
        t = re.sub(r"<[^>]+>", " ", txt or ""); t = re.sub(r"\s+", " ", t).strip()
        if re.search(r"cloudflare|just a moment|attention required|access denied|blocked", txt or "", re.I):
            return "bloqueo anti-bots/IP (Cloudflare o similar) " + t[:60]
        return t[:100]

    @staticmethod
    def _url_limpia(txt, base="https://mjj.tools"):
        """Saca la URL del archivo de la respuesta (JSON o texto) y la deja limpia: https, sin espacios, sin comillas, sin #fragmento."""
        txt = (txt or "").strip()
        u = ""
        try:
            j = json.loads(txt)
            if isinstance(j, dict):
                j = j.get("file") if isinstance(j.get("file"), dict) else j
                u = str(j.get("url") or j.get("link") or "")
                if not u and j.get("id"): u = "%s/f/%s" % (base, j["id"])        # solo vino el id
        except ValueError:
            m = re.search(r"https?://[^\s\"'<>\\]+", txt)                        # respuesta en texto plano
            u = m.group(0) if m else ""
        u = u.strip().strip("\"'").replace("\\/", "/").split("#")[0].rstrip(".,;")
        u = re.sub(r"^http://", "https://", u)
        if u.startswith("/"): u = base + u
        if not re.fullmatch(r"https://[A-Za-z0-9.\-]+(:\d+)?/\S+", u): return ""
        return u

    def _prov(self, nombre, n, data):
        """Sube con UN proveedor. Devuelve la URL (o LOCAL_MARK). Lanza ValueError(código) si falla."""
        px = {"http": UPLOAD_PROXY, "https": UPLOAD_PROXY} if UPLOAD_PROXY else None
        H = {"User-Agent": UA}; fn = "%d.ts" % n
        if nombre == "local":
            os.makedirs(self.dir, exist_ok=True)
            fp = os.path.join(self.dir, fn); tmp = fp + ".part"
            with open(tmp, "wb") as f: f.write(data)
            os.replace(tmp, fp)
            return LOCAL_MARK
        if nombre == "wa":
            # Cada .ts va a WhatsApp apenas se baja. Directo = URL abierta (va tal cual en el m3u8). Cifrado = descriptor (se sirve descifrando).
            if not WA_ACTIVO or not WA.listo.is_set(): raise ValueError("wa: WhatsApp no conectado" + (" (%s)" % WA.err if WA.err else ""))
            if WA.modo():
                b = WA.subir_directo(data)
                if WA._plano(b["url"], 0, 0, len(data)) != b"\x47": raise ValueError("wa: la URL directa no devuelve el .ts")
                return b["url"]
            b = WA.subir(data, espera=5); WA.verificar(b, data)
            return b
        if nombre == "litterbox":
            r = requests.post(LITTER_API, data={"reqtype": "fileupload", "time": LITTER_TIME},
                              files={"fileToUpload": (fn, data)}, headers=H, timeout=(6, 30), proxies=px)
        elif nombre == "catbox":
            d = {"reqtype": "fileupload"}
            if CATBOX_USERHASH: d["userhash"] = CATBOX_USERHASH
            r = requests.post("https://catbox.moe/user/api.php", data=d, files={"fileToUpload": (fn, data)},
                              headers=H, timeout=(6, 30), proxies=px)
        elif nombre == "uguu":
            r = requests.post("https://uguu.se/upload?output=text", files={"files[]": (fn, data)},
                              headers=H, timeout=(6, 30), proxies=px)
        elif nombre == "0x0":
            H["User-Agent"] = "videx-rec/1.0 (hls recorder)"
            r = requests.post("https://0x0.st", data={"expires": "12"}, files={"file": (fn, data)},
                              headers=H, timeout=(6, 30), proxies=px)
        elif nombre == "mjj":
            # equivale a: curl -T N.ts "https://mjj.tools/api/tmpfile/upload?name=N.ts&ttl=1440"  (PUT con los bytes crudos, máx. 50 MB)
            H["Content-Type"] = "application/octet-stream"
            r = requests.put("https://mjj.tools/api/tmpfile/upload", params={"name": fn, "ttl": MJJ_TTL},
                             data=data, headers=H, timeout=(6, 30), proxies=px)
            if r.status_code in (200, 201):
                u = self._url_limpia(r.text)
                if u: return u
                raise ValueError("mjj: respuesta sin URL: %s" % self._limpia(r.text))
        elif nombre == "tmpfiles":
            r = requests.post("https://tmpfiles.org/api/v1/upload", files={"file": (fn, data)},
                              headers=H, timeout=(6, 30), proxies=px)
            if r.status_code == 200:
                try: u = r.json()["data"]["url"]
                except Exception: raise ValueError("%s: respuesta inesperada %s" % (nombre, self._limpia(r.text)))
                u = re.sub(r"^http://", "https://", u)
                return u.replace("tmpfiles.org/", "tmpfiles.org/dl/", 1) if "/dl/" not in u else u
        else:
            raise ValueError("proveedor desconocido: " + nombre)
        txt = r.text.strip()
        if r.status_code == 200 and re.fullmatch(r"https?://\S+", txt):
            return txt
        e = ValueError("%s %d: %s" % (nombre, r.status_code, self._limpia(txt)))
        e.code = r.status_code
        try: e.retry_after = int(float(r.headers.get("Retry-After", "") or 0))
        except ValueError: e.retry_after = 0
        raise e

    def _subir(self, n, data, sin_local=False, borrar=True, max_wait=None):
        """Sube un .ts a los proveedores remotos en orden, respetando su ritmo y sus pausas (un proveedor en pausa
        NO se vuelve a tocar). Si ningún remoto puede, lo guarda en disco ("local") y se re-sube luego. None si nada sirvió."""
        limite = time.time() + (UPLOAD_MAX_WAIT - 8 if max_wait is None else max_wait)
        remotos = [p for p in UPLOADERS if p != "local"]
        for intento in range(UPLOAD_TRIES):
            cand = [p for p in remotos if not _en_pausa(p)]
            if not cand: break                                # todos en pausa: directo al respaldo, sin martillar
            for p in cand:
                if time.time() > limite: break
                if not _turno(p, limite): continue
                ok = False; err = None
                try:
                    url = self._prov(p, n, data); ok = True
                except Exception as e:
                    err = e
                pausa = _fin_turno(p, ok, getattr(err, "code", 0), getattr(err, "retry_after", 0))
                if ok:
                    if borrar: self._borrar_ts(n)             # ya está subido: no deja nada en disco
                    with UP_STATE["lock"]:
                        if UP_STATE["ok"] != p: rlog.info("[%s] subiendo con: %s", self.name, p)
                        UP_STATE["ok"] = p
                    self.up_error = ""
                    if p == "wa": self.pack_error = ""
                    return url
                self.up_error = str(err)[:160] or err.__class__.__name__
                if p == "wa": self.pack_error = self.up_error
                if pausa: rlog.warning("[%s] %s en pausa %ds: %s", self.name, p, pausa, self.up_error)
                else: rlog.debug("[%s] %d.ts con %s: %s", self.name, n, p, self.up_error)
            if time.time() > limite: break
            if intento + 1 < UPLOAD_TRIES and any(not _en_pausa(p) for p in remotos):
                time.sleep(1.0 + intento)
        if "local" in UPLOADERS and not sin_local:
            try:
                url = self._prov("local", n, data)
                with UP_STATE["lock"]:
                    if UP_STATE["ok"] != "local" and remotos:
                        rlog.warning("[%s] proveedores remotos en pausa: guardando .ts en disco (se re-subirán después)", self.name)
                    UP_STATE["ok"] = "local"
                return url
            except Exception as e:
                self.up_error = "local: " + (str(e)[:150] or e.__class__.__name__)
        return None

    def _borrar_ts(self, n):
        try: os.remove(os.path.join(self.dir, "%d.ts" % n))
        except OSError: pass

    def _barrer_ts(self):
        """Borra del disco los N.ts que ya tienen URL remota (restos de fallos anteriores). Los que siguen locales se conservan."""
        try:
            subidos = {s["n"] for s in self.segs if _remoto(s)}
            for fn in os.listdir(self.dir):
                m = re.fullmatch(r"(\d+)\.ts(?:\.part)?", fn)
                if m and (int(m.group(1)) in subidos or fn.endswith(".part")):
                    try: os.remove(os.path.join(self.dir, fn))
                    except OSError: pass
        except OSError: pass

    def _flush(self):
        """Publica en el m3u8, EN ORDEN, los segmentos ya subidos. Los que fallan o tardan demasiado se omiten (corte)."""
        with self.lock:
            cambio = False
            while self.pend:
                seg, fut, t0 = self.pend[0]
                if not fut.done() and time.time() - t0 < UPLOAD_MAX_WAIT: break
                self.pend.popleft()
                url = None
                if fut.done():
                    try: url = fut.result()
                    except Exception: url = None
                if not url:
                    self.lost += 1; self.cut_next = True; cambio = True
                    rlog.warning("[%s] segmento %d.ts omitido: no se pudo subir (%s)", self.name, seg["n"], self.up_error)
                    continue
                if self.cut_next: seg["disc"] = True; self.cut_next = False
                if isinstance(url, dict): seg["wa"] = url   # subido cifrado a WhatsApp → se sirve descifrando en /EVENTO/N.ts
                elif url != LOCAL_MARK: seg["u"] = url      # URL directa (WhatsApp u otro host); local → el m3u8 usa la ruta relativa N.ts
                self.segs.append(seg); self.last_new = time.time(); cambio = True
            if cambio:
                self._save()

    def _drain(self, timeout):
        fin = time.time() + timeout
        while True:
            with self.lock:
                if not self.pend: return
                fut = self.pend[0][1]
            try: fut.result(timeout=max(0.1, fin - time.time()))
            except Exception: pass
            self._flush()
            if time.time() >= fin:
                with self.lock:                   # se acabó el tiempo: lo que falte se descarta
                    if self.pend: rlog.warning("[%s] %d segmentos sin subir al cerrar: se descartan", self.name, len(self.pend))
                    self.lost += len(self.pend); self.pend.clear()
                    self._save()
                return

    # ── .ts que quedaron en disco por un fallo: se suben solos a WhatsApp cuando vuelve ──
    def _resubir_locales(self, maximo=30, pausa=0.3, max_wait=20):
        """Sube al proveedor remoto los .ts que se quedaron en disco (respaldo). Devuelve cuántos subió. El archivo local se borra 15 s después
        (y /EVENTO/N.ts redirige o sirve desde WhatsApp), así nadie recibe 404."""
        remotos = [p for p in UPLOADERS if p != "local"]
        if not remotos or not self.resub_lock.acquire(blocking=False): return 0
        subidos = 0; borrados = 0
        try:
            ahora = time.time()
            with self.lock:
                viejos = [s for s in self.segs if s.get("lt") and ahora - s["lt"] > 15]
                locales = [s for s in self.segs if not _remoto(s) and not s.get("x")][:maximo]
            for s in viejos:
                self._borrar_ts(s["n"]); borrados += 1
                with self.lock: s.pop("lt", None)
            for s in locales:
                if all(_en_pausa(p) for p in remotos): break
                try:
                    with open(os.path.join(self.dir, "%d.ts" % s["n"]), "rb") as f: data = f.read()
                except OSError:
                    continue
                url = self._subir(s["n"], data, sin_local=True, borrar=False, max_wait=max_wait)
                if not url or url == LOCAL_MARK: break
                with self.lock:
                    if isinstance(url, dict): s["wa"] = url
                    else: s["u"] = url
                    s["lt"] = time.time()
                subidos += 1
                time.sleep(pausa)                                  # cede el paso a las subidas en vivo
            if subidos or borrados:
                self._save()
                if subidos:
                    rlog.info("[%s] respaldo local re-subido (%d) · quedan %d .ts en disco", self.name, subidos,
                              sum(1 for s in self.segs if not _remoto(s) and not s.get("x")))
        finally:
            self.resub_lock.release()
        return subidos

    def _lanzar_cierre(self):
        if not WA_ACTIVO: return
        with self.lock:
            if self.cerrando: return
            self.cerrando = True
        threading.Thread(target=self._cierre, daemon=True, name="cierre-" + self.name).start()

    def _cierre(self):
        """Al terminar el evento: sube a WhatsApp lo que haya quedado en disco."""
        try:
            for _ in range(50):
                if not self._resubir_locales(200, 0.05, 40): break
        except Exception:
            rlog.exception("[%s] cierre", self.name)
        finally:
            with self.lock: self.cerrando = False

    def _mantener(self):
        """Cada 30 s (hilo _empacador): reintenta lo que quedó pendiente (WhatsApp caído)."""
        if not WA_ACTIVO or not WA.listo.is_set(): return
        with self.lock:
            if self.status != "finalizado" or self.cerrando: return
            quedan = any(not _remoto(s) and not s.get("x") for s in self.segs)
        if quedan: self._lanzar_cierre()

    def _cerrar_pool(self):
        p, self.pool = self.pool, None
        if p:
            try: p.shutdown(wait=False, cancel_futures=True)
            except TypeError: p.shutdown(wait=False)


# ═══════════════════════════ acciones de control ═══════════════════════════
def por_id(rid):
    """Recorder cuyo id público es rid (20 hex), o None."""
    if not re.fullmatch(r"[0-9a-f]{20}", rid or ""): return None
    with REC_LOCK:
        return next((x for x in REC.values() if x.rid == rid), None)


def links(base, r):
    d = {"id": r.rid, "m3u8": "%s/%s/index.m3u8" % (base, r.rid), "m3u8_calidad": "%s/%s/%s" % (base, r.rid, r.nombre_calidad()),
         "live": "%s/%s/live.m3u8" % (base, r.rid), "ver": "%s/ver/%s" % (base, r.rid)}
    if RUTA_NOMBRE:
        d.update(m3u8_nombre="%s/%s/index.m3u8" % (base, r.name), live_nombre="%s/%s/live.m3u8" % (base, r.name), ver_nombre="%s/ver/%s" % (base, r.name))
    return d


def do_iniciar(base, name, cp, src, nuevo, cal=None):
    with REC_LOCK:
        r = REC.get(name)
        if r and r.status == "grabando":
            return 200, dict(ok=True, ya_grabando=True, **dict(r.info(), **links(base, r)))
        if sum(1 for x in REC.values() if x.status == "grabando") >= MAX_ACTIVAS:
            return 429, {"ok": False, "error": "máximo de grabaciones simultáneas (%d)" % MAX_ACTIVAS}
        rid_keep = r.rid if r else None
        if r and nuevo:
            shutil.rmtree(r.dir, ignore_errors=True); r = None
        if not r and not cp:
            return 400, {"ok": False, "error": "falta cp (canal)"}
        if not r:
            r = Recorder(name, cp, src or SOURCE_TEMPLATE.format(cp=cp)); REC[name] = r
            if rid_keep: r.rid = rid_keep                  # nuevo=1 conserva el mismo id (los enlaces ya publicados siguen sirviendo)
        else:  # reanudar un evento ya finalizado (2.º tiempo, etc.)
            if cp: r.cp = cp; r.src = src or SOURCE_TEMPLATE.format(cp=cp)
            elif src: r.src = src
        if not r.src: r.src = SOURCE_TEMPLATE.format(cp=r.cp)
        if cal is not None: r.q = cal
        r.start()
        return 200, dict(ok=True, ya_grabando=False, **dict(r.info(), **links(base, r)))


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
FILE_RE = re.compile(r"/([A-Za-z0-9_\-]+)/(index\.m3u8|live\.m3u8|(?:\d+|auto)\.m3u8|\d+\.ts|key\d+\.key)")   # /EVENTO/... o /ID/... (la de calidad solo vale con id)


# ═══════════════════════════ control firmado (HMAC-SHA256) ═══════════════════════════
def _rec_hmac(accion, evento, cp, src, nuevo, exp):
    msg = "|".join((accion, evento, cp, src, "1" if nuevo else "", str(int(exp))))
    return hmac.new(CONTROL_SECRET.encode("utf-8"), msg.encode("utf-8"), hashlib.sha256).hexdigest()


def rec_firmar(accion, evento, cp="", src="", nuevo=False, ttl=300):
    """Devuelve (key, expires) para una acción de control."""
    exp = int(time.time()) + max(1, min(int(ttl), FIRMA_MAX))
    return _rec_hmac(accion, evento, cp, src, nuevo, exp), exp


def rec_firma_ok(q, accion, evento, cp, src, nuevo):
    """(True, "") solo si key/expires son válidos y corresponden EXACTAMENTE a esta petición; si no, (False, motivo)."""
    if not CONTROL_SECRET:
        return False, "control deshabilitado: define REC_CONTROL_SECRET (o REC_SECRET)"
    key = q.get("key", [""])[0].strip().lower()
    if not key:
        return False, "falta key (firma HMAC-SHA256)"
    try:
        exp = int(q.get("expires", [""])[0])
    except ValueError:
        return False, "falta expires (timestamp unix)"
    ahora = time.time()
    if exp < ahora:
        return False, "firma vencida: revisa que la hora del servidor que firma y la del VPS coincidan"
    if exp > ahora + FIRMA_MAX:
        return False, "expires demasiado lejos (máximo %d s)" % FIRMA_MAX
    if not hmac.compare_digest(key.encode("utf-8"), _rec_hmac(accion, evento, cp, src, nuevo, exp).encode("utf-8")):
        return False, "la firma no coincide (secreto, acción, evento, canal, src o nuevo distintos)"
    return True, ""


_RESERVADAS = {"botqr", "cors", "proxy", "health", "salud", "healthz", "stats", "estadisticas", "rec", "control", "ver", "favicon.ico"}
_PARAMS_PROPIOS = {"key", "expires", "src", "nuevo", "p", "u", "cp", "url", "origin", "q", "calidad"}


def rec_corto(path, q):
    """Atajo  /EVENTO?CANAL=on|off  ->  parámetros equivalentes a  ?p=EVENTO&u=iniciar|detener&cp=CANAL. None si no aplica."""
    m = re.fullmatch(r"/([A-Za-z0-9_\-]+)", path)
    if not m or m.group(1).lower() in _RESERVADAS:
        return None
    for canal, vals in q.items():
        if canal.lower() in _PARAMS_PROPIOS or not re.fullmatch(r"[A-Za-z0-9_\-]+", canal):
            continue
        v = (vals[0] if vals else "").lower()
        if v in ("on", "off"):
            q2 = {k: x for k, x in q.items() if k != canal}
            q2.update(p=[m.group(1)], cp=[canal], u=["iniciar" if v == "on" else "detener"])
            return q2
    return None


def _rec_cli_probar(args):
    """python3 app.py probar CANAL  ->  prueba el origen con y sin firma e indica qué secreto se está usando."""
    cp = re.sub(r"[^A-Za-z0-9_\-]", "", args[0]) if args else ""
    if not cp:
        print("uso: python3 app.py probar CANAL", file=sys.stderr)
        return 2
    fuente = "variable REC_SECRET" if "REC_SECRET" in os.environ else ("línea ACCESS_SECRET del archivo" if SECRET else "NINGUNO (sin configurar)")
    print("secreto del ORIGEN en uso: %s%s" % (fuente, (" · %d caracteres, empieza por %r" % (len(SECRET), SECRET[:2])) if SECRET else ""))
    url = SOURCE_TEMPLATE.format(cp=cp); res = {}
    for nombre, u in (("firmada", sign_url(url, cp) if SECRET else None), ("sin firma", url)):
        if not u: continue
        try:
            r = requests.get(u, headers={"User-Agent": UA}, timeout=(5, 12)); res[nombre] = r.status_code
            print("  %-9s -> %d  %s" % (nombre, r.status_code, r.text[:30].replace("\n", " ") if r.status_code == 200 else ""))
        except Exception as e:
            res[nombre] = 0; print("  %-9s -> error: %s" % (nombre, str(e)[:90]))
    if res.get("firmada") == 200: print("OK: el secreto del origen es correcto.")
    elif res.get("sin firma") == 200: print("El origen responde SIN firma: deja REC_SECRET / ACCESS_SECRET vacío.")
    else: print("El origen rechaza: pega el ACCESS_SECRET correcto del ORIGEN (o el origen bloquea la IP de este VPS).")
    return 0


def _rec_cli_firmar(args):
    uso = ("uso:  python3 app.py firmar on|off EVENTO CANAL [SEGUNDOS] [CALIDAD: 1080|720|480|360|160|auto]\n"
           "      python3 app.py firmar borrar EVENTO [SEGUNDOS]")
    if not CONTROL_SECRET:
        print("REC_CONTROL_SECRET / REC_SECRET vacío", file=sys.stderr)
        return 2
    cal = None
    try:
        verbo = args[0].lower(); evento = slug(args[1])
        if verbo in ("on", "iniciar", "off", "detener"):
            accion = "iniciar" if verbo in ("on", "iniciar") else "detener"
            cp = re.sub(r"[^A-Za-z0-9_\-]", "", args[2])
            ttl = int(args[3]) if len(args) > 3 else 300
            if len(args) > 4:
                cal = _calidad(args[4])
                if cal is None: raise ValueError
            if not cp: raise ValueError
        elif verbo == "borrar":
            accion, cp = "borrar", ""
            ttl = int(args[2]) if len(args) > 2 else 300
        else:
            raise ValueError
        if not evento: raise ValueError
    except (IndexError, ValueError):
        print(uso, file=sys.stderr)
        return 2
    key, exp = rec_firmar(accion, evento, cp, ttl=ttl)
    if accion == "borrar":
        print("/?p=%s&u=borrar&key=%s&expires=%d" % (evento, key, exp))
    else:
        print("/%s?%s=%s&key=%s&expires=%d%s" % (evento, cp, "on" if accion == "iniciar" else "off", key, exp,
                                                "&q=%d" % cal if (cal and accion == "iniciar") else ""))
    return 0


class _HandlerUnido(_Handler):
    """Un solo puerto: primero las rutas del grabador; todo lo demás va al proxy CORS."""

    def _botqr(self, q):
        """/botqr  →  página para vincular el WhatsApp del CDN (QR, o código por número si el QR no sirve)."""
        import html as _h
        tel = re.sub(r"\D", "", q.get("tel", [""])[0]); refresco = ""; cuerpo = ""
        if WA.listo.is_set():
            cuerpo = "<h2>✅ WhatsApp vinculado</h2><p>El bot ya puede subir y leer bloques. No hace falta hacer nada más.</p>"
        elif tel:
            try:
                cuerpo = "<h2>Tu código</h2><div class=c>%s</div><p>WhatsApp → ⋮ → <b>Dispositivos vinculados</b> → Vincular un dispositivo → <b>Vincular con el número de teléfono</b> → escribe este código.</p>" % _h.escape(WA.codigo(tel))
            except Exception as ex:
                cuerpo = "<h2>No se pudo generar el código</h2><p>%s</p>" % _h.escape(str(ex)[:200]); refresco = "<meta http-equiv=refresh content=6>"
        elif WA.qr:
            try:
                import segno
                svg = segno.make(WA.qr, error="m").svg_inline(scale=6, border=3, dark="#000", light="#fff")
            except Exception as ex:
                svg = "<p>no se pudo dibujar el QR: %s</p>" % _h.escape(str(ex)[:100])
            cuerpo = ("<h2>Escanea con el WhatsApp del bot</h2><div class=q>%s</div><p>WhatsApp → ⋮ → <b>Dispositivos vinculados</b> → Vincular un dispositivo. El QR cambia solo cada ~20 s.</p>"
                      "<hr><p><b>¿Estás en el mismo teléfono?</b> No puedes escanear tu propia pantalla: pon el número del bot y vincula con código.</p>"
                      "<form>"
                      "<input name=tel placeholder=\"51999999999 (con código de país)\" inputmode=numeric> <button>Dame un código</button></form>") % svg
            refresco = "<meta http-equiv=refresh content=15>"
        else:
            cuerpo = "<h2>Conectando…</h2><p>%s</p><p>Esta página se recarga sola.</p>" % _h.escape(WA.estado()); refresco = "<meta http-equiv=refresh content=3>"
        body = ("<!doctype html><html lang=es><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>%s<title>Vincular bot</title>"
                "<style>body{font:16px system-ui;max-width:460px;margin:24px auto;padding:0 16px;background:#111;color:#eee;text-align:center}"
                ".q{background:#fff;padding:10px;display:inline-block;border-radius:8px}.q svg{width:100%%;max-width:300px;height:auto}"
                ".c{font:700 34px monospace;letter-spacing:6px;background:#222;border-radius:8px;padding:16px;margin:12px 0}"
                "input,button{font-size:16px;padding:10px;border-radius:6px;border:0;margin:4px}button{background:#25d366;color:#000}hr{border-color:#333}</style></head><body>%s</body></html>") % (refresco, cuerpo)
        b = body.encode("utf-8")
        self._rhead(200, "text/html; charset=utf-8", len(b))
        if self.command != "HEAD": self.wfile.write(b)

    def _atender(self):
        path, _, qs = self.path.partition("?")
        q = parse_qs(qs)
        if path == "/botqr" and self.command != "OPTIONS": return self._botqr(q)
        archivo = FILE_RE.fullmatch(path)
        ver = re.fullmatch(r"/ver/([A-Za-z0-9_\-]+)", path)
        control = path in ("/rec", "/control") or (
            path == "/" and ("u" in q or "p" in q) and not qs.startswith(("url=", "origin=")))
        off = None
        if OFF_PUBLICO and not (archivo or ver or control) and q.get("off", [""])[0].lower() in ("1", "true", "si"):
            off = re.fullmatch(r"/([A-Za-z0-9_\-]+)/([A-Za-z0-9_\-]+)", path)            # /EVENTO/CANAL?off=1  (sin firma)
            if off and off.group(1).lower() in _RESERVADAS: off = None
        corto = None if (archivo or ver or control or off) else rec_corto(path, q)   # atajo /EVENTO?CANAL=on|off
        if not (archivo or ver or control or corto or off):
            return super()._atender()
        if self.command == "OPTIONS":
            return self._rhead(204, "text/plain", 0)
        if off:
            if self.command not in ("GET", "POST"): return self._rjson(405, {"ok": False, "error": "usa GET"})
            name, canal = off.group(1), off.group(2)
            r = REC.get(name)
            if not r or (r.cp and r.cp != canal):          # no se revela cuál es el canal real
                return self._rjson(404, {"ok": False, "error": "evento/canal no existe"})
            rlog.info("[%s] apagado por /%s/%s?off=1 (%s)", name, name, canal, self.client_address[0])
            return self._rjson(*do_detener(name))
        if archivo:
            nombre, fn = archivo.group(1), archivo.group(2)
            r = por_id(nombre)
            if r: return self._file_id(r, fn)
            if not RUTA_NOMBRE or re.fullmatch(r"(?:\d+|auto)\.m3u8", fn):    # por nombre solo existen index/live/N.ts/keyN.key
                return self._rjson(404, {"ok": False, "error": "no existe"})
            return self._file(nombre, fn)
        if ver:
            rr = por_id(ver.group(1)) or (REC.get(ver.group(1)) if RUTA_NOMBRE else None)
            src = "/%s/index.m3u8" % (rr.rid if rr else ver.group(1))
            body = PLAYER.replace("__T__", ver.group(1)).replace("__SRC__", src).encode("utf-8")
            self._rhead(200, "text/html; charset=utf-8", len(body))
            if self.command != "HEAD": self.wfile.write(body)
            return
        return self._control(corto or q)

    def _rhead(self, code, ctype, length, cache="no-store"):
        self.send_response(code)
        self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", cache)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.end_headers()

    def _rjson(self, code, obj):
        b = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self._rhead(code, "application/json; charset=utf-8", len(b))
        if self.command != "HEAD": self.wfile.write(b)

    def _base(self):
        if PUBLIC_URL: return PUBLIC_URL.rstrip("/")
        proto = self.headers.get("X-Forwarded-Proto") or ("https" if '"https"' in self.headers.get("CF-Visitor", "") else "http")
        return "%s://%s" % (proto, self.headers.get("Host", "localhost"))

    def _file_id(self, r, fn):
        """Rutas por id:  index.m3u8 = master,  <alto>.m3u8 / auto.m3u8 = el DVR,  live.m3u8,  N.ts,  keyN.key."""
        if fn == "index.m3u8":
            txt = r.master()
            if txt is None: return self._rjson(404, {"ok": False, "error": "aún no hay segmentos"})
            b = txt.encode("utf-8")
            self._rhead(200, CT["m3u8"], len(b), "no-cache, no-store, must-revalidate")
            if self.command != "HEAD": self.wfile.write(b)
            return
        if re.fullmatch(r"(?:\d+|auto)\.m3u8", fn): fn = "index.m3u8"
        return self._file(r.name, fn)

    def _file(self, name, fn):
        r = REC.get(name)
        fp = os.path.join(DATA_DIR, name, fn)
        try: f = open(fp, "rb")
        except OSError:
            # el .ts ya no está en disco: o se re-subió a otro proveedor (redirige) o está dentro de un bloque de WhatsApp (se lee de allí)
            m = re.fullmatch(r"(\d+)\.ts", fn)
            if m and r:
                n = int(m.group(1))
                with r.lock: seg = next((x for x in r.segs if x["n"] == n and not x.get("x")), None)
                u = (seg or {}).get("u")
                if u:
                    self.send_response(302); self.send_header("Location", u)
                    self.send_header("Access-Control-Allow-Origin", "*"); self.send_header("Content-Length", "0")
                    self.send_header("Cache-Control", "public, max-age=3600"); self.end_headers()
                    return
                if seg and (seg.get("wa") or "b" in seg): return self._ts_whatsapp(r, seg)
            return self._rjson(404, {"ok": False, "error": "no existe"})
        with f:   # se mide el archivo ya abierto: el m3u8 puede reemplazarse mientras se sirve
            ext = fn.rsplit(".", 1)[1]
            self._rhead(200, CT[ext], os.fstat(f.fileno()).st_size,
                        "no-cache, no-store, must-revalidate" if ext == "m3u8" else "public, max-age=3600")
            if self.command == "HEAD": return
            shutil.copyfileobj(f, self.wfile, 262144)

    def _ts_whatsapp(self, r, seg):
        """.ts guardado cifrado en WhatsApp (un archivo por .ts, o un bloque de eventos viejos): se lee, se descifra y se sirve."""
        if seg.get("wa"): b = seg["wa"]; o, l = 0, b["len"]
        else: b = r.blocks.get(str(seg["b"])); o, l = seg.get("o", 0), seg.get("l", 0)
        if not b: return self._rjson(404, {"ok": False, "error": "bloque no encontrado"})
        try:
            d = WA_SEG.get((b["dp"], o), lambda: WA.leer(b, o, o + l - 1, ts=True))
        except Exception as e:
            rlog.warning("[%s] %d.ts no se pudo leer de WhatsApp: %s", r.name, seg["n"], str(e)[:140])
            return self._rjson(502, {"ok": False, "error": "WhatsApp no entregó el segmento"})
        self._servir_rango(len(d), lambda a, z: d[a:z + 1], "video/mp2t", "public, max-age=3600")

    def _servir_rango(self, total, leer, ctype, cache):
        """Responde con soporte de Range (206). `leer(a, z)` devuelve los bytes [a, z]; se manda en trozos de 1 MB."""
        ini, fin, code = 0, total - 1, 200
        m = re.fullmatch(r"bytes=(\d*)-(\d*)", (self.headers.get("Range") or "").strip())
        if m and (m.group(1) or m.group(2)):
            if m.group(1):
                ini = int(m.group(1)); fin = min(total - 1, int(m.group(2))) if m.group(2) else total - 1
            else:
                ini = max(0, total - int(m.group(2)))
            if ini > fin or ini >= total:
                self.send_response(416); self.send_header("Content-Range", "bytes */%d" % total)
                self.send_header("Access-Control-Allow-Origin", "*"); self.send_header("Content-Length", "0"); self.end_headers()
                return
            code = 206
        if self.command == "HEAD": primero = b""
        else:
            try: primero = leer(ini, min(fin, ini + 1048575))     # se lee ANTES de mandar cabeceras: si WhatsApp falla, se responde 502
            except Exception as e:
                rlog.warning("lectura de WhatsApp falló: %s", str(e)[:140])
                return self._rjson(502, {"ok": False, "error": "WhatsApp no entregó el archivo"})
        self.send_response(code)
        self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(fin - ini + 1))
        self.send_header("Accept-Ranges", "bytes"); self.send_header("Cache-Control", cache)
        if code == 206: self.send_header("Content-Range", "bytes %d-%d/%d" % (ini, fin, total))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Expose-Headers", "Content-Range, Accept-Ranges, Content-Length")
        self.end_headers()
        if self.command == "HEAD": return
        self.wfile.write(primero); self._bytes += len(primero)
        pos = ini + len(primero)
        while pos <= fin:
            z = min(fin, pos + 1048575)
            d = leer(pos, z)
            self.wfile.write(d); self._bytes += len(d); pos = z + 1

    def _control(self, q):
        name = slug(q.get("p", [""])[0]); act = q.get("u", [""])[0].lower()
        cp = re.sub(r"[^A-Za-z0-9_\-]", "", q.get("cp", [""])[0]); base = self._base()
        if act == "estado":
            if name:
                r = REC.get(name) or por_id(q.get("p", [""])[0].strip().lower())
                if not r: return self._rjson(404, {"ok": False, "error": "evento no existe"})
                return self._rjson(200, dict(ok=True, **dict(r.info(), **links(base, r))))
            return self._rjson(200, {"ok": True, "eventos": [dict(r.info(), **links(base, r)) for r in REC.values()]})
        if act in ("iniciar", "detener", "borrar"):
            if not name: return self._rjson(400, {"ok": False, "error": "falta p (evento)"})
            cp_raw = q.get("cp", [""])[0]; src_raw = q.get("src", [""])[0]
            nuevo = q.get("nuevo", [""])[0] in ("1", "true", "si")
            # la firma cubre exactamente lo que llegó (cp/src/nuevo tal cual): nada se puede cambiar después de firmar
            ok, motivo = rec_firma_ok(q, act, name, cp_raw, src_raw, nuevo)
            if not ok:
                return self._rjson(403, {"ok": False, "error": motivo, "ahora": int(time.time())})
            if act == "iniciar":
                src = src_raw if re.match(r"https?://", src_raw) else ""
                cal = None; q_raw = (q.get("q", [""])[0] or q.get("calidad", [""])[0]).strip()
                if q_raw:
                    cal = _calidad(q_raw)
                    if cal is None:
                        return self._rjson(400, {"ok": False, "error": "calidad no válida: usa 1080, 720, 480, 360, 160 o auto"})
                return self._rjson(*do_iniciar(base, name, cp, src, nuevo, cal))
            if act == "detener":
                r = REC.get(name)
                if r and cp and r.cp and r.cp != cp:
                    return self._rjson(409, {"ok": False, "error": "el canal no coincide con el del evento", "canal_evento": r.cp})
                return self._rjson(*do_detener(name))
            return self._rjson(*do_borrar(name))
        self._rjson(200, {"ok": True, "uso": "/EVENTO?CANAL=on|off&key=FIRMA&expires=TS  |  /?p=EVENTO&u=estado|borrar"})


# ═══════════════════════════ mantenimiento / arranque ═══════════════════════════
def janitor():
    while True:
        time.sleep(1800)
        if KEEP_HOURS <= 0: continue
        with REC_LOCK:
            for name, r in list(REC.items()):
                if r.status == "finalizado" and r.t_end and time.time() - r.t_end > KEEP_HOURS * 3600:
                    shutil.rmtree(r.dir, ignore_errors=True); REC.pop(name, None)
                    rlog.info("[%s] borrado por antigüedad", name)


def _resubidor():
    """Re-sube en segundo plano los .ts que quedaron en disco (respaldo local) cuando WhatsApp (u otro proveedor remoto) vuelve."""
    if not [p for p in UPLOADERS if p != "local"]: return
    while True:
        time.sleep(4)
        for r in list(REC.values()):
            try: r._resubir_locales()
            except Exception: rlog.exception("resubidor")


def _empacador():
    """Cada 30 s revisa todos los eventos y sube lo que quedó en disco (respaldo local)."""
    while not APAGANDO.wait(30):
        for r in list(REC.values()):
            try: r._mantener()
            except Exception: rlog.exception("empacador")


def main():
    logging.basicConfig(level=getattr(logging, CFG.log_nivel, logging.INFO), stream=sys.stdout,
                        format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
    servidor = _Servidor((CFG.host, CFG.puerto), _HandlerUnido)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    os.makedirs(DATA_DIR, exist_ok=True)
    for name in sorted(os.listdir(DATA_DIR)):
        if os.path.isfile(os.path.join(DATA_DIR, name, "meta.json")):
            r = Recorder(name); REC[name] = r
            if r.status == "grabando":
                rlog.info("[%s] reanudando tras reinicio", name); r.start()
    threading.Thread(target=janitor, daemon=True, name="limpieza").start()
    threading.Thread(target=_mantenimiento, daemon=True, name="mantenimiento").start()
    if RESUBIR_LOCAL: threading.Thread(target=_resubidor, daemon=True, name="resubidor").start()
    WA.iniciar()
    if WA_ACTIVO: threading.Thread(target=_empacador, daemon=True, name="empacador").start()

    def parar(*_):
        log.info("cerrando...")
        threading.Thread(target=servidor.shutdown, daemon=True).start()

    for s in (signal.SIGINT, signal.SIGTERM):
        try:
            signal.signal(s, parar)
        except (ValueError, OSError):
            pass
    log.info("CORS PROXY PRO v%s en http://%s:%d/cors?url=URL&origin=SITIO", VERSION, CFG.host, CFG.puerto)
    log.info("cache=%sMB pool=%d simultaneos=%d rate=%s/s por IP | clave=%s sitios=%s proxy_confiable=%s",
             CFG.cache_mb, CFG.pool_max, CFG.max_simultaneos, CFG.rate or "sin limite",
             "si" if CFG.claves else "no", ",".join(CFG.origenes_ok) or "cualquiera",
             "si" if CFG.confiar_proxy else "no")
    if CFG.permitir_privadas:
        log.warning("CORS_PERMITIR_PRIVADAS activo: el anti-SSRF esta DESACTIVADO (solo para pruebas)")
    if not SECRET: rlog.warning("ACCESS_SECRET/REC_SECRET sin configurar: NO se firman las URLs del origen (si el origen da 403, pega su secreto)")
    if not CONTROL_SECRET: rlog.warning("REC_CONTROL_SECRET/REC_SECRET vacío: el control de eventos queda DESHABILITADO")
    if LOGO_ACTIVO:
        rlog.info("logo %s incrustado en cada .ts (x264 %s crf %d, posición %s%s, %d ffmpeg a la vez)", LOGO_PATH, LOGO_PRESET, LOGO_CRF,
                  LOGO_POS, ", alto %dpx" % LOGO_ALTO if LOGO_ALTO else ", alto %g%% del video" % LOGO_PCT, LOGO_PARALELO)
    else:
        rlog.warning("logo: NO se incrusta (%s)", "apagado con REC_LOGO=0" if LOGO_APAGADO else "falta ffmpeg" if not FFMPEG else "no existe %s" % LOGO_PATH)
    rlog.info("grabador: /EVENTO?CANAL=on|off · datos en %s · control firmado (HMAC-SHA256) %s · WhatsApp CDN %s (un .ts = un archivo en WhatsApp · subida %s) · proveedores: %s",
              DATA_DIR, "ACTIVO" if CONTROL_SECRET else "DESHABILITADO", "ACTIVO" if WA_ACTIVO else "desactivado",
              "directa (sin cifrar) si funciona" if WA_DIRECTO else "cifrada", ",".join(UPLOADERS))
    try:
        servidor.serve_forever(poll_interval=0.5)
    finally:
        servidor.server_close()
        APAGANDO.set()
        recs = list(REC.values())
        for r in recs: r.stop_evt.set()      # avisa a todos a la vez; luego espera a cada uno
        for r in recs: r.halt()
        POOL.cerrar_todo()
        WA.cerrar()
        log.info("proxy detenido")


def _cli_probar_wa():
    """python3 app.py probar-wa  →  vincula WhatsApp (QR la 1.ª vez), sube un archivo de prueba y lo lee de vuelta por los dos caminos."""
    logging.basicConfig(level=logging.INFO, stream=sys.stdout, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
    print("Conectando a WhatsApp... (la primera vez sale un QR: WhatsApp → Dispositivos vinculados → Vincular un dispositivo)")
    WA.iniciar()
    if not WA.listo.wait(300):
        print("NO se conectó: %s" % (WA.err or "sin respuesta en 5 min")); return 1
    malos = 0
    datos = b"\x47" + os.urandom(188 * 3000 - 1)                 # ~550 KB con pinta de MPEG-TS
    try:
        b = WA.subir(datos)
    except Exception as e:
        print("SUBIDA FALLÓ: %s" % e); return 1
    print("subida OK · %d bytes" % b["len"])
    try:
        x = WA._cdn(b, 1000, 5000)
        print("lectura por RANGOS (la rápida): %s" % ("OK" if x == datos[1000:5001] else "DISTINTA ← el descifrado no coincide"))
        malos += x != datos[1000:5001]
    except Exception as e:
        print("lectura por rangos FALLÓ: %s\n  → no pasa nada: se usará la descarga completa de neonize (más lenta, con caché)" % e)
    try:
        y = WA._completo(b)
        print("descarga completa (respaldo): %s" % ("OK" if y == datos else "DISTINTA"))
        malos += y != datos
    except Exception as e:
        print("descarga completa FALLÓ: %s" % e); malos += 1
    try:
        d = WA.subir_directo(datos); WA.verificar_directo(d, datos)
        print("subida DIRECTA (sin cifrar): OK · URL abierta → %s" % d["url"][:110])
        print("  → los .ts se guardarán con su URL directa de WhatsApp")
    except Exception as e:
        print("subida DIRECTA falló: %s\n  → no pasa nada: se subirá cifrado y este programa lo servirá descifrando (REC_WA_DIRECTO=0 para no intentarlo)" % e)
    print("FFMPEG: %s" % (FFMPEG or "NO ENCONTRADO (apt install ffmpeg): sin él no se puede poner el logo"))
    return 1 if malos else 0


def _cli_probar_logo():
    """python3 app.py probar-logo  →  crea un .ts de prueba, le pone el logo y lo guarda en prueba-logo.ts (ábrelo con VLC)."""
    if not FFMPEG: print("NO hay ffmpeg (apt install ffmpeg)"); return 1
    if LOGO_APAGADO: print("REC_LOGO=0: el logo está apagado"); return 1
    if not os.path.isfile(LOGO_PATH): print("NO existe %s (pon logo.png junto a app.py o usa REC_LOGO=/ruta)" % LOGO_PATH); return 1
    gen = subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=1280x720:rate=25:duration=6",
                          "-f", "lavfi", "-i", "sine=frequency=440:duration=6", "-c:v", "libx264", "-c:a", "aac", "-shortest",
                          "-output_ts_offset", "10000", "-f", "mpegts", "pipe:1"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if gen.returncode != 0: print("no se pudo crear el video de prueba: %s" % gen.stderr.decode("utf-8", "replace")[-300:]); return 1
    t0 = time.time()
    p = subprocess.run(_cmd_logo(*_info_logo(gen.stdout, "prueba", True)), input=gen.stdout, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0 or len(p.stdout) < 1000:
        print("FALLÓ: %s" % p.stderr.decode("utf-8", "replace")[-400:]); return 1
    with open("prueba-logo.ts", "wb") as f: f.write(p.stdout)
    print("OK: prueba-logo.ts (%d KB) en %.1f s para 6 s de video · posición %s · logo %s" % (len(p.stdout) // 1024, time.time() - t0, LOGO_POS, LOGO_PATH))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "probar-wa":
        _rc = _cli_probar_wa(); sys.stdout.flush(); WA.cerrar(); os._exit(_rc)     # neonize deja un hilo no-daemon: se sale a la fuerza
    if len(sys.argv) > 1 and sys.argv[1] == "probar-logo":
        sys.exit(_cli_probar_logo())
    if len(sys.argv) > 1 and sys.argv[1] == "firmar":
        sys.exit(_rec_cli_firmar(sys.argv[2:]))
    if len(sys.argv) > 1 and sys.argv[1] == "probar":
        sys.exit(_rec_cli_probar(sys.argv[2:]))
    main()
