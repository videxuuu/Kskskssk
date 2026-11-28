"""
Bot de WhatsApp (no oficial, neonize): stickers, descargas y antilink.

Comandos (ponlos como texto del video/foto o respondiendo a uno):
  /SV   video con sonido -> STICKER CON SONIDO (formato nuevo de WhatsApp)
  /SVA  video con sonido -> sticker animado SIN audio + el audio aparte en MP3
  /SVN  video            -> sticker animado sin sonido
  /stk  foto             -> sticker estatico
        Formatos: /SV 1:1  /SV 9:16  /SV 16:9  /SV circulo  /SV lleno  (sin nada = original)
  /add [formato] -> pone audio a un sticker/imagen/video/GIF. Manda /add y sigue
        las instrucciones, o todo junto: imagen con texto /add respondiendo a un audio.
        /cancelar para salir.
  /voz /efecto NOMBRE /formatos
  /toimg  (respondiendo a un sticker) -> lo convierte en imagen

  /tiktok URL   -> video de TikTok sin marca de agua
                   (/tiktok URL mp3 -> solo el audio)
                   (/tiktok URL /SV  -> lo convierte en sticker; tambien /SVN y /SVA)
  /yt URL [mp3]  -> video o audio de YouTube (/ytmp3 URL = solo audio)
  /fb URL [mp3]  -> video o audio de Facebook
  /ig URL [mp3]  -> video o audio de Instagram
  /yts texto     -> 5 resultados de busqueda en YouTube
  /mp3           -> (respondiendo a un video o audio) lo convierte a mp3
  /ping          -> prueba y tiempo activo
  /bot off|on|estado -> (admins, por grupo) off: no responde comandos; solo modera
  /cola         -> estado de la cola de trabajos
  /menu         -> muestra los comandos

  /stikers      -> stickers guardados (ya NO se guardan nuevos; GUARDAR_STICKERS=1 para volver a guardar)
                   filtros: hoy | ayer | semana | mes | 2026-11-25 | 20/11
                            dur 3-6 | dur>4 | peso<300 (KB) | sonido | mudo | foto
                            pag 2     /stikers borrar N
  /link [N]     -> reenvia el sticker N (de CUALQUIER persona) o, sin numero, tu ultimo,
                   para guardarlo en WhatsApp
                   (mantener presionado > Agregar a favoritos). Solo manda el
                   sticker, sin ningun enlace.
  /galeria      -> enlace PRIVADO a tu pagina web de stickers (miniaturas pequenas):
                   compartir a WhatsApp, descargar uno o TODO el paquete en ZIP,
                   seleccionar varios y borrar. Usa PUBLIC_URL (por defecto http://au3.nodaroo.fun:26266).
  PUBLIC_URL/stikers1 -> galeria PUBLICA con los stickers de TODOS (solo ver, descargar y compartir)
                   /galeria nuevo cambia la clave (el enlace viejo deja de funcionar)
  /paquete [filtros] -> TODOS tus stickers en paquetes .wastickers (filtros de /stikers)
                   /paquete zip  = ZIP con los originales y sus audios
  /clave TU_CLAVE -> en chats PRIVADOS el bot no responde a nadie hasta que
                   escriban la clave (CLAVE_PRIVADO, por defecto "videxlol").
                   /clave salir  cierra el acceso. En grupos no hace falta.

FLUIDEZ: los stickers se mantienen en FPS_MINIMO cuadros por segundo o mas (12 por defecto);
si un video no cabe en el peso maximo se baja calidad/tamano y, si aun asi no cabe, se acorta.

DURACION: los stickers pueden durar hasta 5 minutos (MAX_SEG y MAX_SEG_SONIDO, en
segundos, se pueden cambiar con variables de entorno). WhatsApp limita el peso
(~500 KB animado, ~900 KB con sonido), asi que un video largo se comprime mas
(menos cuadros por segundo y menos detalle) y si aun asi no cabe se acorta solo.

ANTI-REPETIDOS: la misma persona no puede convertir el mismo video/foto (mismo
comando) ni bajar el mismo TikTok otra vez dentro de DUPLICADO_SEG segundos.

  /antilink on|grupos|off|estado|strikes N   (solo admins, en grupos)
      on      borra TODOS los enlaces de quien no sea admin
      grupos  borra solo enlaces de grupos/canales de WhatsApp
      strikes N  a las N infracciones expulsa al usuario (0 = nunca expulsa)
  El bot debe ser ADMIN del grupo para borrar mensajes y expulsar.

  /ban [numero] motivo   (solo admins, en grupos)
      Respondiendo al usuario:  /ban motivo     |  o con numero: /ban 59171234567 motivo
      Lo expulsa del grupo, borra el mensaje al que respondiste y avisa con el motivo.
      Si lo escribe un usuario normal NO pasa nada y NO responde nada.
      Si el baneado vuelve a entrar y escribe, se borra y se expulsa otra vez.
  /baneados [clave]      lista numerada de TODOS los baneados (admins, o con la clave desde cualquier chat)
  /baneados nsfw|manual|aqui|texto   filtra la lista (los numeros no cambian al filtrar)
  /unbane N clave        quita el ban del numero N de esa lista (N,N,N para varios), desde cualquier chat
  /unban numero|nombre|ultimos digitos clave  quita el ban en TODOS los grupos, desde cualquier chat
                         (CLAVE_UNBAN, por defecto videx; con clave mala no responde).
                         Sin clave: solo admins, solo en ese grupo, o respondiendo al usuario.
                         Al desbanear intenta agregarlo de nuevo (o le manda el enlace por privado);
                         aunque no este en la lista, dentro del grupo igual intenta agregarlo.
  /linkw                 manda el enlace de invitacion del grupo (solo admins; el bot debe ser admin)
  /groserias on|off      (solo admins) borra los mensajes con groserias de quien no sea admin.
      Lista editable en GROSERIAS (o variable GROSERIAS_EXTRA="palabra1,palabra2").
  /nsfw on|off|estado    (solo admins) filtro anti PORNOGRAFIA: ACTIVO POR DEFECTO en todos los
      grupos, sin configurar nada ni usar keys. Revisa fotos, videos, stickers y GIF de quien no
      sea admin; si detecta algo borra el mensaje, EXPULSA a quien lo mando y lo anota como
      baneado (/unban NUMERO lo quita). Tambien borra y expulsa por enlaces a paginas
      porno/gore conocidas. Detector: modelo NudeNet 320n corriendo con onnxruntime + numpy
      (local y gratis, ~140 MB, sin OpenCV; el bot lo instala solo la primera vez si falta).
      /nsfw off lo apaga en ese grupo y /nsfw on lo vuelve a prender.
      Sensibilidad: NSFW_UMBRAL (fotos/videos 0.60), NSFW_UMBRAL_STICKER (0.40), NSFW_UMBRAL_DIBUJO (0.45).
      Los stickers llevan umbrales mas bajos (por ahi llega el porno) y se revisan con mosaico
      (imagen entera + 5 recortes). Lo dudoso (una sola deteccion media) solo se BORRA y expulsa si
      reincide; se expulsa directo con una deteccion fuerte (NSFW_FUERTE 0.80 fotos, NSFW_FUERTE_STICKER
      0.65 stickers), con dos partes del cuerpo a la vez o con varios cuadros.
  /nsfw log              ultimas detecciones (datos, nunca la imagen)
  /nsfw falso [N]        el bot se equivoco: desbanea, vuelve a agregar y ese archivo nunca se marca mas
  /nsfw ok               (respondiendo a un sticker/imagen) permitirlo para siempre
  /nsfw probar           (respondiendo a un sticker/imagen/video) dice que ve el filtro y con que
      puntajes, sin borrar ni expulsar a nadie. Util para saber por que algo se escapo.
  /nsfw reintentar       vuelve a cargar el detector (despues de liberar disco en el servidor)
  /full [on|off]         (solo admins) on (por defecto): solo los admins pueden escribir en el
      grupo. off: vuelven a escribir todos. El bot debe ser ADMIN del grupo.
  Los mensajes "/tiktok URL" (o /tt) NO se borran: el enlace de TikTok que
  viene con el comando se deja pasar. Un TikTok suelto si se borra.

LIMITE: cada persona puede tener hasta MAX_POR_PERSONA (5) trabajos a la vez (sticker o
descarga). Si pide uno mas antes de que termine alguno, el bot le dice que espere.
Ademas hay una cola global (MAX_SIMULTANEOS trabajos a la vez).

TIKTOK: sin marca de agua. Prueba TikWM, despues tiktokvideodl.com y al final
yt-dlp (pip install -U "yt-dlp[default]").
Si pones /SV (u otro comando de sticker) sin video/foto, el bot no responde.

Todos los stickers llevan la firma del TikTok (nombre del paquete y autor).

Extras de la version anterior:
  !grupo Nombre   crea un grupo contigo adentro
  !ping           prueba

Requisitos:
  pip install neonize
  pip install pillow
  pip install onnxruntime numpy   (filtro /nsfw; si faltan, el bot los instala solo, ~130 MB.
      El modelo de deteccion lo baja solo a la carpeta modelos/. NO hace falta nudenet ni OpenCV)
  pip install -U "yt-dlp[default]"
  pip install -U deno   (yt-dlp lo necesita para YouTube)
  ffmpeg instalado y en el PATH (con soporte libwebp y libopus)

NOTA SOBRE EL SONIDO: el sticker con sonido es un StickerMessage que lleva
adentro un AudioMessage (campo 26) dentro de un FutureProofMessage (campo
134 del mensaje). neonize aun no tiene esos campos en su proto, asi que se
arma a mano en bytes (ver enviar_sticker_con_sonido). Solo lo ven los que
ya tienen la funcion en su WhatsApp (Android beta). Si algo falla, /SV cae
solo al modo anterior (sticker + audio aparte), igual que /SVA.

AVISO: es no oficial. Puede provocar bloqueo del numero. Usa un numero secundario.
Los nombres de metodos de neonize pueden variar segun la version.
"""

import glob
import hashlib
import hmac
import ipaddress
import json
import math
import os
import random
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import types
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from array import array
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# Hora local para las fechas de /stikers (cambia con la variable TZ).
os.environ.setdefault("TZ", "America/La_Paz")
try:
    time.tzset()
except AttributeError:  # Windows
    pass

# Carpeta temporal: en algunos hostings /tmp es muy chico y los videos/pip fallan con
# "No space left on device". Si /tmp tiene poco, se usa una carpeta dentro del bot.
def _elegir_tmp():
    try:
        libre = shutil.disk_usage(tempfile.gettempdir()).free // (1024 * 1024)
        if libre < 400:
            d = os.path.join(os.getcwd(), ".tmp")
            shutil.rmtree(d, ignore_errors=True)  # restos de una ejecucion anterior
            os.makedirs(d, exist_ok=True)
            tempfile.tempdir = d
            os.environ["TMPDIR"] = d
            print(f"/tmp tiene solo {libre} MB: uso {d} como carpeta temporal.", flush=True)
    except Exception:
        pass


_elegir_tmp()

# --- Parche para hostings sin libmagic -------------------------------------
# neonize usa la libreria "magic", que necesita libmagic del sistema. Si el
# hosting no la tiene, usamos un reemplazo simple en Python puro.
try:
    import magic  # noqa: F401
except ImportError:
    def _detectar_mime(datos: bytes) -> str:
        firmas = [
            (b"\xff\xd8\xff", "image/jpeg"),
            (b"\x89PNG\r\n\x1a\n", "image/png"),
            (b"GIF8", "image/gif"),
            (b"%PDF", "application/pdf"),
            (b"OggS", "audio/ogg"),
            (b"ID3", "audio/mpeg"),
            (b"\xff\xfb", "audio/mpeg"),
            (b"\x1a\x45\xdf\xa3", "video/webm"),
        ]
        if datos[:4] == b"RIFF" and datos[8:12] == b"WEBP":
            return "image/webp"
        if datos[4:8] == b"ftyp":
            return "video/mp4"
        for firma, mime in firmas:
            if datos.startswith(firma):
                return mime
        return "application/octet-stream"

    def _from_buffer(buf, mime=False):
        datos = bytes(buf[:32])
        tipo = _detectar_mime(datos)
        return tipo if mime else tipo

    def _from_file(path, mime=False):
        with open(path, "rb") as f:
            return _from_buffer(f.read(32), mime)

    class _Magic:
        def __init__(self, mime=False, **kwargs):
            self.mime = mime

        def from_buffer(self, buf):
            return _from_buffer(buf, self.mime)

        def from_file(self, path):
            return _from_file(path, self.mime)

    _fake = types.ModuleType("magic")
    _fake.from_buffer = _from_buffer
    _fake.from_file = _from_file
    _fake.Magic = _Magic
    sys.modules["magic"] = _fake
# ---------------------------------------------------------------------------

from neonize.client import NewClient
from neonize.events import ConnectedEv, MessageEv

client = NewClient("bot_sesion.sqlite3")

# neonize: send_message() NO acepta quoted=. Para responder citando el mensaje
# existe reply_message(texto, mensaje). Este envoltorio hace que todo el codigo
# pueda seguir llamando cli.send_message(chat, texto, quoted=message).
_send_original = client.send_message


def _armar_respuesta(texto, quoted):
    """Mensaje de texto que cita a `quoted`, armado a mano. Asi el destino lo
    decidimos nosotros (el chat/grupo) y no la libreria."""
    Msg = type(quoted.Message)
    m = Msg()
    et = m.extendedTextMessage
    et.text = texto
    ci = et.contextInfo
    ci.stanzaID = quoted.Info.ID
    ci.participant = _jid_str(quoted.Info.MessageSource.Sender)
    ci.quotedMessage.CopyFrom(quoted.Message)
    return m


def _send_compat(to, message, *args, quoted=None, **kwargs):
    """Siempre envia a `to` (el chat de donde vino el comando: grupo o privado).
    Intenta citar el mensaje; si no se puede, manda sin citar."""
    if quoted is not None and isinstance(message, str):
        try:
            return _send_original(to, _armar_respuesta(message, quoted))
        except Exception as e:
            print("Respuesta citada fallo, mando sin citar:", repr(e))
    return _send_original(to, message, *args, **kwargs)




def _send_registrado(to, message, *args, **kwargs):
    """Anota en consola cuanto tarda cada envio, y avisa si se queda esperando."""
    inicio = time.time()
    aviso = threading.Timer(
        20, print, ("[ENVIO] lleva mas de 20 s sin terminar",), {"flush": True}
    )
    aviso.daemon = True
    aviso.start()
    try:
        resp = _send_compat(to, message, *args, **kwargs)
        print(f"[ENVIO] ok en {time.time() - inicio:.1f}s", flush=True)
        return resp
    except Exception as e:
        print(f"[ENVIO] FALLO a los {time.time() - inicio:.1f}s: {e!r}"[:500], flush=True)
        raise
    finally:
        aviso.cancel()


client.send_message = _send_registrado


# ===== MODO DISCRETO (inicio) =========================================================
# WhatsApp no bloquea por "ser un bot", sino por COMO se comporta: rafagas de mensajes,
# respuestas instantaneas, muchas altas/bajas de grupo seguidas, privados a gente que
# nunca te escribio. Este bloque hace que el bot se comporte como una persona rapida pero
# normal: lee, "escribe", espera y no hace rafagas.
# Ojo: nada de esto GARANTIZA que no te bloqueen (los clientes no oficiales van contra los
# terminos de WhatsApp); solo baja bastante el riesgo. Ajusta los numeros a tu gusto.
DISCRETO = True                 # False apaga todo este bloque
ESCRIBIENDO = True              # muestra "escribiendo..." antes de responder
MARCAR_LEIDO = True             # marca como leido el mensaje al que responde
PAUSA_GLOBAL = (0.8, 2.0)       # segundos minimos entre dos envios cualesquiera
PAUSA_CHAT = (1.5, 3.2)         # segundos minimos entre dos envios al mismo chat
MAX_POR_MIN = 24                # envios por minuto en total
MAX_POR_MIN_CHAT = 12           # envios por minuto a un mismo chat
MAX_POR_HORA = 350              # envios por hora en total
ESPERA_MAXIMA = 60              # si habria que esperar mas que esto, ese envio se descarta
PAUSA_INFO_GRUPO = (2.0, 3.5)   # segundos entre consultas de datos del MISMO grupo
GRUPO_PAUSA = {"REMOVE": (3.0, 6.0), "ADD": (8.0, 15.0)}  # segundos entre acciones de grupo
GRUPO_MAX_HORA = {"REMOVE": 40, "ADD": 8}                 # por hora, todo el bot
GRUPO_MAX_HORA_CHAT = {"REMOVE": 15, "ADD": 4}            # por hora, en cada grupo
GRUPO_PAUSA_429 = 900           # segundos sin tocar grupos si WhatsApp dice rate-overlimit
GRUPO_FALLOS = 3                # expulsiones seguidas "sin permiso" en un grupo -> pausa
GRUPO_PAUSA_FALLOS = 300        # segundos de pausa (casi siempre: el bot no es admin ahi)
ENVIAR_ENLACE_PRIVADO = False   # True: /unban manda el enlace por privado (muy riesgoso)

_FRENO = {"hasta": 0.0, "log": 0.0}  # ban temporal de WhatsApp: no se envia nada hasta "hasta"
_ESTADO_PRES = {"ok": True, "fallos": 0, "leer_ok": True, "leer_fallos": 0}
_LEIDOS = deque(maxlen=500)
_LOCAL = threading.local()


def _enum_neonize(clase, *nombres):
    """Primer miembro del enum que exista con alguno de esos nombres (cambian entre versiones)."""
    for n in nombres:
        v = getattr(clase, n, None)
        if v is not None:
            return v
    return None


try:
    from neonize.utils.enum import ChatPresence as _ChatPresence
    from neonize.utils.enum import ChatPresenceMedia as _ChatPresenceMedia

    _P_ESCRIBE = _enum_neonize(_ChatPresence, "CHAT_PRESENCE_COMPOSING", "COMPOSING")
    _P_PAUSA = _enum_neonize(_ChatPresence, "CHAT_PRESENCE_PAUSED", "PAUSED")
    _M_TEXTO = _enum_neonize(_ChatPresenceMedia, "CHAT_PRESENCE_MEDIA_TEXT", "TEXT")
    _M_AUDIO = _enum_neonize(_ChatPresenceMedia, "CHAT_PRESENCE_MEDIA_AUDIO", "AUDIO")
except Exception:
    _P_ESCRIBE = _P_PAUSA = _M_TEXTO = _M_AUDIO = None
try:
    from neonize.utils.enum import ReceiptType as _ReceiptType

    _RECIBO_LEIDO = _enum_neonize(_ReceiptType, "READ")
except Exception:
    _RECIBO_LEIDO = None
if any(x is None for x in (_P_ESCRIBE, _P_PAUSA, _M_TEXTO, _M_AUDIO)):
    _ESTADO_PRES["ok"] = False


def _clave_jid(j) -> str:
    try:
        return f"{j.User}@{j.Server}"
    except Exception:
        return str(j)


def _presencia(to, escribiendo: bool, audio: bool = False):
    """'escribiendo...' / 'pausado' en el chat. Si la libreria no lo soporta, se apaga solo."""
    if not (ESCRIBIENDO and _ESTADO_PRES["ok"]):
        return
    try:
        client.send_chat_presence(
            to, _P_ESCRIBE if escribiendo else _P_PAUSA, _M_AUDIO if audio else _M_TEXTO
        )
        _ESTADO_PRES["fallos"] = 0
    except Exception as e:
        _ESTADO_PRES["fallos"] += 1
        if _ESTADO_PRES["fallos"] >= 3:
            _ESTADO_PRES["ok"] = False
            print("[DISCRETO] sin 'escribiendo...' (no funciono):", repr(e)[:150], flush=True)


def _marcar_leido(quoted):
    """Marca como leido el mensaje al que se va a responder (una persona lo lee antes)."""
    if not (MARCAR_LEIDO and _ESTADO_PRES["leer_ok"] and _RECIBO_LEIDO is not None):
        return
    try:
        info = quoted.Info
        o = info.MessageSource
        if getattr(o, "IsFromMe", False) or info.ID in _LEIDOS:
            return
        _LEIDOS.append(info.ID)
        client.mark_read(info.ID, chat=o.Chat, sender=o.Sender, receipt=_RECIBO_LEIDO)
        _ESTADO_PRES["leer_fallos"] = 0
    except Exception as e:
        _ESTADO_PRES["leer_fallos"] += 1
        if _ESTADO_PRES["leer_fallos"] >= 3:
            _ESTADO_PRES["leer_ok"] = False
            print("[DISCRETO] sin marcar leido (no funciono):", repr(e)[:150], flush=True)


def _largo_y_tipo(mensaje):
    """(caracteres, tipo) de lo que se va a enviar. tipo: texto, audio, borrar u otro."""
    if isinstance(mensaje, str):
        return len(mensaje), "texto"
    try:
        if mensaje.HasField("protocolMessage"):
            return 0, "borrar"
        if mensaje.HasField("audioMessage"):
            return 0, "audio"
        texto = mensaje.conversation or mensaje.extendedTextMessage.text
        if texto:
            return len(texto), "texto"
    except Exception:
        pass
    return 0, "otro"


def _duracion_escritura(n: int, tipo: str) -> float:
    """Cuanto 'escribe' el bot antes de enviar: crece con el largo, con tope de 4 s."""
    if not ESCRIBIENDO:
        return random.uniform(0.2, 0.6)
    if tipo == "texto":
        return min(0.7 + n * random.uniform(0.012, 0.03) + random.uniform(0.0, 0.6), 4.0)
    if tipo == "audio":
        return random.uniform(1.0, 2.2)
    return random.uniform(0.5, 1.3)


class _Ritmo:
    """Reparte los envios en el tiempo (con algo de azar) y respeta topes por minuto y hora.
    Reserva un instante de envio por mensaje; nunca duerme con el candado tomado."""

    def __init__(self):
        self.lock = threading.Lock()
        self.ultimo = 0.0
        self.todos_min = deque()
        self.todos_hora = deque()
        self.chats = {}  # chat -> {"ultimo": instante, "min": deque}

    @staticmethod
    def _podar(ev, ancho, ahora):
        while ev and ev[0] < ahora - ancho:
            ev.popleft()

    def reservar(self, chat, no_antes_de):
        """Instante (time.monotonic) en que se puede enviar, o None si habria que esperar
        mas de ESPERA_MAXIMA."""
        with self.lock:
            ahora = time.monotonic()
            t = max(ahora, no_antes_de, self.ultimo + random.uniform(*PAUSA_GLOBAL))
            c = self.chats.setdefault(chat, {"ultimo": 0.0, "min": deque()})
            t = max(t, c["ultimo"] + random.uniform(*PAUSA_CHAT))
            self._podar(self.todos_min, 60, ahora)
            self._podar(self.todos_hora, 3600, ahora)
            self._podar(c["min"], 60, ahora)
            if len(self.todos_min) >= MAX_POR_MIN:
                t = max(t, self.todos_min[-MAX_POR_MIN] + 60)
            if len(self.todos_hora) >= MAX_POR_HORA:
                t = max(t, self.todos_hora[-MAX_POR_HORA] + 3600)
            if len(c["min"]) >= MAX_POR_MIN_CHAT:
                t = max(t, c["min"][-MAX_POR_MIN_CHAT] + 60)
            if t - ahora > ESPERA_MAXIMA:
                return None
            self.ultimo = c["ultimo"] = t
            self.todos_min.append(t)
            self.todos_hora.append(t)
            c["min"].append(t)
            if len(self.chats) > 300:  # no dejar crecer el diccionario sin fin
                for k in [k for k, v in self.chats.items() if v["ultimo"] < ahora - 3600]:
                    del self.chats[k]
            return t


_RITMO = _Ritmo()


def _envolver_envio(orig, forzar_tipo=None):
    """Envuelve un metodo de envio: marca leido, 'escribe', espera su turno y envia.
    Los send_sticker/send_image/... de neonize llaman por dentro a send_message: la marca
    thread-local evita contar el mismo mensaje dos veces."""

    def envio(to, *args, **kwargs):
        if not DISCRETO or getattr(_LOCAL, "dentro", False):
            return orig(to, *args, **kwargs)
        if forzar_tipo:
            n, tipo = 0, forzar_tipo
        else:
            n, tipo = _largo_y_tipo(args[0] if args else kwargs.get("message"))
        if tipo == "borrar":  # borrar un mensaje (antilink) va sin demora
            return orig(to, *args, **kwargs)
        if time.time() < _FRENO["hasta"]:
            if time.time() - _FRENO["log"] > 60:
                _FRENO["log"] = time.time()
                print("[DISCRETO] ban temporal de WhatsApp: no envio nada por ahora", flush=True)
            return None
        chat = _clave_jid(to)
        dur = _duracion_escritura(n, tipo)
        t = _RITMO.reservar(chat, time.monotonic() + dur)
        if t is None:
            print(f"[DISCRETO] descarto un envio a {chat}: demasiado trafico", flush=True)
            return None
        quoted = kwargs.get("quoted")
        if quoted is not None:
            _marcar_leido(quoted)
        espera = (t - dur) - time.monotonic()
        if espera > 0:
            time.sleep(espera)
        _presencia(to, True, tipo == "audio")
        espera = t - time.monotonic()
        if espera > 0:
            time.sleep(espera)
        _presencia(to, False, tipo == "audio")
        _LOCAL.dentro = True
        try:
            return orig(to, *args, **kwargs)
        finally:
            _LOCAL.dentro = False

    return envio


client.send_message = _envolver_envio(client.send_message)
for _nom_envio, _tipo_envio in (
    ("send_sticker", "otro"), ("send_image", "otro"), ("send_video", "otro"),
    ("send_document", "otro"), ("send_audio", "audio"),
):
    _met_envio = getattr(client, _nom_envio, None)
    if callable(_met_envio):
        setattr(client, _nom_envio, _envolver_envio(_met_envio, _tipo_envio))
del _nom_envio, _tipo_envio, _met_envio


# ---------- acciones de grupo (expulsar / agregar) con tope y pausas ----------

def _nombre_accion(accion) -> str:
    if isinstance(accion, int):
        return {0: "ADD", 1: "REMOVE", 2: "PROMOTE", 3: "DEMOTE"}.get(accion, str(accion))
    return str(getattr(accion, "name", None) or accion).upper().split(".")[-1]


class _AccionesGrupo:
    """Espacia las altas/bajas de participantes, pone topes por hora y se frena sola si
    WhatsApp responde rate-overlimit o si el bot no tiene permiso (no es admin)."""

    def __init__(self):
        self.lock = threading.Lock()
        self.ultimo = {}      # accion -> instante del ultimo
        self.global_h = {}    # accion -> deque de instantes
        self.chat_h = {}      # (accion, grupo) -> deque de instantes
        self.pausa_hasta = 0.0
        self.fallos = {}      # grupo -> [seguidos, bloqueado_hasta]

    def antes(self, accion, chat):
        with self.lock:
            ahora = time.monotonic()
            if ahora < self.pausa_hasta:
                raise RuntimeError(
                    f"[DISCRETO] grupos en pausa por limite de WhatsApp ({int(self.pausa_hasta - ahora)} s)"
                )
            if accion == "REMOVE":
                f = self.fallos.get(chat)
                if f and ahora < f[1]:
                    raise RuntimeError(
                        f"[DISCRETO] sin permiso para expulsar aqui, en pausa ({int(f[1] - ahora)} s)"
                    )
            g = self.global_h.setdefault(accion, deque())
            c = self.chat_h.setdefault((accion, chat), deque())
            _Ritmo._podar(g, 3600, ahora)
            _Ritmo._podar(c, 3600, ahora)
            if len(g) >= GRUPO_MAX_HORA.get(accion, 10 ** 9):
                raise RuntimeError(f"[DISCRETO] tope por hora de {accion} alcanzado")
            if len(c) >= GRUPO_MAX_HORA_CHAT.get(accion, 10 ** 9):
                raise RuntimeError(f"[DISCRETO] tope por hora de {accion} en este grupo alcanzado")
            t = max(ahora, self.ultimo.get(accion, 0.0) + random.uniform(*GRUPO_PAUSA.get(accion, (2.0, 4.0))))
            if t - ahora > 60:
                raise RuntimeError("[DISCRETO] demasiadas acciones de grupo en cola")
            self.ultimo[accion] = t
            g.append(t)
            c.append(t)
        espera = t - time.monotonic()
        if espera > 0:
            time.sleep(espera)

    def despues(self, accion, chat, error, res):
        codigos = []
        if error is None:
            try:
                codigos = [getattr(r, "Error", 0) for r in (res or [])]
            except TypeError:
                codigos = []
        texto = repr(error).lower() if error is not None else ""
        limite = "overlimit" in texto or "429" in texto or 429 in codigos
        sin_permiso = (
            "403" in texto or "not-authorized" in texto or "forbidden" in texto
            or 403 in codigos or 401 in codigos
        )
        with self.lock:
            ahora = time.monotonic()
            if limite:
                self.pausa_hasta = ahora + GRUPO_PAUSA_429
                print(
                    f"[DISCRETO] WhatsApp dijo rate-overlimit: sin acciones de grupo por {GRUPO_PAUSA_429 // 60} min",
                    flush=True,
                )
            if accion == "REMOVE":
                f = self.fallos.setdefault(chat, [0, 0.0])
                if sin_permiso:
                    f[0] += 1
                    if f[0] >= GRUPO_FALLOS:
                        f[0] = 0
                        f[1] = ahora + GRUPO_PAUSA_FALLOS
                        print(
                            f"[DISCRETO] no pude expulsar {GRUPO_FALLOS} veces en {chat}: "
                            f"pausa de {GRUPO_PAUSA_FALLOS // 60} min (el bot es admin?)",
                            flush=True,
                        )
                elif error is None and not any(codigos):
                    f[0] = 0


_GRUPOS = _AccionesGrupo()
_upg_original = getattr(client, "update_group_participants", None)
if callable(_upg_original):

    def _upg_discreto(jid_grupo, participantes, accion, *args, **kwargs):
        if not DISCRETO:
            return _upg_original(jid_grupo, participantes, accion, *args, **kwargs)
        nombre, chat = _nombre_accion(accion), _clave_jid(jid_grupo)
        _GRUPOS.antes(nombre, chat)
        try:
            res = _upg_original(jid_grupo, participantes, accion, *args, **kwargs)
        except Exception as e:
            _GRUPOS.despues(nombre, chat, e, None)
            raise
        _GRUPOS.despues(nombre, chat, None, res)
        return res

    client.update_group_participants = _upg_discreto

_INFO_LOCK = threading.Lock()
_INFO_ULTIMO = {}
_info_original = getattr(client, "get_group_info", None)
if callable(_info_original):

    def _info_discreto(jid_grupo, *args, **kwargs):
        if DISCRETO:
            chat = _clave_jid(jid_grupo)
            with _INFO_LOCK:
                ahora = time.monotonic()
                t = max(ahora, _INFO_ULTIMO.get(chat, 0.0) + random.uniform(*PAUSA_INFO_GRUPO))
                _INFO_ULTIMO[chat] = t
            espera = t - time.monotonic()
            if espera > 0:
                time.sleep(espera)
        return _info_original(jid_grupo, *args, **kwargs)

    client.get_group_info = _info_discreto
# ===== MODO DISCRETO (fin) ============================================================

# Para vincular SIN escanear QR: pon aqui el numero del WhatsApp que usara el
# bot, solo digitos y con codigo de pais (Bolivia: 591XXXXXXXX).
# El bot imprimira un codigo de 8 caracteres en la consola; en WhatsApp ve a
# Dispositivos vinculados > Vincular dispositivo > "Vincular con el numero de
# telefono" y escribelo. Cuando ya este vinculado, deja TELEFONO = "".
TELEFONO = ""

# ---------- Pagina web con el QR en /qr ----------
# Abre  http://IP:PUERTO/qr  (IP y puerto estan en la pestana Network del
# panel). La pagina se actualiza sola porque el QR cambia cada ~20 segundos.
# Cuando el bot se vincula, la pagina deja de mostrar el QR.
# IMPORTANTE: quien escanee ese QR vincula SU WhatsApp al bot. No compartas
# la direccion y vincula rapido.
ESTADO = {"qr": None, "conectado": False}


def _pagina_qr() -> str:
    if ESTADO["conectado"]:
        cuerpo = "<h2>Bot ya vinculado</h2><p>No hace falta escanear nada.</p>"
    elif ESTADO.get("codigo"):
        cuerpo = (
            "<h2>Codigo de vinculacion</h2>"
            f"<p style='font-size:40px;letter-spacing:6px'><b>{ESTADO['codigo']}</b></p>"
            "<p>WhatsApp &gt; Dispositivos vinculados &gt; Vincular dispositivo "
            "&gt; Vincular con el numero de telefono</p>"
        )
    elif ESTADO["qr"] is None:
        cuerpo = "<h2>Esperando el QR...</h2><p>Se actualiza solo.</p>"
    else:
        import segno

        uri = segno.make_qr(ESTADO["qr"]).svg_data_uri(
            scale=8, border=4, dark="black", light="white"
        )
        cuerpo = (
            "<h2>Escanea con WhatsApp</h2>"
            "<p>Ajustes &gt; Dispositivos vinculados &gt; Vincular dispositivo</p>"
            f'<img src="{uri}" alt="QR" style="width:min(90vw,420px)">'
        )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<meta http-equiv='refresh' content='4'><title>QR</title></head>"
        "<body style='font-family:sans-serif;text-align:center;padding:16px'>"
        f"{cuerpo}</body></html>"
    )


class _QRHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        ruta = self.path.split("?")[0]
        m = re.fullmatch(r"/s/([A-Za-z0-9_-]{8,32})\.webp", ruta)
        if m:
            _servir_sticker(self, m.group(1))
            return
        pub = re.fullmatch(r"/stikers1(/.*)?", ruta)
        if pub:  # galeria PUBLICA con todos los stickers (solo ver, descargar y compartir)
            try:
                _galeria_get(self, None, pub.group(1) or "", True)
            except Exception as e:
                print("Error en la galeria publica:", repr(e)[:200])
            return
        g = re.fullmatch(r"/g/([A-Za-z0-9_-]{8,40})(/.*)?", ruta)
        if g:
            try:
                _galeria_get(self, g.group(1), g.group(2) or "")
            except Exception as e:
                print("Error en la galeria:", repr(e)[:200])
            return
        if ruta.rstrip("/") != "/qr":
            self.send_response(404)
            self.end_headers()
            return
        try:
            datos = _pagina_qr().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)
        except Exception as e:
            print("Error sirviendo /qr:", e)

    def do_POST(self):
        ruta = self.path.split("?")[0]
        g = re.fullmatch(r"/g/([A-Za-z0-9_-]{8,40})/borrar", ruta)
        if not g:
            self.send_response(404)
            self.end_headers()
            return
        try:
            _galeria_borrar(self, g.group(1))
        except Exception as e:
            print("Error borrando desde la galeria:", repr(e)[:200])

    def log_message(self, *args):  # sin ruido en la consola
        pass


def iniciar_servidor_qr():
    puerto = int(os.environ.get("SERVER_PORT", "8080"))
    try:
        servidor = ThreadingHTTPServer(("0.0.0.0", puerto), _QRHandler)
    except OSError as e:
        print(f"No pude abrir el puerto {puerto} para /qr:", e)
        return
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    print(f"QR disponible en  http://<IP-del-servidor>:{puerto}/qr")


@client.qr
def al_recibir_qr(cli: NewClient, datos_qr: bytes):
    ESTADO["qr"] = datos_qr
    print("Nuevo QR listo en /qr")



MAX_SEG = int(os.environ.get("MAX_SEG", "300"))  # duracion maxima del sticker animado (segundos): 5 minutos
MAX_ANIMADO = int(os.environ.get("MAX_ANIMADO", "500000"))  # bytes (limite de WhatsApp para stickers animados)
MAX_ESTATICO = 100_000  # bytes (limite para stickers estaticos)
MAX_SEG_SONIDO = int(os.environ.get("MAX_SEG_SONIDO", "300"))  # duracion maxima del sticker con sonido (segundos): 5 minutos
MIN_SEG_RECORTE = 6  # si el video no cabe en el peso maximo, se acorta solo hasta este minimo
MAX_SONIDO_STICKER = 900_000  # bytes (los stickers con sonido admiten ~1 MB)

# Firma que llevan TODOS los stickers (nombre del paquete y autor)
STICKER_PACK = "https://www.tiktok.com/@yoshiro.obe.sato"
STICKER_AUTOR = "https://www.tiktok.com/@yoshiro.obe.sato"

WEB = "videx.lol"  # sale al final del /menu

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

# Limite de trabajos
MAX_SIMULTANEOS = 30  # trabajos a la vez en todo el bot (el resto espera en cola)
TRABAJO_STALE = 20 * 60  # si un trabajo lleva mas de esto, se libera a la persona
MAX_POR_PERSONA = int(os.environ.get("MAX_POR_PERSONA", "5"))  # trabajos a la vez por persona

# Descargas (TikTok)
DESCARGA_MAX_BYTES = 150 * 1024 * 1024  # tope de descarga
DESCARGA_TIMEOUT = 5 * 60  # segundos maximos por descarga con yt-dlp
# duracion maxima de videos de YouTube/Facebook/Instagram (segundos)
DURACION_MAX_DESCARGA = int(os.environ.get("DURACION_MAX_DESCARGA", "1200"))
VIDEO_MAX_ENVIO = 64 * 1024 * 1024  # mas grande que esto va como documento
# API de TikTok (se puede cambiar con la variable TIKTOKDL_URL)
TT_ORIGEN = os.environ.get("TIKTOKDL_URL", "https://tiktokvideodl.com").rstrip("/")

AYUDA = (
    "/SV video -> sticker con sonido\n"
    "/SVN video -> sticker sin sonido\n"
    "/SVA video -> sticker sin audio + MP3\n"
    "/stk foto -> sticker\n"
    "/SV 1:1 | 9:16 | circulo -> con formato (/formatos)\n"
    "/add -> poner audio a sticker, imagen, video o GIF\n"
    "/voz (audio o video) -> nota de voz\n"
    "/efecto NOMBRE -> ardilla, grave, rapido, lento, eco, 8d, bajos, reversa\n"
    "/toimg (sticker) -> imagen\n"
    "/tiktok URL [mp3 | /SV | /SVN] -> video, audio o sticker\n"
    "/yt URL [mp3] -> YouTube (/ytmp3 URL = audio)\n"
    "/fb URL [mp3] -> Facebook\n"
    "/ig URL [mp3] -> Instagram\n"
    "/yts texto -> buscar en YouTube\n"
    "/mp3 (responde a video o audio) -> mp3\n"
    "/ping -> ver si el bot responde\n"
    "/bot on|off -> encender o dejar solo moderacion (admins)\n"
    "/nsfw on|off|log|falso|ok|probar -> filtro anti porno, activo por defecto (admins)\n"
    "/full on|off -> solo admins escriben (admins)\n"
    "/stikers -> tus stickers\n"
    "/link [N] -> reenviar sticker\n"
    "/galeria -> tu pagina web de stickers\n"
    "/paquete [filtros] -> todos tus stickers para WhatsApp (/paquete zip = originales)\n"
    "/cola -> estado\n"
    "/clave CLAVE -> usar en privado\n"
    f"{WEB}"
)


# ---------- ffmpeg ----------

def _hilos() -> str:
    """Nucleos por ffmpeg: se reparten entre los trabajos que estan corriendo,
    asi 30 trabajos a la vez no se pelean la CPU."""
    nucleos = os.cpu_count() or 1
    activos = max(1, _COLA["activos"])
    return str(max(1, nucleos // activos))


def _ffmpeg(args):
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-threads", _hilos(), *args],
        check=True,
        capture_output=True,
    )


# Formatos: /SV 1:1, /SV 9:16, /SVN 16:9, /stk circulo ... (sin nada = original)
_RE_RATIO = re.compile(r"^([1-9]\d?)[:x]([1-9]\d?)$")
_ALIAS_FORMATO = {
    "original": "", "cuadrado": "1:1", "vertical": "9:16", "horizontal": "16:9",
    "circulo": "circulo", "círculo": "circulo", "lleno": "lleno", "full": "lleno",
}


def _leer_formato(token: str):
    """'' = original, texto = formato, None = no es un formato valido."""
    t = (token or "").lower()
    if t in _ALIAS_FORMATO:
        return _ALIAS_FORMATO[t]
    m = _RE_RATIO.match(t)
    if m:
        w, h = int(m.group(1)), int(m.group(2))
        if 0.25 <= w / h <= 4:
            return f"{w}:{h}"
    return None


def _formato_de(args):
    """(formato, token_desconocido). Ignora el texto extra que no parezca formato."""
    for a in args:
        f = _leer_formato(a)
        if f is not None:
            return f, None
        if re.match(r"^\d+[:x]\d+$", a):
            return "", a
    return "", None


def _recorte(formato: str) -> str:
    """Filtro que se aplica ANTES de escalar (recorta desde el centro)."""
    if not formato:
        return ""
    if formato == "lleno":  # estira para llenar el cuadrado, sin recortar
        return "scale=512:512,setsar=1,"
    w, h = (1, 1) if formato == "circulo" else map(int, formato.split(":"))
    return f"crop=w='min(iw,ih*{w}/{h})':h='min(ih,iw*{h}/{w})',"


def _filtro(fps=None, lado=512, formato=""):
    """lado < 512: se codifica mas chico y se estira a 512x512 (pesa mucho menos,
    el sticker sigue siendo 512x512)."""
    base = (
        f"{_recorte(formato)}scale={lado}:{lado}:force_original_aspect_ratio=decrease,"
        f"format=rgba,pad={lado}:{lado}:(ow-iw)/2:(oh-ih)/2:color=0x00000000"
    )
    if formato == "circulo":
        base += (
            ",geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':"
            "a='if(lte(hypot(X-W/2,Y-H/2),W/2),alpha(X,Y),0)'"
        )
    if lado != 512:
        base += ",scale=512:512:flags=bilinear"
    return f"fps={fps},{base}" if fps else base


# ---------- firma @y.o.s en los stickers (EXIF del WebP) ----------

def _exif_sticker() -> bytes:
    datos = json.dumps(
        {
            "sticker-pack-id": "yos-bot-pack",
            "sticker-pack-name": STICKER_PACK,
            "sticker-pack-publisher": STICKER_AUTOR,
            "emojis": [""],
        },
        ensure_ascii=False,
    ).encode("utf-8")
    cab = bytearray(
        b"\x49\x49\x2A\x00\x08\x00\x00\x00\x01\x00\x41\x57\x07\x00"
        b"\x00\x00\x00\x00\x16\x00\x00\x00"
    )
    cab[14:18] = len(datos).to_bytes(4, "little")
    return bytes(cab) + datos


def _dim_webp(trozos):
    """(ancho, alto, tiene_alfa) de un WebP sin VP8X, o None."""
    alfa = any(c == b"ALPH" for c, _ in trozos)
    for c, d in trozos:
        if c == b"VP8L" and len(d) >= 5 and d[0] == 0x2F:
            ancho = 1 + (d[1] | ((d[2] & 0x3F) << 8))
            alto = 1 + ((d[2] >> 6) | (d[3] << 2) | ((d[4] & 0x0F) << 10))
            return ancho, alto, alfa or bool((d[4] >> 4) & 1)
        if c == b"VP8 " and len(d) >= 10 and d[3:6] == b"\x9d\x01\x2a":
            ancho = int.from_bytes(d[6:8], "little") & 0x3FFF
            alto = int.from_bytes(d[8:10], "little") & 0x3FFF
            return ancho, alto, alfa
    return None


def _firmar_webp(ruta: str):
    """Mete el nombre del paquete y autor (@y.o.s) en el WebP. Si algo sale
    mal deja el sticker tal cual, nunca lo rompe."""
    try:
        with open(ruta, "rb") as f:
            d = f.read()
        if d[:4] != b"RIFF" or d[8:12] != b"WEBP":
            return
        trozos, pos = [], 12
        while pos + 8 <= len(d):
            cc = d[pos:pos + 4]
            ln = int.from_bytes(d[pos + 4:pos + 8], "little")
            trozos.append((cc, d[pos + 8:pos + 8 + ln]))
            pos += 8 + ln + (ln & 1)
        trozos = [(c, x) for c, x in trozos if c != b"EXIF"]
        if trozos and trozos[0][0] == b"VP8X":
            v = bytearray(trozos[0][1])
            v[0] |= 0x08  # bandera EXIF
            trozos[0] = (b"VP8X", bytes(v))
        else:
            dim = _dim_webp(trozos)
            if dim is None:
                return
            ancho, alto, alfa = dim
            vp8x = (
                bytes([0x08 | (0x10 if alfa else 0), 0, 0, 0])
                + (ancho - 1).to_bytes(3, "little")
                + (alto - 1).to_bytes(3, "little")
            )
            trozos.insert(0, (b"VP8X", vp8x))
        trozos.append((b"EXIF", _exif_sticker()))
        cuerpo = b"WEBP" + b"".join(
            c + len(x).to_bytes(4, "little") + x + (b"\x00" if len(x) & 1 else b"")
            for c, x in trozos
        )
        with open(ruta, "wb") as f:
            f.write(b"RIFF" + len(cuerpo).to_bytes(4, "little") + cuerpo)
    except Exception as e:
        print("No pude firmar el sticker:", repr(e))


# Fluidez: por debajo de FPS_MINIMO cuadros por segundo el sticker se ve trabado.
# Para que quepa en el peso maximo primero se baja la calidad y el tamano interno
# y, si aun asi no cabe, se ACORTA el video; solo si ni acortandolo hasta
# MIN_SEG_RECORTE cabe, se baja de FPS_MINIMO como ultimo recurso.
# FPS_MINIMO=8 permite clips mas largos aunque se vean menos fluidos (maximo util: 15).
FPS_MINIMO = int(os.environ.get("FPS_MINIMO", "12"))
MIN_SEG_ABSOLUTO = 2.0  # nunca se acorta por debajo de esto

# (calidad, fps, lado interno): de mejor a mas liviano (cada escalon pesa menos que el anterior).
_ESC_TOTAL = [
    (60, 15, 512), (45, 15, 512), (35, 15, 448), (28, 15, 384),
    (22, 12, 384), (18, 12, 320), (14, 12, 288),
    (14, 10, 288), (14, 8, 256), (12, 6, 256),
    # escalones "alargar": sirven para que quepan videos largos ENTEROS (se ven menos fluidos y
    # mas chicos, pero el sticker dura mas). Solo se usan si los de arriba no alcanzan.
    (10, 5, 224), (10, 4, 192), (8, 3, 160), (8, 2, 128),
]
# 1 = antes de acortar un video, se baja fluidez/tamano/calidad hasta el minimo (dura mas)
PRIORIDAD_DURACION = os.environ.get("PRIORIDAD_DURACION", "1") == "1"
# Escalones que respetan FPS_MINIMO (siempre queda al menos uno)
_N_PREFERIDOS = max(1, sum(1 for _, f, _ in _ESC_TOTAL if f >= FPS_MINIMO))


def _codificar_webp(entrada: str, salida: str, dur: float, k: int, inicio: float = 0.0,
                    formato: str = "") -> int:
    """Codifica `dur` segundos del video con el escalon k. Devuelve el peso en bytes.
    compression_level 2 es ~2 veces mas rapido que 3-4 y pesa solo ~4% mas."""
    calidad, fps, lado = _ESC_TOTAL[k]
    args = []
    if inicio > 0:
        args += ["-ss", f"{inicio:.2f}"]
    args += [
        "-t", f"{dur:g}", "-i", entrada, "-vf", _filtro(fps, lado, formato), "-an",
        "-c:v", "libwebp", "-q:v", str(calidad),
        "-compression_level", "2", "-loop", "0", salida,
    ]
    _ffmpeg(args)
    return os.path.getsize(salida)


def video_a_sticker(entrada: str, salida: str, seg=MAX_SEG, limite=MAX_ANIMADO,
                    formato: str = "") -> float:
    """Video -> WebP animado 512x512, sin audio, <= limite bytes. Devuelve los
    segundos que quedaron.
    Para no codificar el video completo varias veces, primero se MIDE el peso de
    una muestra de 1 s en unos pocos escalones (biseccion) y se elige el mejor
    que cabe; luego se codifica el video completo una sola vez (casi siempre)."""
    real = _duracion(entrada)
    dur = min(seg, real) if real else float(seg)
    objetivo = limite - 2048  # margen para la firma
    n, n_pref = len(_ESC_TOTAL), _N_PREFERIDOS
    muestra = salida + ".muestra.webp"
    medidas = {}

    def bps(k):  # bytes por segundo en el escalon k (muestra tomada de la mitad)
        if k not in medidas:
            largo = min(1.0, dur)
            ini = max(0.0, (dur - largo) / 2) if real else 0.0
            medidas[k] = max(1.0, _codificar_webp(entrada, muestra, largo, k, ini, formato) / largo)
        return medidas[k]

    try:
        if dur <= 4.0:  # clip corto: codificar completo es barato
            k = 0
            while True:
                peso = _codificar_webp(entrada, salida, dur, k, formato=formato)
                if peso <= objetivo:
                    _firmar_webp(salida)
                    return dur
                if k == n - 1:
                    raise RuntimeError("El video es muy pesado para un sticker")
                # cada escalon pesa ~20% menos que el anterior: se saltan los que no alcanzan
                k = min(n - 1, k + max(1, math.ceil(math.log(peso / objetivo) / math.log(1 / 0.8))))

        # La muestra sobreestima el peso real entre 3% y 15% (el primer cuadro pesa mas):
        # se corrige con 0.94. Si aun asi se pasa, el bucle de abajo lo ajusta.
        corr = 0.94
        k = None
        if bps(0) * dur * corr <= objetivo:
            k = 0
        else:
            lo, hi = 1, n  # primer escalon que cabe completo (n = ninguno)
            while lo < hi:
                mid = (lo + hi) // 2
                if bps(mid) * dur * corr <= objetivo:
                    hi = mid
                else:
                    lo = mid + 1
            k = lo if lo < n else None
        if (k is None or k >= n_pref) and PRIORIDAD_DURACION:
            if k is None:  # ni con el escalon mas liviano cabe entero: acortar lo minimo
                k, dur = n - 1, round(objetivo / (bps(n - 1) * corr), 1)
                if dur < MIN_SEG_ABSOLUTO:
                    raise RuntimeError("El video es muy pesado para un sticker")
        elif k is None or k >= n_pref:
            # No cabe completo respetando FPS_MINIMO: mejor acortar que verse trabado
            d_pref = objetivo / (bps(n_pref - 1) * corr)
            if d_pref >= MIN_SEG_RECORTE:
                k, dur = n_pref - 1, round(min(dur, d_pref), 1)
            elif k is None:  # ni con el escalon mas liviano: acortar lo necesario
                k, dur = n - 1, round(objetivo / (bps(n - 1) * corr), 1)
                if dur < MIN_SEG_ABSOLUTO:
                    raise RuntimeError("El video es muy pesado para un sticker")

        for _ in range(8):
            peso = _codificar_webp(entrada, salida, dur, k, formato=formato)
            if peso <= objetivo:
                _firmar_webp(salida)
                return dur
            # la estimacion se quedo corta: acortar un poco o bajar un escalon
            ajuste = round(dur * objetivo / peso * 0.95, 1)
            if k == n_pref - 1 and dur > MIN_SEG_RECORTE and not PRIORIDAD_DURACION:
                dur = max(float(MIN_SEG_RECORTE), ajuste)
            elif k < n - 1:
                k += 1
            elif dur > MIN_SEG_ABSOLUTO:
                dur = max(MIN_SEG_ABSOLUTO, ajuste)
            else:
                break
        raise RuntimeError("El video es muy pesado para un sticker")
    finally:
        try:
            os.remove(muestra)
        except OSError:
            pass


def foto_a_sticker(entrada: str, salida: str, formato: str = ""):
    """Imagen -> WebP estatico 512x512, <= 100 KB."""
    for calidad in (80, 60, 40, 25):
        _ffmpeg([
            "-i", entrada, "-vf", _filtro(formato=formato), "-frames:v", "1",
            "-c:v", "libwebp", "-q:v", str(calidad),
            "-compression_level", "2", salida,
        ])
        if os.path.getsize(salida) <= MAX_ESTATICO - 2048:
            _firmar_webp(salida)
            return
    raise RuntimeError("La imagen es muy pesada para un sticker")


def extraer_audio(entrada: str, salida: str, seg=MAX_SEG) -> bool:
    """Saca el audio del video (hasta `seg` s). False si no tiene audio."""
    try:
        _ffmpeg([
            "-t", f"{seg:g}", "-i", entrada, "-vn",
            "-c:a", "libopus", "-b:a", "64k", salida,
        ])
        return os.path.exists(salida) and os.path.getsize(salida) > 0
    except subprocess.CalledProcessError:
        return False


# ---------- sticker con sonido ----------

def audio_para_sticker(entrada: str, salida: str, seg=MAX_SEG_SONIDO) -> bool:
    """Audio opus para sticker con sonido. Las opciones de opus son
    obligatorias: sin ellas el sticker se ve pero el sonido no suena."""
    try:
        _ffmpeg([
            "-t", f"{seg:g}", "-i", entrada, "-vn",
            "-c:a", "libopus", "-b:a", "64k" if seg <= 15 else "32k",
            "-vbr", "on", "-compression_level", "10",
            "-frame_duration", "20", "-avoid_negative_ts", "make_zero",
            salida,
        ])
        return os.path.exists(salida) and os.path.getsize(salida) > 0
    except subprocess.CalledProcessError:
        return False


def onda_y_duracion(audio: str):
    """Devuelve (onda de 64 valores 0-100 en bytes, duracion en segundos)."""
    pcm = subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", audio, "-vn",
         "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
        check=True, capture_output=True,
    ).stdout
    muestras = array("h")
    muestras.frombytes(pcm[: len(pcm) // 2 * 2])
    n = len(muestras)
    segundos = max(1, round(n / 8000))
    if n < 64:
        return bytes([10] * 64), segundos
    paso = n // 64
    picos = []
    for i in range(64):
        tramo = muestras[i * paso:(i + 1) * paso]
        picos.append(sum(abs(x) for x in tramo) / len(tramo))
    mayor = max(picos) or 1
    onda = bytes(max(1, min(100, int(p / mayor * 100))) for p in picos)
    return onda, segundos


def _varint(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def _campo(numero: int, datos: bytes) -> bytes:
    """Campo protobuf de tipo 'length-delimited' armado a mano."""
    return _varint((numero << 3) | 2) + _varint(len(datos)) + datos


def preparar_sticker_sonido(entrada: str, tmp: str, formato: str = ""):
    """Crea el WebP animado y el audio A LA VEZ. Devuelve (webp, audio).
    Lanza excepcion si el video no tiene sonido o es muy pesado."""
    audio = os.path.join(tmp, "sticker_audio.ogg")
    webp = os.path.join(tmp, "sticker_sonido.webp")
    with ThreadPoolExecutor(max_workers=2) as ex:
        f_audio = ex.submit(audio_para_sticker, entrada, audio)
        f_webp = ex.submit(video_a_sticker, entrada, webp, MAX_SEG_SONIDO, MAX_SONIDO_STICKER, formato)
        if not f_audio.result():
            raise RuntimeError("el video no tiene sonido")
        dur = f_webp.result()
    # si el video se acorto para caber en el peso maximo, el audio se corta igual
    if dur < min(MAX_SEG_SONIDO, _duracion(entrada)) - 0.2:
        audio2 = os.path.join(tmp, "sticker_audio2.ogg")
        if audio_para_sticker(entrada, audio2, dur):
            os.replace(audio2, audio)
    return webp, audio, dur


def enviar_sticker_sonido_archivos(cli, chat, webp: str, audio: str, quoted=None):
    """Manda un sticker con sonido a partir de un .webp y un .ogg ya hechos."""
    with ThreadPoolExecutor(max_workers=3) as ex:
        f_onda = ex.submit(onda_y_duracion, audio)

        def _subir_sticker():
            with open(webp, "rb") as f:
                return cli.build_sticker_message(f.read(), quoted=quoted, passthrough=True)

        def _subir_audio():
            with open(audio, "rb") as f:
                return cli.build_audio_message(f.read(), ptt=True)

        g_st = ex.submit(_subir_sticker)
        g_au = ex.submit(_subir_audio)
        msg_st, msg_au = g_st.result(), g_au.result()
        onda, segundos = f_onda.result()
    if isinstance(msg_st, tuple):
        msg_st = msg_st[0]
    if isinstance(msg_au, tuple):
        msg_au = msg_au[0]

    au = msg_au.audioMessage
    au.mimetype = "audio/ogg; codecs=opus"
    au.seconds = segundos
    au.waveform = onda
    for campo in ("PTT", "ptt"):
        if campo in au.DESCRIPTOR.fields_by_name:
            setattr(au, campo, True)

    # Message{ 134: FutureProofMessage{ 1: Message{ 26: StickerMessage{ ..., 26: AudioMessage } } } }
    sticker_raw = msg_st.stickerMessage.SerializeToString() + _campo(
        26, au.SerializeToString()
    )
    Msg = type(msg_st)
    base = Msg()
    base.messageContextInfo.messageSecret = os.urandom(32)
    crudo = base.SerializeToString() + _campo(134, _campo(1, _campo(26, sticker_raw)))
    print(f"[SV] enviando: webp={os.path.getsize(webp)}B audio={os.path.getsize(audio)}B {segundos}s")
    resp = cli.send_message(chat, Msg.FromString(crudo))
    print("[SV] enviado:", resp)
    return resp


def enviar_sticker_con_sonido(cli, chat, entrada: str, tmp: str, quoted, formato: str = ""):
    """Video -> sticker animado + audio, enviado como UN solo sticker con sonido.
    Devuelve (webp, audio, segundos) para poder guardarlos. Lanza excepcion si
    algo falla (el llamador cae al modo anterior)."""
    webp, audio, dur = preparar_sticker_sonido(entrada, tmp, formato)
    enviar_sticker_sonido_archivos(cli, chat, webp, audio, quoted)
    return webp, audio, dur



# ---------- utilidades de mensajes ----------

def obtener_texto(msg) -> str:
    return (
        msg.conversation
        or msg.extendedTextMessage.text
        or msg.videoMessage.caption
        or msg.imageMessage.caption
        or msg.documentMessage.caption
        or ""
    ).strip()


def buscar_media(msg):
    """Devuelve (mensaje_con_media, tipo) mirando el propio mensaje o el citado."""
    if msg.HasField("videoMessage"):
        return msg, "video"
    if msg.HasField("imageMessage"):
        return msg, "imagen"
    citado = msg.extendedTextMessage.contextInfo.quotedMessage
    if citado.HasField("videoMessage"):
        return citado, "video"
    if citado.HasField("imageMessage"):
        return citado, "imagen"
    return None, None



# ---------- utilidades generales ----------

def _jid_str(j) -> str:
    return f"{getattr(j, 'User', '')}@{getattr(j, 'Server', '')}"


def _nombre_seguro(t: str) -> str:
    return re.sub(r"[^\w\- ]+", "", t or "").strip()[:60] or "audio"


def _url_publica_https(u: str) -> bool:
    """Solo https y que el host NO apunte a una IP privada/local."""
    try:
        p = urllib.parse.urlparse(u)
        if p.scheme != "https" or not p.hostname:
            return False
        ip = ipaddress.ip_address(socket.gethostbyname(p.hostname))
        return not (ip.is_private or ip.is_loopback or ip.is_reserved
                    or ip.is_link_local or ip.is_multicast)
    except Exception:
        return False


def _http(url, datos=None, cabeceras=None, timeout=25, reintentos=2) -> bytes:
    """GET (o POST si hay `datos`) con reintentos. Devuelve los bytes."""
    ultimo = None
    for intento in range(reintentos):
        req = urllib.request.Request(
            url, data=datos, headers=cabeceras or {},
            method="POST" if datos is not None else "GET",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            cuerpo = ""
            try:
                cuerpo = e.read()[:300].decode("utf-8", "replace")
            except Exception:
                pass
            ultimo = RuntimeError(f"HTTP {e.code}: {cuerpo}")
            if e.code < 500 and e.code != 429:
                break  # error del cliente: reintentar no sirve
        except Exception as e:
            ultimo = e
        time.sleep(0.4)
    raise ultimo or RuntimeError("fallo la peticion")


def _descargar_url(url: str, destino: str, max_bytes: int = DESCARGA_MAX_BYTES, cabeceras=None) -> int:
    """Descarga `url` a `destino` en streaming. Devuelve los bytes."""
    if not _url_publica_https(url):
        raise RuntimeError("URL de descarga no valida")
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(cabeceras or {})})
    total = 0
    with urllib.request.urlopen(req, timeout=30) as r, open(destino, "wb") as f:
        while True:
            trozo = r.read(1024 * 1024)
            if not trozo:
                break
            total += len(trozo)
            if total > max_bytes:
                raise RuntimeError("el archivo es demasiado pesado")
            f.write(trozo)
    if total == 0:
        raise RuntimeError("descarga vacia")
    return total


def _codec_video(ruta: str) -> str:
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=codec_name", "-of", "csv=p=0", ruta],
            capture_output=True, text=True, check=True,
        )
        return r.stdout.strip().split("\n")[0].lower()
    except Exception:
        return ""


def _video_compatible(origen: str, tmp: str) -> str:
    """WhatsApp reproduce bien H.264/AAC en mp4; si no, lo convierte."""
    if origen.lower().endswith(".mp4") and _codec_video(origen) in ("", "h264"):
        return origen
    salida = os.path.join(tmp, "wa.mp4")
    _ffmpeg([
        "-i", origen, "-c:v", "libx264", "-preset", "ultrafast", "-crf", "28",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", salida,
    ])
    return salida


def _enviar_video(cli, chat, message, ruta: str, titulo: str, tmp: str):
    """Manda el video (o como documento si pesa mucho)."""
    video = _video_compatible(ruta, tmp)
    if os.path.getsize(video) <= VIDEO_MAX_ENVIO:
        cli.send_video(chat, video, caption=titulo, quoted=message)
    else:
        cli.send_document(
            chat, video, caption=titulo,
            filename=_nombre_seguro(titulo) + ".mp4", quoted=message,
        )


def _enviar_mp3(cli, chat, message, fuente: str, titulo: str, tmp: str) -> bool:
    """Convierte `fuente` (audio o video) a mp3 y lo manda. False si no tiene audio."""
    mp3 = os.path.join(tmp, _nombre_seguro(titulo) + ".mp3")
    try:
        _ffmpeg(["-i", fuente, "-vn", "-c:a", "libmp3lame", "-b:a", "128k", mp3])
    except subprocess.CalledProcessError:
        return False
    if not os.path.exists(mp3) or os.path.getsize(mp3) == 0:
        return False
    cli.send_audio(chat, mp3, ptt=False, quoted=message)
    return True


# ---------- limite: MAX_POR_PERSONA trabajos por persona + cola global ----------

_OCUPADOS = {}  # usuario -> {id_del_trabajo: (descripcion, inicio)}
_SIG_TRABAJO = [0]
_OCUPADOS_LOCK = threading.Lock()
TRABAJOS_SEM = threading.Semaphore(MAX_SIMULTANEOS)
_COLA = {"activos": 0, "esperando": 0}
_COLA_LOCK = threading.Lock()


def _reservar(usuario: str, nombre: str):
    """(id, nombre) si reservo un lugar; (None, cuantos_tiene_en_curso) si ya esta
    en el maximo. El id sirve para liberar justo ese trabajo."""
    ahora = time.time()
    with _OCUPADOS_LOCK:
        activos = {
            i: t for i, t in _OCUPADOS.get(usuario, {}).items()
            if ahora - t[1] < TRABAJO_STALE  # un trabajo trabado no bloquea para siempre
        }
        if len(activos) >= MAX_POR_PERSONA:
            _OCUPADOS[usuario] = activos
            return None, len(activos)
        _SIG_TRABAJO[0] += 1
        tid = _SIG_TRABAJO[0]
        activos[tid] = (nombre, ahora)
        _OCUPADOS[usuario] = activos
        return tid, nombre


def _liberar(usuario: str, tid):
    with _OCUPADOS_LOCK:
        d = _OCUPADOS.get(usuario)
        if d is not None:
            d.pop(tid, None)
            if not d:
                _OCUPADOS.pop(usuario, None)


def _ejecutar(cli, chat, message, nombre: str, fn, *args) -> bool:
    """Corre fn(cli, chat, message, *args) en un hilo, respetando:
      - hasta MAX_POR_PERSONA trabajos a la vez por persona (el dueño del bot no tiene limite)
      - maximo MAX_SIMULTANEOS trabajos a la vez en todo el bot (el resto espera)
    Devuelve False si la persona ya tenia el maximo de trabajos en curso."""
    origen = message.Info.MessageSource
    usuario = _jid_str(origen.Sender)
    libre = bool(origen.IsFromMe)
    tid = None
    if not libre:
        tid, info = _reservar(usuario, nombre)
        if tid is None:
            cli.send_message(
                chat,
                f"Ya tienes {info} trabajos en curso (maximo {MAX_POR_PERSONA}). "
                "Espera a que termine alguno antes de pedir otro.",
                quoted=message,
            )
            return False

    def correr():
        esperando = False
        try:
            if not TRABAJOS_SEM.acquire(blocking=False):
                with _COLA_LOCK:
                    _COLA["esperando"] += 1
                    pos = _COLA["esperando"]
                esperando = True
                try:
                    cli.send_message(
                        chat, f"En cola (posicion {pos}). Empiezo apenas haya lugar.",
                        quoted=message,
                    )
                except Exception:
                    pass
                TRABAJOS_SEM.acquire()
                with _COLA_LOCK:
                    _COLA["esperando"] -= 1
                esperando = False
            with _COLA_LOCK:
                _COLA["activos"] += 1
            try:
                fn(cli, chat, message, *args)
            finally:
                with _COLA_LOCK:
                    _COLA["activos"] -= 1
                TRABAJOS_SEM.release()
        except Exception:
            print(f"ERROR en trabajo '{nombre}':")
            traceback.print_exc()
        finally:
            if esperando:
                with _COLA_LOCK:
                    _COLA["esperando"] -= 1
            if tid is not None:
                _liberar(usuario, tid)

    threading.Thread(target=correr, daemon=True).start()
    return True


# ---------- TikTok (API de tiktokvideodl.com) ----------

_RE_TT = re.compile(r"^https?://(?:[\w-]+\.)?tiktok\.com/\S+$", re.I)


def _tiktok_info(url: str) -> dict:
    """GET /api/lookup?url=<enlace> -> {"ok":true, "caption":..., "items":[
    {"type":"video","download":"/api/download?..."}, {"type":"audio",...}]}."""
    raw = _http(
        TT_ORIGEN + "/api/lookup?url=" + urllib.parse.quote(url.strip(), safe=""),
        cabeceras={
            "Accept": "application/json",
            "Referer": TT_ORIGEN + "/",
            "User-Agent": UA,
        },
        timeout=40,
    )
    try:
        j = json.loads(raw)
    except ValueError:
        raise RuntimeError("tiktokvideodl no devolvio JSON: " + raw[:200].decode("utf-8", "replace"))
    if not isinstance(j, dict) or not j.get("ok"):
        motivo = (j.get("error") or j.get("message")) if isinstance(j, dict) else j
        raise RuntimeError("tiktokvideodl: " + str(motivo or "respuesta sin ok")[:200])

    enlaces = {}  # tipo -> primer enlace de descarga de ese tipo
    for item in j.get("items") or []:
        if isinstance(item, dict) and item.get("download"):
            # vienen relativos ("/api/download?..."): se completan con el dominio
            enlaces.setdefault(item.get("type"), urllib.parse.urljoin(TT_ORIGEN + "/", str(item["download"])))
    video = enlaces.get("video", "")
    audio = enlaces.get("audio", "")
    if not video and not audio:
        raise RuntimeError("tiktokvideodl sin enlaces (puede ser una publicacion de fotos)")

    # la respuesta no trae el autor aparte: se saca del enlace resuelto (.../@autor/video/...)
    m = re.search(r"/@([\w.-]+)/", urllib.parse.unquote(video or audio))
    return {
        "titulo": str(j.get("caption") or "").strip() or "TikTok",
        "autor": m.group(1) if m else "",
        "video": video,
        "audio": audio,
        "referer": TT_ORIGEN + "/",
    }


def _buscar_deno() -> str:
    """Ruta de Deno (yt-dlp lo necesita para YouTube). Sirve el del sistema o el
    del paquete 'deno' de pip, aunque se haya instalado con --prefix .local."""
    ruta = shutil.which("deno")
    if ruta:
        return ruta
    try:
        import deno
    except ImportError:
        return ""
    try:
        return deno.find_deno_bin()
    except Exception:
        pass
    carpeta = os.path.dirname(os.path.abspath(deno.__file__))
    for _ in range(5):  # sube desde site-packages hasta la carpeta que tiene bin/deno
        carpeta = os.path.dirname(carpeta)
        candidato = os.path.join(carpeta, "bin", "deno")
        if os.path.isfile(candidato):
            return candidato
    return ""


def _ytdlp_base() -> list:
    cmd = [sys.executable, "-m", "yt_dlp", "--ignore-config"]
    deno = _buscar_deno()
    if deno:
        cmd += ["--js-runtimes", "deno:" + deno]
    return cmd


def _error_ytdlp(stderr: str) -> str:
    """La linea 'ERROR:' (ahi esta la causa), sin el texto generico del final."""
    lineas = [x.strip() for x in (stderr or "").splitlines() if x.strip()]
    errores = [x for x in lineas if x.startswith("ERROR:")]
    texto = (errores[-1] if errores else (lineas[-1] if lineas else "yt-dlp fallo"))
    return texto.split("; please report this issue")[0][:300]


def revisar_herramientas():
    """Al arrancar, deja en consola que hay instalado (ayuda a ver por que falla)."""
    try:
        r = subprocess.run(_ytdlp_base() + ["--version"], capture_output=True, text=True, timeout=60)
        version = r.stdout.strip() if r.returncode == 0 else "NO FUNCIONA"
    except Exception as e:
        version = f"NO FUNCIONA ({e})"
    print("yt-dlp:", version)
    print("Deno (YouTube):", _buscar_deno() or "NO ENCONTRADO -> agrega 'deno' a requirements.txt")
    print("ffmpeg:", shutil.which("ffmpeg") or "NO ENCONTRADO")
    print("Cookies de YouTube:", _yt_cookies_ruta() or "no hay (si YouTube pide iniciar sesion, pon cookies.txt junto a app.py)", flush=True)


# --- YouTube: "Sign in to confirm you're not a bot" ---
# YouTube bloquea muchas IP de hosting. Lo que ayuda, de mas a menos efectivo:
#   1) cookies.txt (exportado de un navegador con sesion de YouTube) junto a app.py,
#      o la ruta en la variable YT_COOKIES. Es lo unico que funciona siempre.
#   2) YT_PROXY=http://usuario:clave@host:puerto (proxy residencial).
#   3) Sin nada: el bot prueba varios "clientes" de YouTube uno tras otro
#      (android_vr, tv, ...), que a veces no piden iniciar sesion.
YT_COOKIES = os.environ.get("YT_COOKIES", "")
YT_PROXY = os.environ.get("YT_PROXY", "")
_YT_CLIENTES = [None, "android_vr", "tv", "tv_simply", "web_embedded", "mweb", "web_safari"]


def _yt_cookies_ruta() -> str:
    for c in (YT_COOKIES, "cookies.txt", "youtube_cookies.txt", "cookies_youtube.txt"):
        if c and os.path.isfile(c):
            return os.path.abspath(c)
    return ""


def _es_url_youtube(url: str) -> bool:
    try:
        host = urllib.parse.urlparse(url).netloc.lower()
    except ValueError:
        return False
    return host == "youtu.be" or host == "youtube.com" or host.endswith(".youtube.com")


def _yt_hay_que_reintentar(stderr: str) -> bool:
    """Errores que pueden pasar con otro cliente de YouTube (no los de video privado o borrado)."""
    t = (stderr or "").lower()
    return any(x in t for x in (
        "sign in to confirm", "not a bot", "requested format is not available",
        "no video formats", "po token", "http error 403", "player response",
    ))


def _ytdlp(url: str, tmp: str, extra=()):
    """Descarga con yt-dlp dentro de `tmp`. Devuelve (ruta, titulo, autor)."""
    es_yt = _es_url_youtube(url)
    cookies = ""
    if es_yt:
        origen_cookies = _yt_cookies_ruta()
        if origen_cookies:  # copia: yt-dlp reescribe el archivo y asi no se toca el original
            cookies = os.path.join(tmp, "cookies_yt.txt")
            shutil.copyfile(origen_cookies, cookies)
    clientes = _YT_CLIENTES if es_yt else [None]

    r = None
    for cliente in clientes:
        extra_yt = []
        if es_yt:
            if cookies:
                extra_yt += ["--cookies", cookies]
            if YT_PROXY:
                extra_yt += ["--proxy", YT_PROXY]
            if cliente:
                extra_yt += ["--extractor-args", f"youtube:player_client={cliente}"]
        cmd = _ytdlp_base() + [
            "--no-playlist",
            "--no-simulate", "--print-json", "--no-progress",
            "--max-filesize", str(DESCARGA_MAX_BYTES),
            *extra_yt, *extra,
            "-o", os.path.join(tmp, "ytdlp.%(ext)s"), "--", url,
        ]
        r = subprocess.run(
            cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=DESCARGA_TIMEOUT,
        )
        if r.returncode == 0:
            break
        print(f"yt-dlp (error completo, cliente={cliente or 'normal'}):\n" + r.stderr.strip()[-1500:], flush=True)
        if not (es_yt and _yt_hay_que_reintentar(r.stderr)):
            break
        for n in os.listdir(tmp):  # restos de un intento fallido
            if n.startswith("ytdlp."):
                try:
                    os.remove(os.path.join(tmp, n))
                except OSError:
                    pass
    if r.returncode != 0:
        if es_yt and ("sign in" in r.stderr.lower() or "not a bot" in r.stderr.lower()):
            raise RuntimeError(
                "YouTube bloqueo al servidor (pide iniciar sesion). "
                + ("Las cookies.txt que hay ya no sirven: exporta unas nuevas. " if cookies else
                   "El dueno del bot debe poner un archivo cookies.txt de YouTube junto a app.py. ")
                + "Mientras tanto prueba con otro enlace o con /tiktok."
            )
        raise RuntimeError(_error_ytdlp(r.stderr))
    # se ignoran las descargas a medias (.part) y las pistas sueltas sin unir (.f123.)
    archivos = [
        n for n in os.listdir(tmp)
        if n.startswith("ytdlp.") and not n.endswith((".part", ".ytdl"))
        and not re.match(r"ytdlp\.f[\w-]+\.", n)
    ]
    if not archivos:
        raise RuntimeError(
            "no se guardo ningun archivo (muy pesado, muy largo, en vivo o sin video)"
        )
    j = json.loads(r.stdout.strip().splitlines()[-1])
    return (
        os.path.join(tmp, archivos[0]),
        str(j.get("title") or j.get("description") or "Video").strip() or "Video",
        str(j.get("uploader") or ""),
    )


TIKWM_ORIGEN = "https://www.tikwm.com"
_TIKWM_LOCK = threading.Lock()
_TIKWM_ULTIMO = [0.0]  # la API gratuita admite alrededor de 1 peticion por segundo


def _tikwm_info(url: str) -> dict:
    """POST url=<enlace> -> {"code":0,"data":{play, music, title, author}}."""
    with _TIKWM_LOCK:
        turno = max(time.time(), _TIKWM_ULTIMO[0] + 1.2)
        _TIKWM_ULTIMO[0] = turno
    time.sleep(max(0.0, turno - time.time()))
    raw = _http(
        TIKWM_ORIGEN + "/api/",
        urllib.parse.urlencode({"url": url.strip(), "hd": 1}).encode("utf-8"),
        {
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
            "User-Agent": "WhatsAppStickerBot/1.0",
        },
        timeout=30,
    )
    try:
        j = json.loads(raw)
    except ValueError:
        raise RuntimeError("no devolvio JSON")
    d = j.get("data") if isinstance(j, dict) else None
    if not isinstance(j, dict) or j.get("code") != 0 or not isinstance(d, dict):
        raise RuntimeError(str(j.get("msg") if isinstance(j, dict) else j)[:150])
    if d.get("images"):
        raise RuntimeError("es una publicacion de fotos (no soportada)")

    def completo(u):
        return urllib.parse.urljoin(TIKWM_ORIGEN + "/", str(u)) if u else ""

    video, audio = completo(d.get("play") or d.get("hdplay")), completo(d.get("music"))
    if not video and not audio:
        raise RuntimeError("sin enlaces")
    autor = d.get("author") if isinstance(d.get("author"), dict) else {}
    return {
        "titulo": str(d.get("title") or "").strip() or "TikTok",
        "autor": str(autor.get("unique_id") or ""),
        "video": video,
        "audio": audio,
        "referer": TIKWM_ORIGEN + "/",
    }


def _tt_ytdlp(url: str, tmp: str):
    return _ytdlp(url, tmp, ("-S", "vcodec:h264"))


def _tt_obtener(url: str, tmp: str, solo_audio: bool = False):
    """Prueba TikWM, despues tiktokvideodl y al final yt-dlp.
    Devuelve (ruta, titulo, autor)."""
    errores = []
    for nombre, consultar in (("TikWM", _tikwm_info), ("tiktokvideodl", _tiktok_info)):
        try:
            info = consultar(url)
            enlace = (info["audio"] or info["video"]) if solo_audio else info["video"]
            if not enlace:
                raise RuntimeError("no hay enlace de video")
            ruta = os.path.join(tmp, "tiktok.mp4")
            _descargar_url(enlace, ruta, cabeceras={"Referer": info["referer"]})
            print("TikTok descargado con", nombre, flush=True)
            return ruta, info["titulo"], info["autor"]
        except Exception as e:
            errores.append(f"{nombre}: {str(e)[:120]}")
            print("TikTok", nombre, "fallo ->", repr(e)[:400], flush=True)
    try:
        return _tt_ytdlp(url, tmp)
    except Exception as e:
        errores.append(f"yt-dlp: {str(e)[:200]}")
        raise RuntimeError("\n".join(errores))


_TT_RECIENTES = {}  # (usuario, url, solo_audio) -> momento
_TT_LOCK = threading.Lock()


def _tt_norm(url: str) -> str:
    p = urllib.parse.urlparse(url.strip())
    if "tiktok.com" in p.netloc.lower():
        return (p.netloc.lower() + p.path.rstrip("/")).lower()
    # los IDs distinguen mayusculas y en YouTube/Facebook van en la consulta
    return p.netloc.lower() + p.path.rstrip("/") + "?" + p.query


def _tt_repetido(usuario: str, url: str, solo_audio: bool) -> bool:
    if not DUPLICADO_SEG:
        return False
    ahora = time.time()
    with _TT_LOCK:
        for k in [k for k, t in _TT_RECIENTES.items() if ahora - t > DUPLICADO_SEG]:
            del _TT_RECIENTES[k]
        return (usuario, _tt_norm(url), solo_audio) in _TT_RECIENTES


def _tt_marcar(usuario: str, url: str, solo_audio: bool):
    with _TT_LOCK:
        _TT_RECIENTES[(usuario, _tt_norm(url), solo_audio)] = time.time()


def _tt_descargar(cli, chat, message, url, solo_audio):
    """Baja y manda el TikTok DIRECTO (sin mensaje de 'descargando')."""
    if _tt_bajar(cli, chat, message, url, solo_audio):
        _tt_marcar(_jid_str(message.Info.MessageSource.Sender), url, solo_audio)


def _tt_bajar(cli, chat, message, url, solo_audio) -> bool:
    """True si lo mando bien."""
    paso = "descargar"
    try:
        with tempfile.TemporaryDirectory() as tmp:
            ruta, titulo, autor = _tt_obtener(url, tmp, solo_audio)
            titulo = titulo[:200]
            paso = "convertir o enviar"
            if solo_audio:
                if not _enviar_mp3(cli, chat, message, ruta, titulo, tmp):
                    cli.send_message(chat, "No pude sacar el audio de ese TikTok.", quoted=message)
                    return False
                return True
            pie = f"{titulo}\n@{autor}" if autor else titulo
            _enviar_video(cli, chat, message, ruta, pie, tmp)
            return True
    except Exception as e:
        print(f"Error TikTok al {paso}:", repr(e)[:600])
        traceback.print_exc()
        cli.send_message(
            chat,
            f"No pude bajar ese TikTok.\nFallo al {paso}: {str(e)[:600]}",
            quoted=message,
        )
        return False


def _tt_sticker(cli, chat, message, url, cmd, formato=""):
    """/tiktok URL /SV|/SVN|/SVA: baja el TikTok y lo convierte en sticker."""
    usuario = _jid_str(message.Info.MessageSource.Sender)
    paso = "descargar"
    try:
        with tempfile.TemporaryDirectory() as tmp:
            entrada = _tt_obtener(url, tmp)[0]
            paso = "crear el sticker"
            with open(entrada, "rb") as f:
                huella = hashlib.sha1(f.read()).hexdigest() + (f"|{formato}" if formato else "")
            _sticker_desde_archivo(cli, chat, message, cmd, entrada, tmp, usuario, huella, formato)
        _tt_marcar(usuario, url, cmd + formato)
    except Exception as e:
        print(f"Error sticker de TikTok al {paso}:", repr(e)[:600])
        traceback.print_exc()
        cli.send_message(
            chat, f"No pude hacer el sticker de ese TikTok.\nFallo al {paso}: {str(e)[:300]}",
            quoted=message,
        )


# ---------- Facebook, YouTube e Instagram (yt-dlp) ----------

# comando -> (red, forzar solo audio)
CMDS_REDES = {
    "/fb": ("fb", False), "/facebook": ("fb", False),
    "/ig": ("ig", False), "/insta": ("ig", False), "/instagram": ("ig", False),
    "/yt": ("yt", False), "/youtube": ("yt", False), "/ytmp4": ("yt", False),
    "/ytmp3": ("yt", True),
}
REDES = {  # red -> (nombre, dominios permitidos)
    "fb": ("Facebook", ("facebook.com", "www.facebook.com", "m.facebook.com",
                        "web.facebook.com", "fb.watch", "www.fb.watch")),
    "ig": ("Instagram", ("instagram.com", "www.instagram.com")),
    "yt": ("YouTube", ("youtube.com", "www.youtube.com", "m.youtube.com",
                       "music.youtube.com", "youtu.be")),
}


def _url_de_red(url: str, red: str) -> bool:
    """Solo enlaces http(s) de los dominios de esa red (sin paginas de redireccion)."""
    try:
        p = urllib.parse.urlparse(url)
        return (
            p.scheme in ("http", "https")
            and p.netloc.lower() in REDES[red][1]
            and p.path.rstrip("/").lower() not in ("", "/l.php", "/redirect", "/attribution_link", "/flx/warn")
        )
    except ValueError:
        return False


def _red_descargar(cli, chat, message, url, red, solo_audio, clave):
    nombre = REDES[red][0]
    paso = "descargar"
    try:
        with tempfile.TemporaryDirectory() as tmp:
            # hasta 720p y de preferencia H.264, para que WhatsApp lo reproduzca sin convertir
            extra = ["--match-filters", f"!is_live & duration <=? {DURACION_MAX_DESCARGA}"]
            if solo_audio:
                extra += ["-f", "bestaudio/best"]
            else:
                extra += ["-S", "res:720,vcodec:h264,acodec:aac", "--merge-output-format", "mp4"]
            ruta, titulo, autor = _ytdlp(url, tmp, extra)
            titulo = titulo[:200]
            if os.path.getsize(ruta) > DESCARGA_MAX_BYTES:
                raise RuntimeError("el archivo es demasiado pesado")
            paso = "convertir o enviar"
            if solo_audio:
                if not _enviar_mp3(cli, chat, message, ruta, titulo, tmp):
                    cli.send_message(chat, "No pude sacar el audio.", quoted=message)
                    return
            else:
                _enviar_video(cli, chat, message, ruta, f"{titulo}\n{autor}".strip(), tmp)
        _tt_marcar(_jid_str(message.Info.MessageSource.Sender), url, clave)
    except Exception as e:
        print(f"Error {nombre} al {paso}:", repr(e)[:600])
        traceback.print_exc()
        cli.send_message(
            chat, f"No pude bajar de {nombre}.\nFallo al {paso}: {str(e)[:300]}",
            quoted=message,
        )


def _red_repetido(usuario: str, url: str, clave: str) -> bool:
    return _tt_repetido(usuario, url, clave)


def _cmd_red(cli, message, chat, usuario, libre, cmd, partes):
    red, solo_audio = CMDS_REDES[cmd]
    url = partes[1] if len(partes) > 1 else ""
    if not _url_de_red(url, red):
        cli.send_message(
            chat, f"Uso: {cmd} URL de {REDES[red][0]}  (agrega mp3 para solo el audio)",
            quoted=message,
        )
        return
    solo_audio = solo_audio or any(p.lower() in ("mp3", "audio") for p in partes[2:])
    clave = f"{red}-{'audio' if solo_audio else 'video'}"
    if not libre and _red_repetido(usuario, url, clave):
        cli.send_message(chat, "Ya pediste ese enlace hace poco. Espera unos minutos.", quoted=message)
        return
    print("Comando recibido:", cmd, url)
    _ejecutar(cli, chat, message, f"descarga de {REDES[red][0]}", _red_descargar,
              url, red, solo_audio, clave)


# ---------- extras: /yts (buscar en YouTube), /mp3 y /ping ----------

_INICIO = time.time()


def _yt_buscar(cli, chat, message, consulta: str):
    try:
        r = subprocess.run(
            _ytdlp_base() + ["--flat-playlist", "--dump-json", "--", "ytsearch5:" + consulta],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
        )
        if r.returncode != 0:
            raise RuntimeError(_error_ytdlp(r.stderr))
        lineas = []
        for fila in r.stdout.splitlines():
            j = json.loads(fila)
            seg = int(j.get("duration") or 0)
            dur = f" ({seg // 60}:{seg % 60:02d})" if seg else ""
            lineas.append(
                f"{len(lineas) + 1}. {str(j.get('title') or 'Sin titulo')[:100]}{dur}\n"
                f"https://youtu.be/{j.get('id')}"
            )
        texto = "\n\n".join(lineas)
        cli.send_message(
            chat,
            texto + "\n\nPara bajar: /yt URL  o  /ytmp3 URL" if texto else "No encontre resultados.",
            quoted=message,
        )
    except Exception as e:
        print("Error /yts:", repr(e)[:600])
        cli.send_message(chat, f"No pude buscar: {str(e)[:300]}", quoted=message)


def _media_para_mp3(msg):
    """El video o audio del mensaje, o del mensaje citado."""
    for m in (msg, msg.extendedTextMessage.contextInfo.quotedMessage):
        if m.HasField("videoMessage") or m.HasField("audioMessage"):
            return m
    return None


def _hacer_mp3(cli, chat, message, media):
    try:
        with tempfile.TemporaryDirectory() as tmp:
            datos = cli.download_any(media)
            if not datos or len(datos) > DESCARGA_MAX_BYTES:
                raise RuntimeError("archivo vacio o demasiado pesado")
            entrada = os.path.join(tmp, "entrada.bin")
            with open(entrada, "wb") as f:
                f.write(datos)
            if not _enviar_mp3(cli, chat, message, entrada, "audio", tmp):
                cli.send_message(chat, "Ese archivo no tiene audio.", quoted=message)
    except Exception as e:
        print("Error /mp3:", repr(e)[:600])
        traceback.print_exc()
        cli.send_message(chat, "No pude convertir ese archivo a mp3.", quoted=message)


def _tiempo_activo() -> str:
    s = int(time.time() - _INICIO)
    return f"{s // 86400}d {s % 86400 // 3600}h {s % 3600 // 60}m"


# ---------- /add: ponerle audio a un sticker, imagen, video o GIF ----------

ADD_ESPERA = 5 * 60  # segundos que el bot espera lo que falta
_ADD = {}  # (chat, usuario) -> {"audio": msg, "visual": (msg, tipo), "formato": str, "ts": t}
_ADD_LOCK = threading.Lock()


def _pieza(m):
    """'audio', 'sticker', 'imagen', 'video' o None."""
    if m.HasField("audioMessage"):
        return "audio"
    if m.HasField("stickerMessage"):
        return "sticker"
    if m.HasField("imageMessage"):
        return "imagen"
    if m.HasField("videoMessage"):  # los GIF de WhatsApp llegan como video
        return "video"
    if m.HasField("documentMessage"):
        mime = (m.documentMessage.mimetype or "").lower()
        if mime.startswith("audio/"):
            return "audio"
        if mime.startswith("video/"):
            return "video"
        if mime.startswith("image/"):
            return "imagen"  # incluye .gif mandado como documento
    return None


def _add_juntar(sesion: dict, mensajes) -> bool:
    """Guarda en la sesion el audio y/o la parte visual. True si agrego algo."""
    piezas = [(m, _pieza(m)) for m in mensajes]
    piezas = [(m, t) for m, t in piezas if t]
    # primero lo que no es video, para saber si un video debe servir de audio
    piezas.sort(key=lambda x: x[1] == "video")
    agrego = False
    for m, tipo in piezas:
        if tipo == "audio":
            sesion["audio"] = m
        elif tipo == "video" and sesion.get("visual") and not sesion.get("audio"):
            sesion["audio"] = m  # ya hay imagen: del video se usa el sonido
        else:
            sesion["visual"] = (m, tipo)
        agrego = True
    return agrego


def _add_avanzar(cli, chat, message, usuario, clave, sesion):
    """Si ya estan las dos partes crea el sticker; si no, pide lo que falta."""
    if sesion.get("audio") and sesion.get("visual"):
        msg_visual, tipo = sesion["visual"]
        if _ejecutar(cli, chat, message, "sticker con audio", _hacer_add,
                     sesion["audio"], msg_visual, tipo, sesion.get("formato", "")):
            with _ADD_LOCK:
                _ADD.pop(clave, None)
        return
    if sesion.get("audio"):
        texto = "Audio listo. Ahora envia el sticker, imagen, video o GIF."
    elif sesion.get("visual"):
        texto = "Imagen lista. Ahora envia el audio (o un video para usar su sonido)."
    else:
        texto = "Envia el audio y despues el sticker, imagen, video o GIF."
    cli.send_message(chat, texto + "\n(/cancelar para salir)", quoted=message)


def _cmd_add(cli, message, msg, chat, usuario, partes):
    formato, malo = _formato_de(partes[1:])
    if malo:
        cli.send_message(chat, f"Formato {malo} no valido. Mira /formatos.", quoted=message)
        return
    clave = (_jid_str(chat), usuario)
    ahora = time.time()
    with _ADD_LOCK:
        for k in [k for k, v in _ADD.items() if ahora - v["ts"] > ADD_ESPERA]:
            del _ADD[k]
        sesion = _ADD.setdefault(clave, {})
        sesion["ts"] = ahora
        if formato:
            sesion["formato"] = formato
        # el propio mensaje y el citado (asi sirve todo junto en un solo mensaje)
        _add_juntar(sesion, [msg, msg.extendedTextMessage.contextInfo.quotedMessage]
                    + [getattr(msg, c).contextInfo.quotedMessage
                       for c in ("imageMessage", "videoMessage", "documentMessage")
                       if msg.HasField(c)])
    _add_avanzar(cli, chat, message, usuario, clave, sesion)


def _add_recibir(cli, message, msg, texto) -> bool:
    """Toma el archivo que se estaba esperando despues de /add. True si lo uso."""
    if texto.startswith(("/", "!")) or _pieza(msg) is None:
        return False
    origen = message.Info.MessageSource
    chat = origen.Chat
    if _bot_apagado(_jid_str(chat)):
        return False
    usuario = _jid_str(origen.Sender)
    clave = (_jid_str(chat), usuario)
    with _ADD_LOCK:
        sesion = _ADD.get(clave)
        if sesion is None:
            return False
        if time.time() - sesion["ts"] > ADD_ESPERA:
            del _ADD[clave]
            return False
        if not origen.IsGroup and not _autorizado(usuario):
            return False
        sesion["ts"] = time.time()
        _add_juntar(sesion, [msg])
    _add_avanzar(cli, chat, message, usuario, clave, sesion)
    return True


def _webp_animado(datos: bytes) -> bool:
    return datos[:4] == b"RIFF" and datos[8:16] == b"WEBPVP8X" and bool(datos[20] & 0x02)


def _animar_webp(ruta: str):
    """Convierte un WebP fijo en animado repitiendo su cuadro 2 veces (se arma a
    mano porque ffmpeg une los cuadros iguales)."""
    with open(ruta, "rb") as f:
        d = f.read()
    trozos, pos = [], 12
    while pos + 8 <= len(d):
        ln = int.from_bytes(d[pos + 4:pos + 8], "little")
        trozos.append((d[pos:pos + 4], d[pos + 8:pos + 8 + ln]))
        pos += 8 + ln + (ln & 1)
    vp8x = next((x for c, x in trozos if c == b"VP8X"), None)
    if vp8x:
        ancho = int.from_bytes(vp8x[4:7], "little") + 1
        alto = int.from_bytes(vp8x[7:10], "little") + 1
    else:
        ancho, alto, _ = _dim_webp(trozos)

    def trozo(c, x):
        return c + len(x).to_bytes(4, "little") + x + (b"\x00" if len(x) & 1 else b"")

    def n24(n):
        return n.to_bytes(3, "little")

    imagen = b"".join(trozo(c, x) for c, x in trozos if c in (b"ALPH", b"VP8 ", b"VP8L"))
    # x, y, ancho, alto, duracion (ms) y bandera "sin mezclar"
    cuadro = n24(0) + n24(0) + n24(ancho - 1) + n24(alto - 1) + n24(500) + b"\x02" + imagen
    cuerpo = (
        b"WEBP"
        + trozo(b"VP8X", bytes([0x12, 0, 0, 0]) + n24(ancho - 1) + n24(alto - 1))  # animado + alfa
        + trozo(b"ANIM", bytes(6))  # fondo transparente, repetir siempre
        + trozo(b"ANMF", cuadro) * 2
    )
    with open(ruta, "wb") as f:
        f.write(b"RIFF" + len(cuerpo).to_bytes(4, "little") + cuerpo)


def _imagen_animada(entrada: str, salida: str, formato: str):
    """Imagen fija -> WebP animado (el sticker con sonido es animado)."""
    for calidad, lado in ((80, 512), (60, 512), (40, 512), (25, 384)):
        _ffmpeg([
            "-i", entrada, "-vf", _filtro(lado=lado, formato=formato), "-frames:v", "1",
            "-c:v", "libwebp", "-q:v", str(calidad), salida,
        ])
        _animar_webp(salida)
        if os.path.getsize(salida) <= MAX_SONIDO_STICKER - 2048:
            _firmar_webp(salida)
            return
    raise RuntimeError("la imagen es muy pesada para un sticker")


def _bajar_media(cli, m, ruta: str) -> bytes:
    datos = cli.download_any(m)
    if not datos or len(datos) > DESCARGA_MAX_BYTES:
        raise RuntimeError("archivo vacio o demasiado pesado")
    with open(ruta, "wb") as f:
        f.write(datos)
    return datos


def _hacer_add(cli, chat, message, msg_audio, msg_visual, tipo, formato):
    paso = "descargar"
    try:
        with tempfile.TemporaryDirectory() as tmp:
            fuente = os.path.join(tmp, "fuente_audio")
            entrada = os.path.join(tmp, "visual")
            _bajar_media(cli, msg_audio, fuente)
            datos = _bajar_media(cli, msg_visual, entrada)

            paso = "preparar el audio"
            audio = os.path.join(tmp, "audio.ogg")
            if not audio_para_sticker(fuente, audio, MAX_SEG_SONIDO):
                cli.send_message(chat, "Ese archivo no tiene sonido. Vuelve a usar /add.", quoted=message)
                return

            paso = "preparar el sticker"
            webp = os.path.join(tmp, "sticker.webp")
            aviso = ""
            if tipo == "sticker" and _webp_animado(datos):
                # ffmpeg no lee WebP animado: se usa tal cual
                if len(datos) > MAX_SONIDO_STICKER:
                    raise RuntimeError("ese sticker animado pesa demasiado")
                shutil.copyfile(entrada, webp)
                if formato:
                    aviso = "\nA un sticker ya animado no le puedo cambiar el formato."
            elif tipo == "video":
                video_a_sticker(entrada, webp, MAX_SEG_SONIDO, MAX_SONIDO_STICKER, formato)
            elif tipo == "imagen" and datos[:4] in (b"GIF8",):
                video_a_sticker(entrada, webp, MAX_SEG_SONIDO, MAX_SONIDO_STICKER, formato)
            else:  # imagen o sticker fijo
                _imagen_animada(entrada, webp, formato)

            paso = "enviar"
            usuario = _jid_str(message.Info.MessageSource.Sender)
            try:
                enviar_sticker_sonido_archivos(cli, chat, webp, audio, message)
            except Exception as e:
                print("/add: fallo el sticker con sonido, mando por separado:", repr(e)[:300])
                with open(webp, "rb") as f:
                    cli.send_sticker(chat, f.read(), quoted=message, passthrough=True)
                cli.send_audio(chat, audio, ptt=False, quoted=message)
                cli.send_message(chat, "No pude unirlos: mande sticker y audio por separado." + aviso, quoted=message)
                return
            # miniatura desde el original (con un sticker animado no hay miniatura)
            item = _guardar_seguro(usuario, "sv", webp, audio, entrada, 0, "",
                                  "" if tipo == "sticker" else formato)
            if item:  # la duracion que se muestra es la del audio
                with _ST_LOCK:
                    item["dur"] = round(_duracion(audio), 1)
                    _st_guardar()
            cli.send_message(chat, "Listo, sticker con audio creado." + aviso, quoted=message)
    except Exception as e:
        print(f"Error /add al {paso}:", repr(e)[:600])
        traceback.print_exc()
        cli.send_message(chat, f"No pude crear el sticker con audio.\nFallo al {paso}.", quoted=message)


# ---------- /voz y /efecto ----------

_VOZ_BASE = "aresample=48000"
EFECTOS = {
    "ardilla": "asetrate=67200,aresample=48000,atempo=0.85",
    "grave": "asetrate=36000,aresample=48000,atempo=1.15",
    "rapido": "atempo=1.5",
    "lento": "atempo=0.75",
    "eco": "aecho=0.8:0.85:180:0.4",
    "8d": "apulsator=hz=0.125",
    "bajos": "bass=g=12,alimiter=limit=0.9",
    "reversa": "areverse",
}


def _convertir_voz(entrada: str, salida: str, efecto: str = ""):
    filtro = _VOZ_BASE + ("," + EFECTOS[efecto] if efecto else "")
    _ffmpeg([
        "-t", "180", "-i", entrada, "-vn", "-af", filtro, "-ac", "1",
        "-c:a", "libopus", "-b:a", "48k", "-avoid_negative_ts", "make_zero", salida,
    ])


def _hacer_voz(cli, chat, message, media, efecto):
    try:
        with tempfile.TemporaryDirectory() as tmp:
            entrada = os.path.join(tmp, "entrada")
            salida = os.path.join(tmp, "voz.ogg")
            _bajar_media(cli, media, entrada)
            _convertir_voz(entrada, salida, efecto)
            cli.send_audio(chat, salida, ptt=True, quoted=message)
    except Exception as e:
        print("Error /voz:", repr(e)[:400])
        cli.send_message(chat, "No pude procesar ese audio.", quoted=message)


TEXTO_FORMATOS = (
    "Formatos de sticker (sirven en /SV /SVN /SVA /stk y /add):\n"
    "/SV -> original, sin recortar\n"
    "/SV 1:1 -> cuadrado\n"
    "/SV 9:16 -> vertical\n"
    "/SV 16:9 -> horizontal\n"
    "/SV 4:3, 3:4, 4:5... -> cualquier proporcion hasta 4:1\n"
    "/SV circulo -> redondo\n"
    "/SV lleno -> estirado, sin recortar\n"
    "TikTok: /tiktok URL /SV 1:1"
)


# ---------- antilink (borra enlaces, avisa y expulsa si insisten) ----------

ANTILINK_ARCHIVO = "antilink.json"  # config y strikes (se guarda solo)
STRIKES_MAX = 3  # infracciones para expulsar (se cambia con /antilink strikes N)
STRIKES_VENTANA = 24 * 3600  # las infracciones se olvidan despues de este tiempo
# Enlaces que SIEMPRE se dejan pasar en el modo "on" (si el texto los contiene).
ENLACES_PERMITIDOS = ["videx.lol", "tiktok.com/@yoshiro.obe.sato"]

# Enlaces de grupos / canales de WhatsApp (modo "grupos" y tambien en "on")
_RE_GRUPOS = re.compile(r"chat\.whatsapp\.com|whatsapp\.com/(?:channel|invite)", re.I)
_TLDS = (
    "com|net|org|lol|gg|io|tv|xyz|app|link|ly|info|site|online|club|top|live|sbs|"
    "vip|ws|fm|dev|shop|store|click|icu|fun|cloud"
)
# Modo "on": cualquier enlace (http/https, www., acortadores y dominios comunes)
_RE_TODOS = re.compile(
    r"(?:https?://|www\.)\S+"
    r"|\b(?:wa\.me|t\.me|youtu\.be|discord\.gg)/\S*"
    r"|\b[a-z0-9][a-z0-9-]{0,62}(?:\.[a-z0-9-]{2,63})*\.(?:" + _TLDS + r")\b(?:/\S*)?",
    re.I,
)

_DB_LOCK = threading.Lock()
_AVISADO = {}  # para no spamear avisos en el grupo
_GRUPO_CACHE = {}  # gid -> (momento, admins, bot_admin)
_GRUPO_TTL = 20  # segundos que se recuerda la lista de admins


def _cargar_db() -> dict:
    d = None
    for ruta in (ANTILINK_ARCHIVO, ANTILINK_ARCHIVO + ".bak"):
        try:
            with open(ruta, encoding="utf-8") as f:
                d = json.load(f)
            if ruta != ANTILINK_ARCHIVO:
                print("DB: no pude leer", ANTILINK_ARCHIVO, "- recupere la copia", ruta, flush=True)
            break
        except FileNotFoundError:
            continue
        except Exception as e:
            print("DB: no pude leer", ruta, "->", repr(e)[:150], flush=True)
            try:  # se guarda lo danado para no perderlo al sobrescribir
                shutil.copy(ruta, f"{ruta}.corrupto-{int(time.time())}")
            except Exception:
                pass
    if d is None:
        return {"grupos": {}, "strikes": {}}
    if isinstance(d, list):  # formato viejo: solo la lista de grupos
        return {"grupos": {g: {"modo": "todos", "max": STRIKES_MAX} for g in d}, "strikes": {}}
    if not isinstance(d, dict):
        return {"grupos": {}, "strikes": {}}
    d.setdefault("grupos", {})
    d.setdefault("strikes", {})
    return d


DB = _cargar_db()


def _guardar_db():
    with _DB_LOCK:
        tmp = ANTILINK_ARCHIVO + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(DB, f, ensure_ascii=False, indent=1)
        try:  # copia de seguridad de la version anterior
            if os.path.exists(ANTILINK_ARCHIVO):
                shutil.copy2(ANTILINK_ARCHIVO, ANTILINK_ARCHIVO + ".bak")
        except Exception:
            pass
        os.replace(tmp, ANTILINK_ARCHIVO)  # escritura atomica


def _sumar_strike(gid: str, usuario: str) -> int:
    """Suma una infraccion (olvida las viejas) y devuelve cuantas lleva."""
    ahora = time.time()
    with _DB_LOCK:
        g = DB["strikes"].setdefault(gid, {})
        lista = [t for t in g.get(usuario, []) if ahora - t < STRIKES_VENTANA]
        lista.append(ahora)
        g[usuario] = lista
        n = len(lista)
    _guardar_db()
    return n


def _borrar_strikes(gid: str, usuario: str):
    with _DB_LOCK:
        DB["strikes"].get(gid, {}).pop(usuario, None)
    _guardar_db()


def _ids_jid(j) -> set:
    u = getattr(j, "User", "") if j is not None else ""
    return {u} if u else set()


def _mis_ids(cli) -> set:
    """Numero/LID del propio bot (para saber si es admin)."""
    ids = set()
    try:
        me = cli.get_me()
        for campo in ("JID", "LID"):
            ids |= _ids_jid(getattr(me, campo, None))
    except Exception as e:
        print("No pude leer mi propio JID:", repr(e))
    return ids


def _info_grupo(cli, chat, forzar=False):
    """(admins, bot_es_admin) del grupo. bot_es_admin es None si no se sabe.
    Se guarda unos segundos para no consultar en cada mensaje."""
    gid = _jid_str(chat)
    c = _GRUPO_CACHE.get(gid)
    if c and not forzar and time.time() - c[0] < _GRUPO_TTL:
        return c[1], c[2]
    info = cli.get_group_info(chat)  # puede lanzar excepcion: lo maneja quien llama
    admins = set()
    for p in info.Participants:
        if getattr(p, "IsAdmin", False) or getattr(p, "IsSuperAdmin", False):
            for campo in ("JID", "PhoneNumber", "LID"):
                admins |= _ids_jid(getattr(p, campo, None))
    mios = _mis_ids(cli)
    bot_admin = bool(admins & mios) if mios else None
    _GRUPO_CACHE[gid] = (time.time(), admins, bot_admin)
    return admins, bot_admin


def _es_admin(cli, chat, origen, duda=True) -> bool:
    """True si quien escribio es admin del grupo (o es el propio bot).
    Si no se puede consultar el grupo devuelve `duda`."""
    if origen.IsFromMe:
        return True
    try:
        admins, _ = _info_grupo(cli, chat)
    except Exception as e:
        print("No pude leer los admins del grupo:", repr(e))
        return duda
    mios = _ids_jid(origen.Sender) | _ids_jid(getattr(origen, "SenderAlt", None))
    return bool(admins & mios)


def _hay_enlace(msg, texto: str, modo: str) -> bool:
    try:
        if msg.HasField("groupInviteMessage"):  # tarjeta de invitacion
            return True
    except Exception:
        pass
    candidatos = [texto or ""]
    try:
        candidatos.append(msg.extendedTextMessage.matchedText or "")
    except Exception:
        pass
    for t in candidatos:
        if not t:
            continue
        if _RE_GRUPOS.search(t):
            return True
        if modo == "todos":
            for m in _RE_TODOS.finditer(t):
                s = m.group(0).lower()
                if not any(p in s for p in ENLACES_PERMITIDOS):
                    return True
    return False


def _borrar_mensaje(cli, chat, remitente, mensaje_id):
    if hasattr(cli, "revoke_message"):
        return cli.revoke_message(chat, remitente, mensaje_id)
    return cli.send_message(chat, cli.build_revoke(chat, remitente, mensaje_id))


def _borrar(cli, chat, origen, mensaje_id):
    """Borra el mensaje de otra persona. Prueba con el JID del remitente y,
    si falla, con el alterno (numero <-> LID segun el tipo de grupo)."""
    intentos = [origen.Sender]
    alt = getattr(origen, "SenderAlt", None)
    if alt is not None and getattr(alt, "User", ""):
        intentos.append(alt)
    ultimo = None
    for s in intentos:
        try:
            _borrar_mensaje(cli, chat, s, mensaje_id)
            return
        except Exception as e:
            ultimo = e
    raise ultimo


def _jid_nuevo(J, user: str, server: str):
    """JID limpio con TODOS los campos obligatorios del protobuf de neonize
    (User, Server, RawAgent, Device, Integrator). Sin RawAgent/Device/Integrator
    explicitos, update_group_participants falla con EncodeError ("missing required
    fields") y el bot nunca expulsa aunque sea admin."""
    j = J()
    j.User = user
    j.Server = server
    j.RawAgent = 0
    j.Device = 0
    j.Integrator = 0
    return j


def _jids_limpios(origen) -> list:
    """JIDs del remitente sin dispositivo/agente (solo User + Server): numero y
    LID. Para expulsar, WhatsApp exige el JID limpio; el de Info.Sender a veces
    trae el dispositivo y el servidor lo rechaza."""
    J = type(origen.Sender)
    vistos, res = set(), []
    for j in (origen.Sender, getattr(origen, "SenderAlt", None)):
        u = getattr(j, "User", "") if j is not None else ""
        sv = getattr(j, "Server", "") if j is not None else ""
        if not u or (u, sv) in vistos:
            continue
        vistos.add((u, sv))
        res.append(_jid_nuevo(J, u, sv))
    return res


def _sigue_en_grupo(cli, chat, ids: set):
    """True/False si alguno de `ids` sigue en el grupo; None si no se pudo ver."""
    try:
        info = cli.get_group_info(chat)
    except Exception:
        return None
    for p in info.Participants:
        for campo in ("JID", "PhoneNumber", "LID"):
            if _ids_jid(getattr(p, campo, None)) & ids:
                return True
    return False


def _salio_del_grupo(cli, chat, ids: set, intentos=4, espera=1.2) -> bool:
    """True si ya NO esta en el grupo. WhatsApp tarda en reflejar la salida: antes se
    miraba una sola vez y a veces daba 'sigue en el grupo' aunque ya lo habian sacado
    (por eso el ban no se anotaba). Ahora se consulta varias veces."""
    for _ in range(intentos):
        time.sleep(espera)
        if _sigue_en_grupo(cli, chat, ids) is not True:
            return True
    return False


def _expulsar(cli, chat, origen):
    """Saca al usuario del grupo (el bot debe ser admin). Prueba con JID limpio
    (numero y LID) y luego con el original; comprueba que de verdad salio."""
    from neonize.utils.enum import ParticipantChange

    accion = ParticipantChange.REMOVE
    ids = _ids_jid(origen.Sender) | _ids_jid(getattr(origen, "SenderAlt", None))
    intentos = _jids_limpios(origen) + [origen.Sender]
    errores = []
    for s in intentos:
        try:
            cli.update_group_participants(chat, [s], accion)
        except Exception as e:
            errores.append(f"{_jid_str(s)} -> {e!r}")
            print("Antilink: expulsar fallo con", _jid_str(s), "->", repr(e))
            continue
        if _salio_del_grupo(cli, chat, ids):
            return
        errores.append(f"{_jid_str(s)} -> sin error pero sigue en el grupo")
        print("Antilink: expulsar con", _jid_str(s), "no lo saco del grupo")
    raise RuntimeError(" | ".join(errores) or "sin intentos")


def _msg_con_mencion(message, texto: str, jids):
    """Mensaje de texto que etiqueta (@) a las personas indicadas."""
    Msg = type(message.Message)
    m = Msg()
    et = m.extendedTextMessage
    et.text = texto
    for j in jids:
        et.contextInfo.mentionedJID.append(_jid_str(j))
    return m


def _aviso_limitado(clave: str, segundos: int) -> bool:
    """True si ya paso `segundos` desde el ultimo aviso con esa clave."""
    ahora = time.time()
    if ahora - _AVISADO.get(clave, 0) > segundos:
        _AVISADO[clave] = ahora
        return True
    return False


def _es_cmd_tiktok(texto: str) -> bool:
    """True si el mensaje es SOLO el comando /tiktok (o /tt) con un enlace de
    TikTok (y opcionalmente mp3/audio o /SV /SVN /SVA). Cualquier otro texto o enlace extra
    hace que ya no cuente como comando y se revise normal."""
    partes = (texto or "").split()
    if len(partes) < 2 or partes[0].lower() not in ("/tiktok", "/tt"):
        return False
    if not _RE_TT.match(partes[1]):
        return False
    return all(
        p.lower() in ("mp3", "audio", "/sv", "/sva", "/svn") or _leer_formato(p) is not None
        for p in partes[2:]
    )


def _es_cmd_red(texto: str) -> bool:
    """Igual que _es_cmd_tiktok pero para /yt, /fb e /ig."""
    partes = (texto or "").split()
    if len(partes) < 2 or partes[0].lower() not in CMDS_REDES:
        return False
    if not _url_de_red(partes[1], CMDS_REDES[partes[0].lower()][0]):
        return False
    return all(p.lower() in ("mp3", "audio") for p in partes[2:])


# ---------- /bot on|off: modo "solo administrar" por grupo ----------

# con el bot apagado, lo unico que sigue respondiendo (y solo a admins)
CMDS_MODERACION = {
    "/antilink", "!antilink", "/groserias", "!groserias", "/linkw", "!linkw",
    "/ban", "!ban", "/banear", "/unban", "!unban", "/desban", "/baneados", "!baneados", "/unbane", "!unbane",
    "/nsfw", "!nsfw", "/antiporno", "/full", "!full",
}


def _bot_apagado(gid: str) -> bool:
    return bool(DB.get("apagados", {}).get(gid))


def _cmd_bot(cli, message, chat, origen, partes):
    """/bot on|off|estado. Solo admins; a los demas no se les responde."""
    if not origen.IsGroup or not _es_admin(cli, chat, origen, duda=False):
        return
    gid = _jid_str(chat)
    op = partes[1].lower() if len(partes) > 1 else "estado"
    if op in ("on", "off"):
        with _DB_LOCK:
            if op == "off":
                DB.setdefault("apagados", {})[gid] = True
            else:
                DB.get("apagados", {}).pop(gid, None)
        _guardar_db()
        if op == "off":
            with _ADD_LOCK:  # se olvidan los /add que estaban a medias
                for k in [k for k in _ADD if k[0] == gid]:
                    del _ADD[k]
            texto = (
                "Bot apagado en este grupo: ya no respondo comandos.\n"
                "Sigo moderando lo que este activado (antilink, groserias y baneados).\n"
                "Un admin puede volver a encenderme con /bot on"
            )
        else:
            texto = "Bot encendido: ya respondo los comandos."
    elif op == "estado":
        texto = (
            ("Bot apagado (solo moderacion)." if _bot_apagado(gid) else "Bot encendido.")
            + "\nUso: /bot on  o  /bot off"
        )
    else:
        texto = "Uso: /bot on, /bot off o /bot estado"
    cli.send_message(chat, texto, quoted=message)


def _antilink_revisar(cli, message, msg, texto) -> bool:
    """Borra el mensaje si trae un enlace prohibido. True si lo atendio."""
    origen = message.Info.MessageSource
    if not origen.IsGroup or origen.IsFromMe:
        return False
    chat = origen.Chat
    gid = _jid_str(chat)
    cfg = DB["grupos"].get(gid)
    if not cfg:
        return False

    # Mensaje editado: se revisa el texto nuevo y se borra el original
    msg_rev, texto_rev, id_obj = msg, texto, message.Info.ID
    try:
        pm = msg.protocolMessage
        if pm.HasField("editedMessage"):
            ed = pm.editedMessage
            msg_rev = ed
            texto_rev = (ed.conversation or ed.extendedTextMessage.text or "").strip()
            id_obj = pm.key.ID or id_obj
    except Exception:
        pass

    # comandos de descarga: se dejan pasar (con /bot off no, porque no se atienden)
    if not _bot_apagado(gid) and (_es_cmd_tiktok(texto_rev) or _es_cmd_red(texto_rev)):
        return False

    if not _hay_enlace(msg_rev, texto_rev, cfg.get("modo", "todos")):
        return False

    # Los admins pueden mandar enlaces. Si no se puede saber, se borra igual
    # pero SIN sumar infraccion ni expulsar (mejor borrar de mas que no borrar).
    sabe_admins = True
    bot_admin = None
    try:
        admins, bot_admin = _info_grupo(cli, chat)
        mios = _ids_jid(origen.Sender) | _ids_jid(getattr(origen, "SenderAlt", None))
        if admins & mios:
            return False
    except Exception as e:
        sabe_admins = False
        print("Antilink: no pude leer los admins, borro igual sin sancionar:", repr(e))

    if bot_admin is False:
        # Puede ser un falso negativo (numero vs LID): se intenta borrar igual.
        print("Antilink: parece que el bot NO es admin de", gid, "- intento borrar igual")

    try:
        _borrar(cli, chat, origen, id_obj)
        print("Antilink: borre un enlace en", gid, "de", _jid_str(origen.Sender))
    except Exception as e:
        print("Antilink: no pude borrar (el bot es admin?):", repr(e))
        if _aviso_limitado(gid + "#admin", 600):
            cli.send_message(chat, "Detecte un enlace pero no pude borrarlo. Necesito ser admin del grupo.")
        return True

    if not sabe_admins:
        return True

    usuario = origen.Sender.User
    maximo = int(cfg.get("max", STRIKES_MAX))
    n = _sumar_strike(gid, usuario)
    if maximo > 0 and n >= maximo:
        try:
            _expulsar(cli, chat, origen)
            _borrar_strikes(gid, usuario)
            cli.send_message(
                chat,
                _msg_con_mencion(message, f"@{usuario} fue expulsado por mandar enlaces ({n}/{maximo}).",
                                 [origen.Sender]),
            )
        except Exception as e:
            print("Antilink: no pude expulsar:", repr(e))
            try:
                _, bot_admin = _info_grupo(cli, chat, forzar=True)
            except Exception:
                bot_admin = None
            if bot_admin is False:
                motivo = "el bot no figura como admin del grupo."
            else:
                motivo = "error: " + str(e)[:150]
            cli.send_message(chat, f"@{usuario} llego al limite de infracciones pero no pude expulsarlo ({motivo})")
        return True

    if _aviso_limitado(f"{gid}#{usuario}", 5):
        cuenta = f" ({n}/{maximo})" if maximo > 0 else ""
        cli.send_message(
            chat,
            _msg_con_mencion(message, f"@{usuario} los enlaces no estan permitidos aqui{cuenta}.",
                             [origen.Sender]),
        )
    return True


def _cmd_antilink(cli, message, chat, origen, partes):
    if not origen.IsGroup:
        cli.send_message(chat, "El antilink solo funciona en grupos.", quoted=message)
        return
    gid = _jid_str(chat)
    op = partes[1].lower() if len(partes) > 1 else ""

    if op in ("on", "todos", "grupos", "off", "strikes"):
        if not _es_admin(cli, chat, origen, duda=False):
            cli.send_message(chat, "Solo los admins pueden cambiar esto.", quoted=message)
            return

    if op in ("on", "todos", "grupos"):
        modo = "grupos" if op == "grupos" else "todos"
        previo = DB["grupos"].get(gid, {})
        DB["grupos"][gid] = {"modo": modo, "max": previo.get("max", STRIKES_MAX)}
        _guardar_db()
        extra = ""
        try:
            _, bot_admin = _info_grupo(cli, chat, forzar=True)
            if bot_admin is False:
                extra = "\nOjo: el bot NO es admin, asi que no podra borrar ni expulsar."
        except Exception:
            pass
        cli.send_message(
            chat,
            ("Antilink activado: borro TODOS los enlaces de quien no sea admin."
             if modo == "todos" else
             "Antilink activado: borro solo enlaces de grupos y canales de WhatsApp.")
            + extra,
            quoted=message,
        )
        return

    if op == "off":
        DB["grupos"].pop(gid, None)
        _guardar_db()
        cli.send_message(chat, "Antilink desactivado.", quoted=message)
        return

    if op == "strikes":
        if gid not in DB["grupos"]:
            cli.send_message(chat, "Primero activa el antilink con /antilink on.", quoted=message)
            return
        if len(partes) < 3 or not partes[2].isdigit() or int(partes[2]) > 20:
            cli.send_message(chat, "Uso: /antilink strikes N  (0 a 20; 0 = nunca expulsa)", quoted=message)
            return
        DB["grupos"][gid]["max"] = int(partes[2])
        _guardar_db()
        n = int(partes[2])
        cli.send_message(
            chat,
            f"Ahora se expulsa a las {n} infracciones." if n else "Ya no se expulsa a nadie, solo se borran los enlaces.",
            quoted=message,
        )
        return

    # estado
    cfg = DB["grupos"].get(gid)
    if not cfg:
        cli.send_message(chat, "Antilink desactivado. Usa /antilink on o /antilink grupos.", quoted=message)
        return
    try:
        _, bot_admin = _info_grupo(cli, chat, forzar=True)
        txt_admin = {True: "si", False: "NO (no podra borrar)", None: "no se pudo comprobar"}[bot_admin]
    except Exception as e:
        txt_admin = "no se pudo comprobar"
        print("Antilink estado: get_group_info fallo:", repr(e))
    maximo = int(cfg.get("max", STRIKES_MAX))
    cli.send_message(
        chat,
        "Antilink activado\n"
        f"Modo: {'todos los enlaces' if cfg.get('modo') == 'todos' else 'solo enlaces de WhatsApp'}\n"
        f"Expulsion: {'a las ' + str(maximo) + ' infracciones' if maximo else 'desactivada'}\n"
        f"El bot es admin: {txt_admin}",
        quoted=message,
    )



# ---------- /ban (solo admins) y filtro de groserias ----------

# Palabras que se borran cuando el filtro esta activo (/groserias on). Van sin
# acentos (la n con tilde si se respeta). Se toleran plurales, letras repetidas
# al final (mierdaaa) y numeros por letras (m13rda). Se buscan como palabra
# completa, asi "ridiculo" o "calculo" NO se borran por contener "culo".
# Para agregar mas sin tocar el codigo: GROSERIAS_EXTRA="palabra1,palabra2"
GROSERIAS = [
    "mierda", "culo", "puta", "puto", "pendejo", "pendeja", "cabron", "cabrona",
    "joder", "jodete", "jodido", "coño", "verga", "pija", "carajo", "chucha",
    "conchatumadre", "ctm", "hdp", "ptm", "huevon", "gilipollas", "maricon",
    "marica", "zorra", "chingar", "chinga", "chingada", "culero", "pinche",
]
GROSERIAS += [p.strip() for p in os.environ.get("GROSERIAS_EXTRA", "").split(",") if p.strip()]

_LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"})


def _norm_texto(t: str) -> str:
    """Minusculas, sin acentos (conserva la n con tilde) y con numeros -> letras."""
    t = (t or "").lower().replace("ñ", "\x01")
    t = unicodedata.normalize("NFKD", t)
    t = "".join(c for c in t if not unicodedata.combining(c))
    return t.replace("\x01", "ñ").translate(_LEET)


def _compilar_groserias(palabras):
    pats = []
    for w in palabras:
        w = _norm_texto(w).strip()
        if w:
            pats.append(re.escape(w) + re.escape(w[-1]) + "*(?:s|es)?")
    if not pats:
        return None
    return re.compile(r"(?<![a-zñ0-9])(?:" + "|".join(pats) + r")(?![a-zñ0-9])")


_RE_GROSERIAS = _compilar_groserias(GROSERIAS)


def _hay_groseria(texto: str) -> bool:
    return bool(_RE_GROSERIAS and texto and _RE_GROSERIAS.search(_norm_texto(texto)))


def _groserias_revisar(cli, message, msg, texto) -> bool:
    """Borra el mensaje de un no-admin que trae groserias. True si lo atendio."""
    origen = message.Info.MessageSource
    if not origen.IsGroup or origen.IsFromMe:
        return False
    chat = origen.Chat
    gid = _jid_str(chat)
    if not DB.get("groserias", {}).get(gid):
        return False

    # Mensaje editado: se revisa el texto nuevo y se borra el original
    texto_rev, id_obj = texto, message.Info.ID
    try:
        pm = msg.protocolMessage
        if pm.HasField("editedMessage"):
            ed = pm.editedMessage
            texto_rev = (ed.conversation or ed.extendedTextMessage.text or "").strip()
            id_obj = pm.key.ID or id_obj
    except Exception:
        pass

    if not _hay_groseria(texto_rev):
        return False

    # Los admins pueden escribir normal. Si no se sabe, se borra igual.
    try:
        admins, _ = _info_grupo(cli, chat)
        if admins & (_ids_jid(origen.Sender) | _ids_jid(getattr(origen, "SenderAlt", None))):
            return False
    except Exception as e:
        print("Groserias: no pude leer los admins, borro igual:", repr(e))

    try:
        _borrar(cli, chat, origen, id_obj)
        print("Groserias: borre un mensaje en", gid, "de", _jid_str(origen.Sender))
    except Exception as e:
        print("Groserias: no pude borrar (el bot es admin?):", repr(e))
        if _aviso_limitado(gid + "#admin-gros", 600):
            cli.send_message(chat, "Detecte una groseria pero no pude borrarla. Necesito ser admin del grupo.")
        return True

    usuario = origen.Sender.User
    if _aviso_limitado(f"{gid}#{usuario}#gros", 30):
        cli.send_message(
            chat,
            _msg_con_mencion(message, f"@{usuario} cuida tu lenguaje.", [origen.Sender]),
        )
    return True


def _cmd_groserias(cli, message, chat, origen, partes):
    """/groserias on|off|estado  (solo admins; un usuario normal no recibe nada)."""
    if not origen.IsGroup or not _es_admin(cli, chat, origen, duda=False):
        return
    gid = _jid_str(chat)
    op = partes[1].lower() if len(partes) > 1 else "estado"
    activo = bool(DB.get("groserias", {}).get(gid))
    if op in ("on", "off"):
        with _DB_LOCK:
            DB.setdefault("groserias", {})
            if op == "on":
                DB["groserias"][gid] = True
            else:
                DB["groserias"].pop(gid, None)
        _guardar_db()
        extra = ""
        if op == "on":
            try:
                _, bot_admin = _info_grupo(cli, chat, forzar=True)
                if bot_admin is False:
                    extra = "\nOjo: el bot NO es admin, asi que no podra borrar mensajes."
            except Exception:
                pass
        cli.send_message(
            chat,
            ("Filtro de groserias activado: borro los mensajes con groserias (los admins quedan libres)."
             if op == "on" else "Filtro de groserias desactivado.") + extra,
            quoted=message,
        )
        return
    cli.send_message(
        chat,
        f"Filtro de groserias: {'activado' if activo else 'desactivado'}. Uso: /groserias on|off",
        quoted=message,
    )


# --- /ban ---

_RE_NUMERO = re.compile(r"[@+]?\d{7,15}")


def _solo_usuario(u: str) -> str:
    """'591...:12@s.whatsapp.net' -> '591...' (sin dispositivo ni servidor)."""
    return re.split(r"[:.@]", u or "")[0]


def _destino_ban(message, partes):
    """(usuario, id_del_mensaje_citado, resto_del_texto) a quien apunta el comando.
    Orden: @mencion real (WhatsApp la manda en mentionedJID), numero escrito y,
    si no hay, el usuario al que se responde."""
    resto = partes[1:]
    try:
        ci = message.Message.extendedTextMessage.contextInfo
        mencionados = [str(j) for j in ci.mentionedJID]
        participante, stanza = (ci.participant or ""), (ci.stanzaID or "")
    except Exception:
        mencionados, participante, stanza = [], "", ""

    if resto and resto[0].startswith("@") and mencionados:
        return _solo_usuario(mencionados[0]), "", resto[1:]
    if resto and _RE_NUMERO.fullmatch(resto[0]):
        return resto[0].lstrip("@+"), "", resto[1:]
    if participante:  # respondiendo a un mensaje suyo
        return _solo_usuario(participante), stanza, resto
    if mencionados:
        return _solo_usuario(mencionados[0]), "", resto
    return "", "", resto


def _buscar_participante(cli, chat, usuario):
    """(participante, ids, es_admin) del grupo cuyo numero/LID es `usuario`, o None.
    Consulta el grupo en el momento (sin cache)."""
    info = cli.get_group_info(chat)
    for p in info.Participants:
        ids = set()
        for campo in ("JID", "PhoneNumber", "LID"):
            ids |= _ids_jid(getattr(p, campo, None))
        if usuario in ids:
            es_admin = bool(getattr(p, "IsAdmin", False) or getattr(p, "IsSuperAdmin", False))
            return p, ids, es_admin
    return None


def _equivalentes(cli, modelo, usuario) -> set:
    """Si `usuario` es un numero, su LID (y al reves), segun lo que sepa neonize.
    Ayuda en grupos con LID, donde el numero escrito no aparece en la lista.
    Si esta version de neonize no lo soporta devuelve un conjunto vacio."""
    res = set()
    J = type(modelo)
    for nombre, server in (("get_lid_from_pn", "s.whatsapp.net"), ("get_pn_from_lid", "lid")):
        f = getattr(cli, nombre, None)
        if f is None:
            continue
        try:
            res |= _ids_jid(f(_jid_nuevo(J, usuario, server)))
        except Exception as e:
            print("Ban: no pude traducir", usuario, "con", nombre, "->", repr(e)[:150])
    res.discard(usuario)
    return res


def _jids_de(p, modelo) -> list:
    """JIDs limpios (User + Server) del participante: JID, LID y numero."""
    J = type(modelo)
    vistos, res = set(), []
    for campo in ("JID", "LID", "PhoneNumber"):
        j = getattr(p, campo, None)
        u = getattr(j, "User", "") if j is not None else ""
        sv = getattr(j, "Server", "") if j is not None else ""
        if not u or (u, sv) in vistos:
            continue
        vistos.add((u, sv))
        res.append(_jid_nuevo(J, u, sv))
    return res


def _expulsar_jids(cli, chat, jids, ids):
    """Saca del grupo al que corresponda a `jids`; comprueba que de verdad salio."""
    from neonize.utils.enum import ParticipantChange

    errores = []
    for s in jids:
        try:
            res = cli.update_group_participants(chat, [s], ParticipantChange.REMOVE)
        except Exception as e:
            errores.append(f"{_jid_str(s)} -> {e!r}")
            print("Ban: expulsar fallo con", _jid_str(s), "->", repr(e)[:200])
            continue
        # whatsmeow devuelve un resultado por persona; un Error != 0 es un rechazo
        try:
            for r in (res or []):
                cod = getattr(r, "Error", 0)
                if cod:
                    errores.append(f"{_jid_str(s)} -> rechazado (codigo {cod})")
                    print("Ban: el servidor rechazo", _jid_str(s), "codigo", cod)
        except TypeError:
            pass
        if _salio_del_grupo(cli, chat, ids):
            return
        errores.append(f"{_jid_str(s)} -> sin error pero sigue en el grupo")
    raise RuntimeError(" | ".join(errores) or "sin intentos")


def _cmd_ban(cli, message, chat, origen, partes):
    """/ban [numero] motivo  (o respondiendo al usuario: /ban motivo).
    Solo admins: si lo escribe un usuario normal no pasa nada ni responde nada."""
    if not origen.IsGroup or not _es_admin(cli, chat, origen, duda=False):
        return
    gid = _jid_str(chat)
    usuario, id_citado, resto = _destino_ban(message, partes)
    print("Ban: pedido de", _jid_str(origen.Sender), "-> objetivo:", usuario or "(ninguno)")
    if not usuario:
        cli.send_message(
            chat, "Uso: responde a un usuario con /ban motivo\no escribe /ban NUMERO motivo",
            quoted=message,
        )
        return
    motivo = " ".join(resto).strip()[:200] or "sin motivo"

    try:
        enc = _buscar_participante(cli, chat, usuario)
        if enc is None:  # numero <-> LID
            for alt in _equivalentes(cli, origen.Sender, usuario):
                enc = _buscar_participante(cli, chat, alt)
                if enc is not None:
                    break
    except Exception as e:
        print("Ban: no pude leer el grupo:", repr(e)[:200])
        cli.send_message(chat, "No pude leer el grupo, intenta otra vez.", quoted=message)
        return
    if enc is None and usuario.isdigit() and len(usuario) >= 7 and usuario not in _mis_ids(cli):
        # no esta en el grupo (salio solo o ya lo sacaron): igual se anota para que no vuelva
        try:
            srv = _SERVER_NUMERO if len(usuario) <= 13 else _SERVER_LID
            ident = _identidades(cli, chat, origen.Sender,
                                 jids=[_jid_nuevo(type(origen.Sender), usuario, srv)])
            clave_n = _registrar_ban(gid, ident, motivo, origen.Sender.User, "", "manual", "no_estaba")
            quien = _numero_visible(clave_n, DB.get("baneados", {}).get(gid, {}).get(clave_n, {}))
        except Exception as e:
            print("Ban: no pude anotar a alguien que no esta en el grupo:", repr(e)[:200], flush=True)
        else:
            cli.send_message(
                chat,
                f"{quien} no esta en el grupo, pero quedo anotado como baneado: "
                f"si entra y escribe se le borra y se expulsa.\nMotivo: {motivo}",
                quoted=message,
            )
            return
    if enc is None:
        cli.send_message(
            chat,
            "No encontre a ese usuario en el grupo.\n"
            "Responde a un mensaje suyo con /ban motivo (es lo mas seguro).",
            quoted=message,
        )
        return
    p, ids, es_admin = enc
    if es_admin:
        cli.send_message(chat, "No puedo banear a un admin.", quoted=message)
        return
    if ids & _mis_ids(cli):
        cli.send_message(chat, "No puedo banearme a mi mismo.", quoted=message)
        return

    jids = _jids_de(p, origen.Sender)
    ident = _identidades(cli, chat, origen.Sender, jids=jids, usuarios=ids)
    nombre = str(getattr(p, "DisplayName", "") or "")
    clave_ban = _registrar_ban(gid, ident, motivo, origen.Sender.User, nombre, "manual", "pendiente")
    try:
        _expulsar_jids(cli, chat, jids, ids)
    except Exception as e:
        _marcar_ban(gid, clave_ban, estado="fallo_expulsion")
        print("Ban: no pude expulsar:", repr(e)[:400])
        try:
            _, bot_admin = _info_grupo(cli, chat, forzar=True)
        except Exception:
            bot_admin = None
        if bot_admin is False:
            txt = "No pude expulsarlo: el bot no es admin del grupo. Hazme admin y repite /ban."
        else:
            txt = "No pude expulsarlo. Revisa que el bot sea admin del grupo."
        cli.send_message(chat, txt + "\nQuedo anotado como baneado: si escribe se le borra. /unban lo quita.",
                         quoted=message)
        return
    _marcar_ban(gid, clave_ban, estado="expulsado")

    if id_citado:  # si respondiste a un mensaje suyo, tambien se borra
        for j in jids:
            try:
                _borrar_mensaje(cli, chat, j, id_citado)
                break
            except Exception:
                continue

    print("Ban:", usuario, "en", gid, "por", origen.Sender.User, "-", motivo)
    ref = jids[0]
    cli.send_message(
        chat,
        _msg_con_mencion(message, f"@{ref.User} fue baneado del grupo.\nMotivo: {motivo}", [ref]),
    )


CLAVE_UNBAN = os.environ.get("CLAVE_UNBAN", "videx")  # /unban, /unbane y /baneados con clave funcionan desde cualquier chat

_SERVER_NUMERO = "s.whatsapp.net"
_SERVER_LID = "lid"
_SERVERS_NUMERO = (_SERVER_NUMERO, "c.us")


def _variantes_numero(n: str) -> set:
    """Mexico: 52 + 10 digitos tambien puede estar guardado como 521 + 10 digitos."""
    v = {n}
    if n.startswith("521") and len(n) == 13:
        v.add("52" + n[3:])
    elif n.startswith("52") and len(n) == 12:
        v.add("521" + n[2:])
    return v


def _clave_valida(texto: str) -> bool:
    return hmac.compare_digest(texto.lower().encode(), CLAVE_UNBAN.lower().encode())


def _jid_de_str(modelo, s: str):
    """'123@g.us' -> JID limpio del mismo tipo que `modelo`."""
    usuario, _, server = s.partition("@")
    return _jid_nuevo(type(modelo), usuario, server)


# ---------- identidades: numero <-> LID ----------
# En grupos con LID, WhatsApp muestra al usuario con un identificador largo (LID) y NO con su
# numero. Si el ban solo guarda el LID, luego no se puede buscar ni desbanear por numero.
# Por eso al banear se guardan TODAS las identidades conocidas (numero y LID) con su servidor.

def _identidades(cli, chat, modelo, jids=(), usuarios=()) -> dict:
    """{usuario: servidor} con todo lo que se sepa de una persona (numero y LID).
    Nunca lanza excepcion: lo que no se pueda averiguar simplemente no aparece."""
    res = {}
    for j in jids:
        u = getattr(j, "User", "") if j is not None else ""
        if u:
            res[u] = getattr(j, "Server", "") or res.get(u, "")
    for u in usuarios:
        if u:
            res.setdefault(u, "")

    # 1) el participante del grupo trae numero y LID juntos
    if chat is not None and res and len(res) < 2:
        try:
            for u in list(res):
                enc = _buscar_participante(cli, chat, u)
                if enc is None:
                    continue
                for campo in ("JID", "PhoneNumber", "LID"):
                    j = getattr(enc[0], campo, None)
                    uu = getattr(j, "User", "") if j is not None else ""
                    if uu:
                        res[uu] = getattr(j, "Server", "") or res.get(uu, "")
                break
        except Exception as e:
            print("Ban: no pude leer al participante:", repr(e)[:150], flush=True)

    # 2) traduccion que conozca neonize (numero -> LID y LID -> numero)
    J = type(modelo)
    for u, sv in list(res.items()):
        for nombre, entra, sale in (("get_lid_from_pn", _SERVER_NUMERO, _SERVER_LID),
                                    ("get_pn_from_lid", _SERVER_LID, _SERVER_NUMERO)):
            if sv not in (entra, "") and not (entra == _SERVER_NUMERO and sv in _SERVERS_NUMERO):
                continue
            f = getattr(cli, nombre, None)
            if f is None:
                continue
            try:
                out = f(_jid_nuevo(J, u, entra))
            except Exception:
                continue
            uu = getattr(out, "User", "") if out is not None else ""
            if uu and uu != u:
                res[uu] = getattr(out, "Server", "") or sale
                if not res[u]:
                    res[u] = entra  # asi se aprende cual era el numero y cual el LID
                break
    return res


def _numero_de(ident: dict) -> str:
    return next((u for u, sv in ident.items() if sv in _SERVERS_NUMERO), "")


def _numero_visible(clave, datos: dict) -> str:
    """'+numero' si se conoce; si no, un identificador corto marcado como 'sin numero'."""
    num = str(datos.get("numero", "") or "")
    if not num:
        num = next((u for u, sv in (datos.get("servers") or {}).items() if sv in _SERVERS_NUMERO), "")
    if not num:  # entradas viejas, sin servidor guardado: los LID tienen 14-15 digitos
        cands = [i for i in [clave, *datos.get("ids", [])] if str(i).isdigit() and 8 <= len(str(i)) <= 13]
        num = min(cands, key=len) if cands else ""
    if num:
        return "+" + num
    return "sin numero (ID ..." + str(clave)[-6:] + ")"


def _origen_ban(datos: dict) -> str:
    return datos.get("origen") or ("nsfw" if datos.get("por") == "filtro nsfw" else "manual")


# ---------- registro de baneos ----------

def _registrar_ban(gid, ident: dict, motivo, por, nombre="", origen_ban="manual",
                   estado="pendiente", huella="", log_id=0) -> str:
    """Anota el ban ANTES de intentar expulsar (asi nunca se pierde si la expulsion
    tarda o falla). Si la persona ya estaba anotada, se une todo en una sola entrada.
    Devuelve la clave de la entrada."""
    ids = {u for u in ident if u}
    if not ids:
        return ""
    numero = _numero_de(ident)
    lids = [u for u, sv in ident.items() if sv == _SERVER_LID]
    clave = numero or (lids[0] if lids else sorted(ids)[0])
    with _DB_LOCK:
        lista = DB.setdefault("baneados", {}).setdefault(gid, {})
        previa_clave = next((k for k, e in lista.items() if k in ids or ids & set(e.get("ids", []))), None)
        previa = lista.pop(previa_clave, {}) if previa_clave else {}
        servers = dict(previa.get("servers") or {})
        servers.update({u: sv for u, sv in ident.items() if sv})
        lista[clave] = {
            "ids": sorted(ids | set(previa.get("ids", []))),
            "servers": servers,
            "numero": numero or previa.get("numero", ""),
            "nombre": nombre or previa.get("nombre", ""),
            "motivo": motivo,
            "por": por,
            "origen": origen_ban,
            "estado": estado,
            "huella": huella,
            "log": log_id,
            "veces": int(previa.get("veces", 0)) + 1,
            "fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "ts": time.time(),
        }
    _guardar_db()
    return clave


def _marcar_ban(gid, clave, **campos):
    with _DB_LOCK:
        e = DB.get("baneados", {}).get(gid, {}).get(clave)
        if e is not None:
            e.update(campos)
    _guardar_db()


def _ids_de_entrada(clave, datos: dict) -> set:
    """Todos los identificadores (numero y LID) que se conocen de una entrada de ban."""
    ids = {str(clave), str((datos or {}).get("numero", "") or "")}
    ids |= set(map(str, (datos or {}).get("ids", [])))
    ids.discard("")
    return ids


def _quitar_persona(gids, ids: set) -> list:
    """Quita de los baneados de `gids` TODA entrada que comparta numero o LID con `ids`
    (y con lo que traigan las entradas encontradas): una persona puede tener una entrada
    con su LID y otra con su numero, y si queda una sola sigue siendo expulsada.
    Llamar con _DB_LOCK tomado. Devuelve [(gid, clave, datos)]."""
    todos = DB.get("baneados", {})
    ids = {str(i) for i in ids if i}
    quitados, cambio = [], True
    while cambio:
        cambio = False
        for i in list(ids):
            ids |= _variantes_numero(i)
        for g in gids:
            lista = todos.get(g)
            if not isinstance(lista, dict):
                continue
            for k in list(lista):
                e = lista[k] if isinstance(lista[k], dict) else {}
                eids = _ids_de_entrada(k, e)
                if eids & ids:
                    lista.pop(k, None)
                    quitados.append((g, k, e))
                    ids |= eids
                    cambio = True
    return quitados


def _desbanear(gids, ids) -> list:
    """Desbanea de verdad a una persona: quita todas sus entradas en `gids` y borra sus
    infracciones guardadas (strikes del antilink y 'dudosos' del filtro nsfw), que si no
    hacen que al volver lo expulsen otra vez. Devuelve [(gid, clave, datos_unidos)], una
    por grupo."""
    ids = {str(i) for i in ids if i}
    with _DB_LOCK:
        quitados = _quitar_persona(list(gids), ids)
        todos = set(ids)
        for _g, k, e in quitados:
            todos |= _ids_de_entrada(k, e)
        for i in list(todos):
            todos |= _variantes_numero(i)
        for fuente in ("strikes", "nsfw_dudosos"):
            for _g, usuarios in DB.get(fuente, {}).items():
                if isinstance(usuarios, dict):
                    for u in [u for u in usuarios if u in todos]:
                        usuarios.pop(u, None)
    _guardar_db()
    por_grupo = {}
    for g, k, e in quitados:
        m = por_grupo.get(g)
        if m is None:
            d = dict(e)
            d["ids"] = sorted(_ids_de_entrada(k, e))
            d["servers"] = dict(e.get("servers") or {})
            por_grupo[g] = (g, k, d)
            continue
        d = m[2]
        d["ids"] = sorted(set(d["ids"]) | _ids_de_entrada(k, e))
        d["servers"] = {**dict(e.get("servers") or {}), **d["servers"]}
        d["numero"] = d.get("numero") or e.get("numero", "")
        d["nombre"] = d.get("nombre") or e.get("nombre", "")
    return list(por_grupo.values())


def _lista_baneados() -> list:
    """Todos los baneos de todos los grupos, en orden estable (los nuevos van al final):
    [(gid, clave, datos)]. Llamar con _DB_LOCK tomado si se va a modificar algo."""
    filas = []
    for gid, lista in DB.get("baneados", {}).items():
        if not isinstance(lista, dict):
            continue
        for clave, datos in lista.items():
            if not isinstance(datos, dict):  # entrada vieja o rara: igual se muestra
                datos = {"motivo": str(datos)}
            filas.append((gid, clave, datos))
    filas.sort(key=lambda f: (float(f[2].get("ts") or 0), str(f[2].get("fecha", "")), f[0], f[1]))
    return filas


def _completar_numeros(cli, modelo, filas, maximo=25):
    """Para baneos viejos sin numero conocido intenta averiguarlo (LID -> numero)."""
    hechos = 0
    for _gid, clave, d in filas:
        if hechos >= maximo:
            break
        if not _numero_visible(clave, d).startswith("sin numero"):
            continue
        hechos += 1
        try:
            ident = _identidades(cli, None, modelo, usuarios=d.get("ids", []) or [clave])
        except Exception:
            continue
        num = _numero_de(ident)
        if num:
            d["numero"] = num
            d["servers"] = {**(d.get("servers") or {}), **{u: sv for u, sv in ident.items() if sv}}
            d["ids"] = sorted(set(d.get("ids", [])) | set(ident))
    if hechos:
        _guardar_db()


def _nombres_grupos(cli) -> dict:
    """gid -> nombre del grupo (si no se puede leer, queda vacio y se muestra el id)."""
    nombres = {}
    try:
        for g in cli.get_joined_groups():
            nombres[_jid_str(g.JID)] = str(getattr(g.GroupName, "Name", "") or "")
    except Exception as e:
        print("baneados: no pude leer los nombres de los grupos:", repr(e)[:200], flush=True)
    return nombres


# ---------- volver a meter a alguien que se desbanea ----------

def _enlace_grupo(cli, chat) -> str:
    pedir = getattr(cli, "get_group_invite_link", None) or getattr(cli, "GetGroupInviteLink", None)
    if pedir is None:
        return ""
    try:
        enlace = str(pedir(chat) or "").strip()
    except Exception as e:
        print("Ban: no pude pedir el enlace del grupo:", repr(e)[:200], flush=True)
        return ""
    if enlace and not enlace.startswith("http"):
        enlace = "https://chat.whatsapp.com/" + enlace.lstrip("/")
    return enlace


def _reinvitar(cli, chat, modelo, datos: dict) -> str:
    """Despues de desbanear: intenta agregarlo de nuevo al grupo; si su privacidad no lo
    permite le manda el enlace por privado. Devuelve 'agregado', 'invitado' o ''."""
    from neonize.utils.enum import ParticipantChange

    J = type(modelo)
    servers = dict(datos.get("servers") or {})
    for u in datos.get("ids", []):
        servers.setdefault(u, "")
    jids = []
    for u, sv in servers.items():
        if not sv:
            sv = _SERVER_NUMERO if len(u) <= 13 else _SERVER_LID
        jids.append(_jid_nuevo(J, u, sv))
    jids.sort(key=lambda j: j.Server not in _SERVERS_NUMERO)  # primero el numero
    for j in jids[:3]:
        try:
            res = cli.update_group_participants(chat, [j], ParticipantChange.ADD)
        except Exception as e:
            print("Ban: no pude agregar de nuevo a", _jid_str(j), "->", repr(e)[:150], flush=True)
            continue
        rechazado = False
        try:
            for r in (res or []):
                if getattr(r, "Error", 0):
                    rechazado = True
        except TypeError:
            pass
        if not rechazado:
            return "agregado"
    enlace = _enlace_grupo(cli, chat) if ENVIAR_ENLACE_PRIVADO else ""
    if enlace:
        for j in jids[:3]:
            try:
                cli.send_message(j, "Un admin te quito el ban. Ya puedes volver a entrar al grupo:\n" + enlace)
                return "invitado"
            except Exception:
                continue
    return ""


_TXT_REINVITAR = {
    "agregado": "lo volvi a agregar al grupo",
    "invitado": "no me deja agregarlo (privacidad): le mande el enlace por privado",
    "": "no pude agregarlo: tiene que entrar por el enlace del grupo",
}


# ---------- /unban ----------

def _nivel_coincidencia(token: str, clave, datos: dict) -> int:
    """2 = es esa persona seguro (numero o LID igual); 1 = parecido (ultimos digitos o nombre)."""
    t = token.strip().lstrip("@+").lower()
    if not t:
        return 0
    ids = {str(clave), str(datos.get("numero", "")), *map(str, datos.get("ids", []))}
    ids.discard("")
    if t.isdigit():
        if _variantes_numero(t) & ids:
            return 2
        if len(t) >= 5 and any(i.endswith(t) for i in ids):
            return 1
        return 0
    return 1 if t in str(datos.get("nombre", "")).lower() else 0


def _cmd_unban(cli, message, chat, origen, partes):
    """/unban NUMERO|NOMBRE|ULTIMOS_DIGITOS [CLAVE]   (o respondiendo / @mencionando)
    Con CLAVE: lo quita de TODOS los grupos, desde cualquier chat.
    Sin clave: solo admins, dentro del grupo, y solo en ese grupo.
    Siempre intenta volver a agregarlo al grupo. Con clave mala no responde nada."""
    args = list(partes[1:])
    con_clave = bool(args) and _clave_valida(args[-1])
    if con_clave:
        args = args[:-1]
    es_adm = origen.IsGroup and _es_admin(cli, chat, origen, duda=False)
    if not con_clave and not es_adm:
        return  # sin permiso (o clave mala): silencio

    token = " ".join(args).strip()
    if not token:  # respondiendo a un mensaje o con @mencion
        usuario, _, _ = _destino_ban(message, partes[:1])
        token = usuario
    if not token:
        cli.send_message(chat, "Uso: /unban NUMERO (o nombre, o ultimos digitos) CLAVE\n"
                               "En un grupo, siendo admin, tambien: responde al usuario con /unban",
                         quoted=message)
        return

    gid_aqui = _jid_str(chat) if origen.IsGroup else ""
    if token.lstrip("@+").isdigit():  # entradas solo con LID: averigua su numero antes de buscar
        with _DB_LOCK:
            filas_b = [f for f in _lista_baneados() if con_clave or f[0] == gid_aqui]
        try:
            _completar_numeros(cli, origen.Sender, filas_b)
        except Exception as ex:
            print("Ban: no pude completar numeros:", repr(ex)[:150], flush=True)
    exactos, parecidos = [], []
    with _DB_LOCK:
        todos = DB.get("baneados", {})
        grupos = list(todos.items()) if con_clave else [(gid_aqui, todos.get(gid_aqui, {}))]
        for g, lista in grupos:
            for k, e in lista.items():
                nivel = _nivel_coincidencia(token, k, e)
                if nivel == 2:
                    exactos.append((g, k))
                elif nivel == 1:
                    parecidos.append((g, k))
        elegidos = exactos
        if not elegidos and len(parecidos) == 1:
            elegidos = parecidos
        ambiguos = not elegidos and len(parecidos) > 1
        ids_elegidos = set()
        for g, k in elegidos:
            e = todos.get(g, {}).get(k)
            if isinstance(e, dict):
                ids_elegidos |= _ids_de_entrada(k, e)
        gids_buscar = [g for g, _l in grupos]
        candidatos = [(g, k, dict(todos.get(g, {}).get(k, {}))) for g, k in parecidos[:8]] if ambiguos else []

    if ambiguos:
        txt = "Hay varios parecidos, escribe el numero completo:\n"
        for g, k, e in candidatos:
            txt += f"- {_numero_visible(k, e)} {e.get('nombre', '')}\n"
        cli.send_message(chat, txt.strip(), quoted=message)
        return

    quitados = _desbanear(gids_buscar, ids_elegidos) if elegidos else []
    if quitados:
        lineas = []
        for g, k, e in quitados[:6]:
            linea = f"Desbaneado: {_numero_visible(k, e)}"
            if e.get("nombre"):
                linea += f" ({e['nombre']})"
            if not con_clave or g == gid_aqui or len(quitados) == 1:
                try:
                    r = _reinvitar(cli, _jid_de_str(origen.Chat, g), origen.Sender, e)
                    linea += " - " + _TXT_REINVITAR[r]
                except Exception as ex:
                    print("Ban: reinvitar fallo:", repr(ex)[:200], flush=True)
            lineas.append(linea)
        cli.send_message(chat, "\n".join(lineas), quoted=message)
        return

    # No estaba en la lista (por ejemplo lo expulso el bot cuando aun no anotaba bien).
    # Si el admin esta dentro del grupo, igual se intenta volver a agregarlo.
    num = token.lstrip("@+")
    if origen.IsGroup and es_adm and num.isdigit() and len(num) >= 7:
        _desbanear([gid_aqui], _variantes_numero(num))  # limpia tambien sus infracciones
        datos = {"ids": sorted(_variantes_numero(num)), "servers": {}}
        try:
            r = _reinvitar(cli, chat, origen.Sender, datos)
        except Exception as ex:
            print("Ban: reinvitar fallo:", repr(ex)[:200], flush=True)
            r = ""
        cli.send_message(chat, f"+{num} no estaba en la lista de baneados, pero lo intente de nuevo: "
                               f"{_TXT_REINVITAR[r]}.", quoted=message)
        return
    cli.send_message(chat, "No encontre a nadie baneado con eso. Mira /baneados "
                           "(para un numero de la lista usa /unbane N CLAVE).", quoted=message)


# ---------- /baneados ----------

def _cmd_baneados(cli, message, chat, origen, partes):
    """/baneados [CLAVE] [nsfw|manual|aqui|texto a buscar]
    Lista numerada de baneados de TODOS los grupos. La ven los admins (en un grupo) o
    cualquiera que ponga la clave, desde cualquier chat. Los numeros no cambian al filtrar."""
    args = list(partes[1:])
    con_clave = any(_clave_valida(a) for a in args)
    args = [a for a in args if not _clave_valida(a)]
    if not con_clave and not (origen.IsGroup and _es_admin(cli, chat, origen, duda=False)):
        return

    solo_origen, solo_aqui, textos = None, False, []
    for a in args:
        al = a.lower()
        if al in ("nsfw", "filtro"):
            solo_origen = "nsfw"
        elif al in ("manual", "admin", "admins"):
            solo_origen = "manual"
        elif al in ("aqui", "grupo") and origen.IsGroup:
            solo_aqui = True
        else:
            textos.append(a)
    token = " ".join(textos)

    with _DB_LOCK:
        filas = _lista_baneados()
    try:
        _completar_numeros(cli, origen.Sender, filas)
    except Exception as ex:
        print("baneados: no pude completar numeros:", repr(ex)[:150], flush=True)
    if not filas:
        cli.send_message(chat, "No hay nadie baneado.", quoted=message)
        return

    nombres = _nombres_grupos(cli)
    gid_aqui = _jid_str(chat) if origen.IsGroup else ""
    bloques, actual, mostrados = [], "Baneados:\n", 0
    for n, (gid, clave, d) in enumerate(filas, 1):
        if solo_origen and _origen_ban(d) != solo_origen:
            continue
        if solo_aqui and gid != gid_aqui:
            continue
        if token and not _nivel_coincidencia(token, clave, d):
            continue
        mostrados += 1
        grupo = nombres.get(gid) or ("grupo ..." + gid.split("@")[0][-6:])
        quien = _numero_visible(clave, d) + (f" ({d['nombre']})" if d.get("nombre") else "")
        extra = " [filtro nsfw]" if _origen_ban(d) == "nsfw" else ""
        if d.get("estado") == "fallo_expulsion":
            extra += " [no se pudo expulsar]"
        linea = (f"\n{n}. {quien}\n   {grupo}\n"
                 f"   {d.get('motivo', 'sin motivo')} - {d.get('fecha', '')}{extra}\n")
        if len(actual) + len(linea) > 3000:
            bloques.append(actual)
            actual = ""
        actual += linea
    if not mostrados:
        cli.send_message(chat, "No hay baneados con ese filtro.", quoted=message)
        return
    total = f"\nTotal: {len(filas)}" + (f" (mostrando {mostrados})" if mostrados != len(filas) else "")
    bloques.append(actual + total + "\nPara desbanear: /unbane N TU_CLAVE  (varios: /unbane 1,3 TU_CLAVE)\n"
                            "o /unban NUMERO TU_CLAVE (tambien sirve el nombre o los ultimos digitos).\n"
                            "Filtros: /baneados nsfw | manual | aqui | texto")
    for i, b in enumerate(bloques):
        if i:
            time.sleep(0.8)  # varios mensajes seguidos: que no se pierda ninguno
        try:
            cli.send_message(chat, b, quoted=message)
        except Exception as ex:
            print("baneados: no pude enviar el bloque", i + 1, "->", repr(ex)[:200], flush=True)


# ---------- /unbane ----------

def _cmd_unbane(cli, message, chat, origen, partes):
    """/unbane N clave -> quita el ban del numero N de /baneados (desde cualquier chat).
    Se pueden varios: /unbane 1,3,5 clave. Con clave mala no responde nada.
    Si en vez de un numero de lista le pasas un telefono o nombre, funciona como /unban."""
    args = list(partes[1:])
    if len(args) < 2 or not _clave_valida(args[-1]):
        return
    token = " ".join(args[:-1])
    try:
        numeros = sorted({int(x) for x in re.split(r"[,;\s]+", token) if x.strip()})
        if not numeros or any(n > 99999 for n in numeros):
            raise ValueError
    except ValueError:
        _cmd_unban(cli, message, chat, origen, ["/unban", *args])
        return

    quitados, faltan = [], []
    with _DB_LOCK:
        filas = _lista_baneados()
    for n in numeros:
        if not 1 <= n <= len(filas):
            faltan.append(n)
            continue
        gid, clave, datos = filas[n - 1]
        quitados += _desbanear([gid], _ids_de_entrada(clave, datos))
    lineas = []
    for gid, clave, e in quitados[:6]:
        linea = f"Desbaneado: {_numero_visible(clave, e)}"
        if e.get("nombre"):
            linea += f" ({e['nombre']})"
        try:
            r = _reinvitar(cli, _jid_de_str(origen.Chat, gid), origen.Sender, e)
            linea += " - " + _TXT_REINVITAR[r]
        except Exception as ex:
            print("Ban: reinvitar fallo:", repr(ex)[:200], flush=True)
        lineas.append(linea)
    if faltan:
        lineas.append("No existe en la lista: " + ", ".join(map(str, faltan)) + ".")
    cli.send_message(chat, "\n".join(lineas) or "Uso: /unbane NUMERO_DE_LISTA clave  (mira /baneados)",
                     quoted=message)


# ---------- vigilar a los baneados que vuelven ----------

def _ban_revisar(cli, message) -> bool:
    """Si alguien baneado logra volver al grupo y escribe, se borra y se expulsa
    de nuevo. True si lo atendio."""
    origen = message.Info.MessageSource
    if not origen.IsGroup or origen.IsFromMe:
        return False
    gid = _jid_str(origen.Chat)
    lista = DB.get("baneados", {}).get(gid)
    if not lista:
        return False
    mios = _ids_jid(origen.Sender) | _ids_jid(getattr(origen, "SenderAlt", None))
    clave = next((k for k, e in lista.items() if mios & (set(e.get("ids", [])) | {k})), None)
    if clave is None:
        return False
    try:  # aprende numero/LID nuevos del baneado para poder desbanearlo por numero despues
        e0 = lista.get(clave) or {}
        sv = dict(e0.get("servers") or {})
        for j in (origen.Sender, getattr(origen, "SenderAlt", None)):
            u = getattr(j, "User", "") if j is not None else ""
            if u and not sv.get(u):
                sv[u] = getattr(j, "Server", "") or ""
        campos = {}
        ids_nuevos = sorted(set(e0.get("ids", [])) | mios)
        if ids_nuevos != sorted(e0.get("ids", [])) or sv != (e0.get("servers") or {}):
            campos.update(ids=ids_nuevos, servers=sv)
        if not e0.get("numero"):
            num = next((u for u, sv_ in sv.items() if sv_ in _SERVERS_NUMERO), "")
            if num:
                campos["numero"] = num
        if campos:
            _marcar_ban(gid, clave, **campos)
    except Exception as ex:
        print("Ban: no pude actualizar las identidades:", repr(ex)[:150], flush=True)
    try:
        _borrar(cli, origen.Chat, origen, message.Info.ID)
    except Exception:
        pass
    if _aviso_limitado(f"{gid}#ban#{clave}", 300):
        try:
            _expulsar(cli, origen.Chat, origen)
            _marcar_ban(gid, clave, estado="expulsado")
        except Exception as e:
            print("Ban: no pude volver a expulsar a", clave, "->", repr(e)[:200])
    return True


# ---------- filtro anti pornografia y gore (/nsfw) ----------
# Revisa fotos, videos (varios cuadros), stickers (fijos y animados), GIF y archivos
# de imagen/video mandados como documento por quien NO es admin. Si detecta porno o
# gore: borra el mensaje, expulsa a quien lo mando y lo anota como baneado.
# Los mensajes normales se revisan en segundo plano (no frenan el chat); si el mensaje
# trae un comando (/SV, /stk...) se revisa ANTES para no convertir el contenido en sticker.

NSFW_UMBRAL = float(os.environ.get("NSFW_UMBRAL", "0.60"))  # fotos y videos
NSFW_UMBRAL_STICKER = float(os.environ.get("NSFW_UMBRAL_STICKER", "0.40"))  # stickers: por ahi llega casi todo el porno
NSFW_UMBRAL_DIBUJO = float(os.environ.get("NSFW_UMBRAL_DIBUJO", "0.45"))  # caricaturas / anime / dibujos planos
NSFW_FUERTE = float(os.environ.get("NSFW_FUERTE", "0.80"))  # foto/video: una deteccion asi de segura basta para expulsar
NSFW_FUERTE_STICKER = float(os.environ.get("NSFW_FUERTE_STICKER", "0.65"))  # idem para stickers y dibujos
NSFW_CONFIRMAR = int(os.environ.get("NSFW_CONFIRMAR", "2"))  # cuadros "medios" que hacen falta para expulsar
NSFW_DUDOSOS_MAX = int(os.environ.get("NSFW_DUDOSOS_MAX", "2"))  # envios dudosos (solo se borran) antes de expulsar
NSFW_DUDOSOS_HORAS = int(os.environ.get("NSFW_DUDOSOS_HORAS", "24"))
NSFW_MAX_BYTES = 40 * 1024 * 1024  # archivos mas pesados que esto no se revisan
NSFW_CUADROS = 6  # cuadros que se revisan de un video o sticker animado
# Mosaico: ademas de la imagen entera se revisan 5 recortes que se solapan (esquinas y centro).
# El modelo trabaja a 320 px, asi que una parte pequena del cuerpo se le escapa; en un recorte se
# ve mas grande. Cuesta ~6 pasadas de ~30 ms por cuadro. NSFW_MOSAICO=0 lo apaga (servidor lento).
NSFW_MOSAICO = os.environ.get("NSFW_MOSAICO", "1") != "0"
NSFW_HILOS = int(os.environ.get("NSFW_HILOS", "2"))  # hilos de CPU que usa el detector

# Partes del cuerpo expuestas que cuentan como "pornografia":
#   clase -> (extra sobre el umbral, area minima del recuadro respecto a la imagen)
# Genitales/ano = muy fiable; pecho y gluteos dan mas falsos positivos (caricaturas,
# ropa ajustada, bebes), asi que exigen mas confianza y un recuadro mas grande.
_NSFW_REGLAS = {
    "FEMALE_GENITALIA_EXPOSED": (0.00, 0.010),
    "MALE_GENITALIA_EXPOSED": (0.00, 0.010),
    "ANUS_EXPOSED": (0.05, 0.010),
    "FEMALE_BREAST_EXPOSED": (0.10, 0.025),
    "BUTTOCKS_EXPOSED": (0.15, 0.030),
}
_NSFW_CLASES = set(_NSFW_REGLAS)
_NSFW_NOMBRES = {
    "FEMALE_GENITALIA_EXPOSED": "genitales femeninos",
    "MALE_GENITALIA_EXPOSED": "genitales masculinos",
    "ANUS_EXPOSED": "ano",
    "FEMALE_BREAST_EXPOSED": "pecho",
    "BUTTOCKS_EXPOSED": "gluteos",
}
# Enlaces a paginas porno / gore conocidas (se borran aunque no haya imagen)
_RE_NSFW_PORNO = re.compile(
    r"\b(?:pornhub|xvideos|xnxx|xhamster|redtube|youporn|spankbang|rule34|nhentai|hentaihaven)\.[a-z]{2,}",
    re.I,
)
_RE_NSFW_GORE = re.compile(r"\b(?:bestgore|kaotic|theync|crazyshit)\.[a-z]{2,}", re.I)

_NSFW_POOL = ThreadPoolExecutor(max_workers=3)
_NSFW_SEM = threading.Semaphore(2)  # analizar gasta CPU: pocos a la vez
_NSFW_CACHE = {}  # huella + modo ("n" detector / "l" liviano) -> veredicto | None
_NSFW_CACHE_LOCK = threading.Lock()
_NUDE = {"det": None, "fallo": False, "error": ""}
_NUDE_LOCK = threading.Lock()


NSFW_MIN_LIBRE_MB = int(os.environ.get("NSFW_MIN_LIBRE_MB", "250"))  # onnxruntime + numpy + modelo = ~140 MB (+ la descarga)
NSFW_MODELO_PAQUETE = "nudenet==3.4.2"  # solo se descarga (sin instalarlo) para sacarle el modelo 320n.onnx (12 MB)


def _hay_espacio(mb: int) -> bool:
    """True si de verdad se pueden escribir 'mb' megas aqui. En los paneles (Pterodactyl) el
    limite de disco es una cuota que shutil.disk_usage NO ve, asi que se prueba escribiendo."""
    ruta = os.path.join(os.getcwd(), ".prueba_espacio.tmp")
    try:
        bloque = b"\0" * (1024 * 1024)
        with open(ruta, "wb") as f:
            for _ in range(mb):
                f.write(bloque)
            f.flush()
            os.fsync(f.fileno())
        return True
    except OSError:
        return False
    finally:
        try:
            os.remove(ruta)
        except OSError:
            pass


def _tam_carpeta_mb(ruta: str) -> int:
    total = 0
    for base, _dirs, archivos in os.walk(ruta):
        for a in archivos:
            try:
                total += os.path.getsize(os.path.join(base, a))
            except OSError:
                pass
    return total // (1024 * 1024)


def _limpiar_cache_pip() -> None:
    """Borra las caches de pip (el arranque con 'pip install -r' las deja y llenan el disco)."""
    home = os.path.expanduser("~")
    for ruta in (os.path.join(home, ".cache", "pip"), os.path.join(os.getcwd(), ".cache", "pip")):
        try:
            if os.path.isdir(ruta):
                shutil.rmtree(ruta, ignore_errors=True)
        except Exception:
            pass


def _modulos_detector_ok() -> bool:
    """True si ya estan onnxruntime y numpy (lo unico que necesita el detector, sin OpenCV)."""
    try:
        import numpy  # noqa: F401
        import onnxruntime  # noqa: F401

        return True
    except Exception:
        return False


def _ruta_modelo() -> str:
    """Donde esta el modelo 320n.onnx (NSFW_MODELO, ./modelos/ o dentro del paquete nudenet si
    ya estaba instalado). Cadena vacia si no esta en ningun lado."""
    candidatos = [
        os.environ.get("NSFW_MODELO", ""),
        os.path.join(os.getcwd(), "modelos", "320n.onnx"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "modelos", "320n.onnx"),
    ]
    try:
        import importlib.util

        spec = importlib.util.find_spec("nudenet")  # no lo importa (importarlo carga OpenCV)
        for base in (spec.submodule_search_locations or []) if spec else []:
            candidatos.append(os.path.join(base, "320n.onnx"))
    except Exception:
        pass
    for c in candidatos:
        try:
            if c and os.path.isfile(c) and os.path.getsize(c) > 1_000_000:
                return c
        except OSError:
            pass
    return ""


def _pip_instalar(paquetes: list, entorno: dict) -> bool:
    """pip install de `paquetes` (en .local si existe, como hace el arranque del panel)."""
    base = [sys.executable, "-m", "pip", "install", "--quiet", "--no-cache-dir", *paquetes]
    prefijo = os.path.join(os.getcwd(), ".local")
    if os.path.isdir(prefijo):
        intentos = [["--prefix", prefijo]]
    else:
        intentos = [[], ["--break-system-packages"], ["--user"]]
    for extra in intentos:
        try:
            r = subprocess.run(base + extra, capture_output=True, text=True, timeout=900, env=entorno)
        except Exception as e:
            print("Filtro NSFW: pip fallo:", repr(e)[:200], flush=True)
            return False
        if r.returncode == 0:
            for sp in glob.glob(os.path.join(prefijo, "lib", "python*", "site-packages")):
                if sp not in sys.path:
                    sys.path.append(sp)
            return True
        salida = (r.stderr or r.stdout)
        print("Filtro NSFW: pip", " ".join(extra), "->", salida[-300:], flush=True)
        if "No space left" in salida:
            print("Filtro NSFW: sin espacio incluso usando una carpeta propia. "
                  "Amplia el disco en el panel y usa /nsfw reintentar. Sigo en modo LIVIANO.", flush=True)
            return False  # con otro intento pasaria lo mismo
    return False


def _descargar_modelo(entorno: dict) -> bool:
    """Baja el paquete nudenet SIN sus dependencias (12 MB) y le saca el modelo 320n.onnx."""
    carpeta = os.path.join(os.getcwd(), "modelos")
    destino = os.path.join(carpeta, "320n.onnx")
    tmp_dl = os.path.join(os.getcwd(), ".tmp_pip", "modelo")
    os.makedirs(tmp_dl, exist_ok=True)
    try:
        r = subprocess.run(
            [sys.executable, "-m", "pip", "download", "--quiet", "--no-cache-dir", "--no-deps",
             "--only-binary=:all:", "-d", tmp_dl, NSFW_MODELO_PAQUETE],
            capture_output=True, text=True, timeout=900, env=entorno)
        if r.returncode != 0:
            print("Filtro NSFW: no pude bajar el modelo ->", (r.stderr or r.stdout)[-300:], flush=True)
            return False
        ruedas = glob.glob(os.path.join(tmp_dl, "*.whl"))
        if not ruedas:
            return False
        with zipfile.ZipFile(ruedas[0]) as z:
            miembro = next((n for n in z.namelist() if n.endswith("320n.onnx")), None)
            if not miembro:
                print("Filtro NSFW: el paquete no trae el modelo 320n.onnx", flush=True)
                return False
            os.makedirs(carpeta, exist_ok=True)
            parcial = destino + ".part"
            with z.open(miembro) as origen, open(parcial, "wb") as f:
                shutil.copyfileobj(origen, f)
            os.replace(parcial, destino)
        return True
    except Exception as e:
        print("Filtro NSFW: fallo al preparar el modelo:", repr(e)[:200], flush=True)
        return False
    finally:
        shutil.rmtree(tmp_dl, ignore_errors=True)


def _instalar_detector() -> bool:
    """Deja listos onnxruntime + numpy + el modelo (~140 MB en total, SIN OpenCV ni el paquete
    nudenet completo). Solo se intenta una vez por arranque (o con /nsfw reintentar)."""
    faltan_modulos = not _modulos_detector_ok()
    falta_modelo = not _ruta_modelo()
    if not faltan_modulos and not falta_modelo:
        return True
    if os.environ.get("NSFW_AUTOINSTALAR", "1") == "0":
        print("Filtro NSFW: autoinstalacion desactivada (NSFW_AUTOINSTALAR=0).", flush=True)
        return False
    _limpiar_cache_pip()
    necesito = NSFW_MIN_LIBRE_MB if faltan_modulos else 40
    if not _hay_espacio(necesito):
        usos = []
        for nombre in (STICKERS_DIR if "STICKERS_DIR" in globals() else "stickers_guardados", ".local", ".cache"):
            if os.path.isdir(nombre):
                usos.append(f"{nombre}: {_tam_carpeta_mb(nombre)} MB")
        print(f"Filtro NSFW: no hay ~{necesito} MB libres en el disco del servidor, "
              "asi que NO instalo el detector. Amplia el disco en el panel o libera espacio "
              "(" + (", ".join(usos) or "revisa tus archivos") + ") y escribe /nsfw reintentar. "
              "Mientras tanto uso el modo LIVIANO (basico, sin instalar nada).", flush=True)
        return False
    # El "No space left" de pip suele venir de /tmp (en estos hostings es chiquito), no de tu
    # disco: por eso pip trabaja en una carpeta propia dentro del bot.
    tmp_pip = os.path.join(os.getcwd(), ".tmp_pip")
    os.makedirs(tmp_pip, exist_ok=True)
    entorno = dict(os.environ, TMPDIR=tmp_pip, PIP_NO_CACHE_DIR="1", PIP_DISABLE_PIP_VERSION_CHECK="1")
    try:
        if faltan_modulos:
            print("Filtro NSFW: instalando onnxruntime y numpy (~130 MB, sin OpenCV)...", flush=True)
            if not _pip_instalar(["numpy", "onnxruntime"], entorno):
                return False
            import importlib

            importlib.invalidate_caches()
        if falta_modelo:
            print("Filtro NSFW: descargando el modelo de deteccion (12 MB)...", flush=True)
            if not _descargar_modelo(entorno):
                return False
        return _modulos_detector_ok() and bool(_ruta_modelo())
    finally:
        shutil.rmtree(tmp_pip, ignore_errors=True)


_NSFW_ETIQUETAS = [  # orden de las 18 clases del modelo NudeNet 320n
    "FEMALE_GENITALIA_COVERED", "FACE_FEMALE", "BUTTOCKS_EXPOSED", "FEMALE_BREAST_EXPOSED",
    "FEMALE_GENITALIA_EXPOSED", "MALE_BREAST_EXPOSED", "ANUS_EXPOSED", "FEET_EXPOSED",
    "BELLY_COVERED", "FEET_COVERED", "ARMPITS_COVERED", "ARMPITS_EXPOSED", "FACE_MALE",
    "BELLY_EXPOSED", "MALE_GENITALIA_EXPOSED", "ANUS_COVERED", "FEMALE_BREAST_COVERED",
    "BUTTOCKS_COVERED",
]


class _DetectorNSFW:
    """El modelo de NudeNet (320n) SIN OpenCV: solo onnxruntime + numpy + Pillow.
    Diferencias con el paquete nudenet (y por que detecta mas):
      - Entrega los colores en orden RGB. nudenet, cuando se le pasa un ARCHIVO, los entrega
        al reves (BGR): la piel se ve azulada y la confianza baja (una cara: 0.73 en vez de 0.82).
      - Mira cada clase por separado. nudenet solo se queda con la clase mas probable de cada
        zona, asi que un 'pecho expuesto' de 0.45 se perdia si 'pecho tapado' sacaba 0.50.
      - Puede revisar la imagen entera y ademas recortes (mosaico)."""

    def __init__(self, modelo: str):
        import numpy as np
        import onnxruntime as ort

        self.np = np
        opciones = ort.SessionOptions()
        opciones.intra_op_num_threads = max(1, NSFW_HILOS)
        self.sesion = ort.InferenceSession(modelo, sess_options=opciones,
                                           providers=["CPUExecutionProvider"])
        self.entrada = self.sesion.get_inputs()[0].name
        self.n = 320

    def _tensor(self, im):
        np = self.np
        n = self.n
        im = im.convert("RGB")
        w, h = im.size
        if max(w, h) > 1280:  # por seguridad: nunca trabajar con imagenes enormes
            im.thumbnail((1280, 1280))
            w, h = im.size
        lado = max(w, h)
        cuadro = np.zeros((lado, lado, 3), np.float32)  # relleno negro abajo/derecha (como nudenet)
        cuadro[:h, :w] = np.asarray(im, dtype=np.float32)
        if lado != n:  # bilineal sin suavizado, igual que cv2.INTER_LINEAR
            c = np.clip((np.arange(n, dtype=np.float32) + 0.5) * (lado / n) - 0.5, 0, lado - 1)
            i0 = np.floor(c).astype(np.int64)
            i1 = np.minimum(i0 + 1, lado - 1)
            f = (c - i0).astype(np.float32)
            cuadro = cuadro[i0] * (1 - f)[:, None, None] + cuadro[i1] * f[:, None, None]
            cuadro = cuadro[:, i0] * (1 - f)[None, :, None] + cuadro[:, i1] * f[None, :, None]
        tensor = (cuadro / 255.0).transpose(2, 0, 1)[None].astype(np.float32)
        return tensor, lado / n, w, h

    def detectar(self, im, clases=None, piso=0.20, iou=0.45):
        """Lista de {"class", "score", "box": [x, y, ancho, alto]} (en pixeles de `im`).
        `clases`: nombres a devolver (None = todas). Supresion de duplicados por clase."""
        np = self.np
        tensor, esc, w, h = self._tensor(im)
        salida = self.sesion.run(None, {self.entrada: tensor})[0]
        p = np.asarray(salida[0]).T  # una fila por zona: [cx, cy, ancho, alto, 18 puntajes]
        res = []
        for idx, nombre in enumerate(_NSFW_ETIQUETAS):
            if clases is not None and nombre not in clases:
                continue
            s = p[:, 4 + idx].copy()
            ok = np.nonzero(s >= piso)[0]
            if not len(ok):
                continue
            s = s[ok]
            cx, cy, bw, bh = p[ok, 0], p[ok, 1], p[ok, 2], p[ok, 3]
            x1 = np.clip((cx - bw / 2) * esc, 0, w)
            y1 = np.clip((cy - bh / 2) * esc, 0, h)
            x2 = np.clip((cx + bw / 2) * esc, 0, w)
            y2 = np.clip((cy + bh / 2) * esc, 0, h)
            area = (x2 - x1) * (y2 - y1)
            for i in np.argsort(-s):
                if s[i] < 0:  # ya cubierta por otra deteccion mejor
                    continue
                res.append({"class": nombre, "score": float(s[i]),
                            "box": [int(x1[i]), int(y1[i]), int(x2[i] - x1[i]), int(y2[i] - y1[i])]})
                inter = (np.maximum(0, np.minimum(x2[i], x2) - np.maximum(x1[i], x1))
                         * np.maximum(0, np.minimum(y2[i], y2) - np.maximum(y1[i], y1)))
                s[inter / np.maximum(area[i] + area - inter, 1e-6) > iou] = -1
        return res

    def detectar_mosaico(self, im, clases=None, mosaico=True):
        """Detecta en la imagen entera y, ademas, en 5 recortes que se solapan (cada recorte se
        ve mas grande para el modelo). Las cajas quedan en coordenadas de la imagen entera."""
        w, h = im.size
        res = self.detectar(im, clases)
        if not mosaico or min(w, h) < 160:
            return res
        cw, ch = int(w * 0.6), int(h * 0.6)
        ox, oy = w - cw, h - ch
        for x, y in ((0, 0), (ox, 0), (0, oy), (ox, oy), (ox // 2, oy // 2)):
            for d in self.detectar(im.crop((x, y, x + cw, y + ch)), clases):
                bx, by, bw, bh = d["box"]
                d["box"] = [bx + x, by + y, bw, bh]
                res.append(d)
        return res


def _cargar_detector():
    """Carga el detector (instalando lo que falte). Lanza excepcion si no se puede."""
    if not (_modulos_detector_ok() and _ruta_modelo()):
        if not _instalar_detector():
            raise RuntimeError("faltan onnxruntime/numpy o el modelo y no se pudieron instalar")
    det = _DetectorNSFW(_ruta_modelo())
    from PIL import Image

    det.detectar(Image.new("RGB", (320, 320), (127, 127, 127)))  # prueba: que de verdad corra
    return det


def _nsfw_estado_detector() -> str:
    """Una linea que dice si el detector de imagenes esta funcionando."""
    if _NUDE["det"] is not None:
        return ("Detector de imagenes: ACTIVO (NudeNet 320n" + (" + mosaico" if NSFW_MOSAICO else "")
                + "). Revisa fotos, videos y stickers. Tambien borro enlaces porno/gore.")
    if _NUDE["fallo"]:
        return ("Detector de imagenes: MODO LIVIANO (no se pudo cargar NudeNet"
                + (f": {_NUDE['error']}" if _NUDE["error"] else "")
                + "). Solo detecta imagenes y stickers que son casi todo piel"
                + (" y expulsa" if NSFW_LIVIANO_EXPULSAR else " y solo borra el mensaje, no expulsa")
                + ". Libera ~250 MB de disco y escribe /nsfw reintentar. Tambien borro enlaces porno/gore.")
    return "Detector de imagenes: cargando, vuelve a preguntar en un minuto."


def _nudenet():
    """Detector local (se carga la primera vez). None si no se pudo instalar/cargar."""
    with _NUDE_LOCK:
        if _NUDE["det"] is None and not _NUDE["fallo"]:
            try:
                _NUDE["det"] = _cargar_detector()
                print("Filtro NSFW: detector cargado "
                      f"(fotos {NSFW_UMBRAL}, stickers {NSFW_UMBRAL_STICKER}, dibujos {NSFW_UMBRAL_DIBUJO}, "
                      f"mosaico {'si' if NSFW_MOSAICO else 'no'})", flush=True)
            except Exception as e:
                _NUDE["fallo"] = True
                _NUDE["error"] = (str(e) or type(e).__name__)[:120]
                print("Filtro NSFW: no pude cargar el detector:", repr(e)[:200], flush=True)
        return _NUDE["det"]


# --- Modo LIVIANO: sin NudeNet, solo con Pillow (ya instalado, 0 MB extra) ---
# Mide cuanta piel hay en la imagen. Es un detector basico: puede equivocarse con fotos
# de cerca de una cara, playa o desierto, por eso en este modo SOLO borra el mensaje
# (no expulsa) salvo que pongas NSFW_LIVIANO_EXPULSAR=1.
NSFW_LIVIANO_UMBRAL = float(os.environ.get("NSFW_LIVIANO_UMBRAL", "0.60"))
NSFW_LIVIANO_STICKER = float(os.environ.get("NSFW_LIVIANO_STICKER", "0.75"))  # stickers: mas estricto
NSFW_LIVIANO_EXPULSAR = os.environ.get("NSFW_LIVIANO_EXPULSAR", "0") == "1"
_MOTIVO_BASICO = "pornografia (deteccion basica)"


def _nsfw_piel(ruta: str, umbral: float = None) -> bool:
    """True si la imagen es casi toda piel (deteccion basica, solo Pillow)."""
    from PIL import Image

    if umbral is None:
        umbral = NSFW_LIVIANO_UMBRAL

    with Image.open(ruta) as im:
        im = im.convert("RGB")
        im.thumbnail((80, 80))
        w, h = im.size
        px = im.load()
    piel = [[False] * w for _ in range(h)]
    total = w * h
    n = 0
    for y in range(h):
        fila = piel[y]
        for x in range(w):
            r, g, b = px[x, y]
            if not (r > 95 and g > 40 and b > 20 and r > g and r > b
                    and (max(r, g, b) - min(r, g, b)) > 15 and abs(r - g) > 15):
                continue
            cb = 128 - 0.168736 * r - 0.331264 * g + 0.5 * b
            cr = 128 + 0.5 * r - 0.418688 * g - 0.081312 * b
            if 77 <= cb <= 127 and 133 <= cr <= 173:
                fila[x] = True
                n += 1
    if total == 0 or n / total < umbral:
        return False
    # la mayor mancha de piel tambien tiene que ser grande (no piel dispersa)
    visto = [[False] * w for _ in range(h)]
    mayor = 0
    for y in range(h):
        for x in range(w):
            if not piel[y][x] or visto[y][x]:
                continue
            pila = [(x, y)]
            visto[y][x] = True
            tam = 0
            while pila:
                cx, cy = pila.pop()
                tam += 1
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if 0 <= nx < w and 0 <= ny < h and piel[ny][nx] and not visto[ny][nx]:
                        visto[ny][nx] = True
                        pila.append((nx, ny))
            mayor = max(mayor, tam)
    return mayor / total >= umbral * 0.8


def _es_dibujo(im, minimo: float = 0.80) -> bool:
    """True si la imagen parece caricatura, emoji o dibujo plano (pocos colores que
    dominan casi todo: `minimo` = parte de la imagen que cubren los 12 colores mas comunes).
    NudeNet se entrena con fotos reales y se confunde con esto, asi que a los dibujos
    se les exige otro umbral."""
    try:
        pq = im.convert("RGB")
        pq.thumbnail((96, 96))
        raw = pq.tobytes()
        total = len(raw) // 3
        if not total:
            return False
        cont = {}
        for i in range(0, total * 3, 3):
            k = (raw[i] >> 4, raw[i + 1] >> 4, raw[i + 2] >> 4)
            cont[k] = cont.get(k, 0) + 1
        return sum(sorted(cont.values(), reverse=True)[:12]) / total >= minimo
    except Exception:
        return False


def _nsfw_cuadro_liviano(ruta: str, tipo: str) -> dict:
    """Sin detector: solo se mide cuanta piel hay. Los dibujos planos y emojis se saltan, y a un
    sticker se le exige casi todo piel (un meme con una cara de cerca no es porno)."""
    try:
        umbral = NSFW_LIVIANO_UMBRAL
        if tipo == "sticker":
            from PIL import Image

            with Image.open(ruta) as im:
                if _es_dibujo(im, 0.92):  # solo se salta el arte realmente plano (emoji, caricatura)
                    return {"nivel": None}
            umbral = NSFW_LIVIANO_STICKER
        return {"nivel": "basico"} if _nsfw_piel(ruta, umbral) else {"nivel": None}
    except Exception:
        return {"nivel": None}


def _nsfw_cuadro(ruta: str, tipo: str = "imagen") -> dict:
    """Revisa un JPG. Devuelve {"nivel": None|"medio"|"fuerte"|"basico", "clase", "score", "dibujo",
    "partes", "detalle"}. "detalle" tiene, por parte del cuerpo, el mejor puntaje visto y el minimo
    que se le exigia (sirve para /nsfw probar y para el registro de la consola).
    Un sticker o dibujo usa umbrales propios mas bajos: el porno llega sobre todo en stickers."""
    det = _nudenet()
    if det is None:
        return _nsfw_cuadro_liviano(ruta, tipo)

    try:
        from PIL import Image

        im = Image.open(ruta)
        im.load()
    except Exception as e:
        print("NSFW: no pude abrir el cuadro:", repr(e)[:120], flush=True)
        return {"nivel": None}
    W, H = im.size
    dibujo = _es_dibujo(im)
    es_sticker = tipo == "sticker"
    base = NSFW_UMBRAL_DIBUJO if dibujo else (NSFW_UMBRAL_STICKER if es_sticker else NSFW_UMBRAL)
    minimo_fuerte = NSFW_FUERTE_STICKER if (dibujo or es_sticker) else NSFW_FUERTE

    detalle = {}  # parte -> {"score": mejor puntaje visto, "minimo": lo que se exigia}
    validas = {}  # parte -> puntaje, solo las que pasan el umbral y el tamano minimo
    for d in det.detectar_mosaico(im, _NSFW_CLASES, NSFW_MOSAICO):
        clase = d.get("class")
        regla = _NSFW_REGLAS.get(clase)
        if not regla:
            continue
        score = float(d.get("score", 0))
        extra, area_min = regla
        minimo = min(0.97, base + extra)
        e = detalle.setdefault(clase, {"score": 0.0, "minimo": round(minimo, 2)})
        e["score"] = max(e["score"], round(score, 3))
        if score < minimo:
            continue
        box = d.get("box") or []
        if W and H and len(box) == 4 and (box[2] * box[3]) / float(W * H) < area_min:
            continue  # recuadro diminuto: casi siempre ruido
        if score > validas.get(clase, 0):
            validas[clase] = round(score, 3)
    if not validas:
        return {"nivel": None, "dibujo": dibujo, "detalle": detalle}
    clase, score = max(validas.items(), key=lambda kv: kv[1])
    # una deteccion muy segura, o DOS partes distintas a la vez (pecho + gluteos, etc.), es fuerte
    fuerte = score >= minimo_fuerte or len(validas) >= 2
    return {"nivel": "fuerte" if fuerte else "medio", "clase": clase, "score": score,
            "dibujo": dibujo, "partes": len(validas), "detalle": detalle}


def _nsfw_mejores(frames: list) -> dict:
    """parte -> (mejor puntaje, minimo exigido) sobre todos los cuadros revisados."""
    mejores = {}
    for f in frames:
        for clase, e in (f.get("detalle") or {}).items():
            if clase not in mejores or e["score"] > mejores[clase][0]:
                mejores[clase] = (e["score"], e["minimo"])
    return mejores


def _nsfw_resumen(frames: list) -> str:
    m = _nsfw_mejores(frames)
    if not m:
        return "ninguna parte del cuerpo detectada"
    return ", ".join(f"{_NSFW_NOMBRES.get(c, c)} {s:.2f} (minimo {mn:.2f})"
                     for c, (s, mn) in sorted(m.items(), key=lambda kv: -kv[1][0]))


def _nsfw_veredicto(frames: list):
    """Junta lo de todos los cuadros.
    - ban:    una deteccion fuerte, o NSFW_CONFIRMAR cuadros medios -> borra y expulsa
    - borrar: una sola deteccion media (dudoso) -> solo borra; si reincide, expulsa."""
    fuertes = [f for f in frames if f.get("nivel") == "fuerte"]
    medios = [f for f in frames if f.get("nivel") == "medio"]
    basicos = [f for f in frames if f.get("nivel") == "basico"]
    if fuertes or len(medios) >= NSFW_CONFIRMAR:
        mejor = max(fuertes + medios, key=lambda f: f.get("score", 0))
        return {"accion": "ban", "motivo": "pornografia", "clase": mejor.get("clase", ""),
                "score": mejor.get("score", 0), "dibujo": bool(mejor.get("dibujo")),
                "cuadros": len(fuertes) + len(medios)}
    if medios:
        m = medios[0]
        return {"accion": "borrar", "motivo": "pornografia", "clase": m.get("clase", ""),
                "score": m.get("score", 0), "dibujo": bool(m.get("dibujo")), "cuadros": 1}
    if basicos:
        return {"accion": "ban" if NSFW_LIVIANO_EXPULSAR else "borrar", "motivo": _MOTIVO_BASICO,
                "clase": "piel", "score": 0, "dibujo": False, "cuadros": len(basicos)}
    return None


def _nsfw_cuadros(ruta: str, tipo: str, tmp: str) -> list:
    """Saca algunos cuadros JPG del archivo para analizarlos."""
    salidas = []
    if tipo == "video":
        dur = _duracion(ruta)
        if dur > 2:
            tiempos = [dur * f for f in (0.08, 0.25, 0.42, 0.58, 0.75, 0.92)][:NSFW_CUADROS]
        elif dur > 0.4:
            tiempos = [0.0, dur / 2]
        else:
            tiempos = [0.0]
        for i, t in enumerate(tiempos):
            out = os.path.join(tmp, f"cuadro{i}.jpg")
            try:
                _ffmpeg(["-ss", f"{t:.2f}", "-i", ruta, "-frames:v", "1",
                         "-vf", "scale='min(640,iw)':-2", "-q:v", "3", out])
            except subprocess.CalledProcessError:
                continue
            if os.path.exists(out) and os.path.getsize(out) > 0:
                salidas.append(out)
        return salidas

    from PIL import Image  # imagen y sticker (fijo o animado)

    try:
        im = Image.open(ruta)
    except Exception as e:
        print("NSFW: no pude abrir la imagen:", repr(e)[:150], flush=True)
        return []
    with im:
        n = getattr(im, "n_frames", 1)
        if n > 1:
            pasos = min(NSFW_CUADROS, n)
            indices = sorted({round(i * (n - 1) / (pasos - 1)) for i in range(pasos)})
        else:
            indices = [0]
        for i, idx in enumerate(indices):
            try:
                im.seek(idx)
                fr = im.convert("RGBA")
            except Exception:
                break
            alfa = fr.getchannel("A")
            caja = alfa.getbbox()
            # los stickers traen mucho margen transparente: se recorta a lo dibujado
            if caja and (caja[2] - caja[0]) >= 32 and (caja[3] - caja[1]) >= 32:
                fr = fr.crop(caja)
                alfa = alfa.crop(caja)
            fondo = Image.new("RGB", fr.size, (127, 127, 127))  # lo transparente queda gris
            fondo.paste(fr, mask=alfa)
            fondo.thumbnail((640, 640))
            out = os.path.join(tmp, f"cuadro{i}.jpg")
            fondo.save(out, "JPEG", quality=88)
            salidas.append(out)
    return salidas


_ENVOLTORIOS = ("ephemeralMessage", "viewOnceMessage", "viewOnceMessageV2", "viewOnceMessageV2Extension",
                "documentWithCaptionMessage", "deviceSentMessage", "lottieStickerMessage", "editedMessage")


def _desenvolver(msg):
    """El mensaje real dentro de los envoltorios de WhatsApp (mensajes temporales, 'ver una sola
    vez', documento con texto...). Si no esta desenvuelto, ni se ve el sticker ni se puede bajar."""
    for _ in range(4):
        for campo in _ENVOLTORIOS:
            try:
                if msg.HasField(campo):
                    interno = getattr(msg, campo).message
                    if interno is not None and interno.ByteSize():
                        msg = interno
                        break
            except Exception:
                continue
        else:
            return msg
    return msg


def _tipo_nsfw(msg):
    """(tipo, submensaje) si el mensaje trae imagen, video, sticker o documento visual."""
    for campo in ("imageMessage", "videoMessage", "stickerMessage", "documentMessage"):
        try:
            if not msg.HasField(campo):
                continue
        except Exception:
            continue
        tipo = _pieza(msg)
        if tipo in ("imagen", "video", "sticker"):
            return tipo, getattr(msg, campo)
        return None, None
    return None, None


def _nsfw_revisar_bytes(datos: bytes, tipo: str):
    """Analiza un archivo ya descargado. Devuelve (veredicto o None, lista de cuadros revisados)."""
    with tempfile.TemporaryDirectory() as tmp:
        ruta = os.path.join(tmp, "m")
        with open(ruta, "wb") as f:
            f.write(datos)
        frames = []
        for cuadro in _nsfw_cuadros(ruta, tipo, tmp):
            r = _nsfw_cuadro(cuadro, tipo)
            frames.append(r)
            if r.get("nivel") == "fuerte":
                break
        return _nsfw_veredicto(frames), frames


def _nsfw_analizar(cli, msg, tipo, sub):
    """Descarga el archivo y lo revisa. Devuelve el veredicto (dict) o None si esta limpio."""
    huella = ""
    try:
        h = getattr(sub, "fileSHA256", b"")
        huella = bytes(h).hex() if h else ""
    except Exception:
        pass
    if huella:
        if huella in DB.get("nsfw_ok", {}):  # un admin ya dijo que este archivo es inocente
            return None
        modo = "n" if _NUDE["det"] is not None else "l"
        with _NSFW_CACHE_LOCK:
            if huella + modo in _NSFW_CACHE:
                v = _NSFW_CACHE[huella + modo]
                return dict(v) if v else None
    try:
        if int(getattr(sub, "fileLength", 0) or 0) > NSFW_MAX_BYTES:
            return None
    except Exception:
        pass

    t0 = time.time()
    with _NSFW_SEM:
        datos = cli.download_any(msg)
        if not datos or len(datos) > NSFW_MAX_BYTES:
            print(f"NSFW: no pude descargar el {tipo} para revisarlo", flush=True)
            return None
        veredicto, frames = _nsfw_revisar_bytes(datos, tipo)
    ms = int((time.time() - t0) * 1000)
    modo = "n" if _NUDE["det"] is not None else "l"  # con que detector se reviso de verdad
    motor = "NudeNet" if modo == "n" else "modo liviano"
    if not frames:
        # no se pudo ni sacar un cuadro: no se sabe si es porno, y no se guarda como "limpio"
        print(f"NSFW: no pude sacar cuadros de un {tipo} ({len(datos)} bytes): sin revisar", flush=True)
        return None
    if veredicto:
        print(f"NSFW: {tipo} DETECTADO ({motor}, {ms} ms): {veredicto.get('clase')} "
              f"{veredicto.get('score')} -> {veredicto.get('accion')}", flush=True)
    else:
        print(f"NSFW: {tipo} limpio ({motor}, {len(frames)} cuadros, {ms} ms): {_nsfw_resumen(frames)}",
              flush=True)
    if veredicto:
        veredicto.update(huella=huella, tipo=tipo)
    if huella:
        with _NSFW_CACHE_LOCK:
            if len(_NSFW_CACHE) > 500:
                _NSFW_CACHE.clear()
            _NSFW_CACHE[huella + modo] = veredicto
    return dict(veredicto) if veredicto else None


# ---------- registro de detecciones, dudosos y falsos positivos ----------

def _nsfw_log_agregar(**datos) -> int:
    """Guarda (solo datos, nunca la imagen) cada deteccion para poder revisar errores."""
    with _DB_LOCK:
        n = int(DB.get("nsfw_log_n", 0)) + 1
        DB["nsfw_log_n"] = n
        lista = DB.setdefault("nsfw_log", [])
        lista.append({"id": n, "ts": time.time(), "fecha": datetime.now().strftime("%Y-%m-%d %H:%M"), **datos})
        del lista[:-300]
    _guardar_db()
    return n


def _nsfw_log_set(log_id: int, **campos):
    with _DB_LOCK:
        for e in DB.get("nsfw_log", []):
            if e.get("id") == log_id:
                e.update(campos)
                break
    _guardar_db()


def _sumar_dudoso(gid: str, usuario: str) -> int:
    ahora = time.time()
    ventana = NSFW_DUDOSOS_HORAS * 3600
    with _DB_LOCK:
        g = DB.setdefault("nsfw_dudosos", {}).setdefault(gid, {})
        lista = [t for t in g.get(usuario, []) if ahora - t < ventana]
        lista.append(ahora)
        g[usuario] = lista
        n = len(lista)
    _guardar_db()
    return n


def _nsfw_permitir_huella(huella: str):
    """Este archivo ya no se vuelve a marcar nunca (falso positivo confirmado)."""
    if not huella:
        return
    with _DB_LOCK:
        ok = DB.setdefault("nsfw_ok", {})
        ok[huella] = datetime.now().strftime("%Y-%m-%d %H:%M")
        while len(ok) > 3000:
            ok.pop(next(iter(ok)))
    with _NSFW_CACHE_LOCK:
        for modo in ("n", "l"):
            _NSFW_CACHE.pop(huella + modo, None)
    _guardar_db()


def _nsfw_sancionar(cli, message, origen, motivo: str, accion: str = "ban", detalle: dict = None):
    """Borra el mensaje. Segun `accion`: solo avisa ('borrar') o ademas expulsa y anota
    como baneado ('ban'). Un envio dudoso que se repite sube a ban."""
    detalle = detalle or {}
    chat = origen.Chat
    gid = _jid_str(chat)
    usuario = origen.Sender.User
    nombre = str(getattr(message.Info, "Pushname", "") or "")
    try:
        _borrar(cli, chat, origen, message.Info.ID)
        print("NSFW: borre", motivo, "en", gid, "de", _jid_str(origen.Sender), flush=True)
    except Exception as e:
        print("NSFW: no pude borrar (el bot es admin?):", repr(e)[:200], flush=True)
        if _aviso_limitado(gid + "#admin-nsfw", 600):
            cli.send_message(chat, f"Detecte contenido de {motivo} pero no pude borrarlo. Necesito ser admin del grupo.")

    # si el mismo usuario manda varios de golpe, solo se expulsa/avisa una vez
    if not _aviso_limitado(f"{gid}#{usuario}#nsfw-kick", 30):
        return

    escalado = False
    if accion == "borrar" and motivo != _MOTIVO_BASICO:
        if _sumar_dudoso(gid, usuario) >= NSFW_DUDOSOS_MAX:
            accion, escalado = "ban", True

    log_id = _nsfw_log_agregar(
        gid=gid, usuario=usuario, nombre=nombre, tipo=detalle.get("tipo", ""), motivo=motivo,
        accion=accion, clase=detalle.get("clase", ""), score=detalle.get("score", 0),
        dibujo=bool(detalle.get("dibujo")), huella=detalle.get("huella", ""), estado="",
    )

    if accion == "borrar":
        try:
            if motivo == _MOTIVO_BASICO:
                txt = f"@{usuario} se borro tu mensaje por posible contenido para adultos."
            else:
                txt = (f"@{usuario} se borro tu mensaje por posible contenido para adultos. "
                       "Si fue un error, avisa a un admin.")
            cli.send_message(chat, _msg_con_mencion(message, txt, [origen.Sender]))
        except Exception:
            pass
        _nsfw_log_set(log_id, estado="solo borrado")
        return

    # ---- ban: primero se ANOTA (con numero y LID) y despues se expulsa ----
    ident = _identidades(cli, chat, origen.Sender,
                         jids=[origen.Sender, getattr(origen, "SenderAlt", None)])
    clave = _registrar_ban(
        gid, ident, f"contenido de {motivo}" + (" (reincidente)" if escalado else ""),
        "filtro nsfw", nombre, "nsfw", "pendiente", detalle.get("huella", ""), log_id)
    try:
        _expulsar(cli, chat, origen)
        estado = "expulsado"
    except Exception as e:
        estado = "fallo_expulsion"
        print("NSFW: no pude expulsar:", repr(e)[:300], flush=True)
    if clave:
        _marcar_ban(gid, clave, estado=estado)
    quien = _numero_visible(clave, DB.get("baneados", {}).get(gid, {}).get(clave, {})) if clave else usuario
    _nsfw_log_set(log_id, estado=estado, quien=quien, clave_ban=clave)

    if estado == "expulsado":
        txt = (f"@{usuario} fue expulsado por enviar contenido de {motivo}.\n"
               "Si fue un error, un admin puede escribir /nsfw falso")
    else:
        txt = (f"@{usuario} mando contenido de {motivo} pero no pude expulsarlo. "
               "El bot tiene que ser admin del grupo. Queda anotado y si escribe se le borra todo.")
    cli.send_message(chat, _msg_con_mencion(message, txt, [origen.Sender]))


def _nsfw_tarea(cli, message, msg, tipo, sub):
    """Version en segundo plano: nunca debe romper nada."""
    try:
        v = _nsfw_analizar(cli, msg, tipo, sub)
        if v:
            _nsfw_sancionar(cli, message, message.Info.MessageSource, v["motivo"], v["accion"], v)
    except Exception:
        print("ERROR en el filtro NSFW:")
        traceback.print_exc()


def _nsfw_revisar(cli, message, msg, texto) -> bool:
    """True si el mensaje se borro por porno/gore (y no hay que procesarlo mas)."""
    origen = message.Info.MessageSource
    if not origen.IsGroup or origen.IsFromMe:
        return False
    chat = origen.Chat
    gid = _jid_str(chat)
    if gid in DB.get("nsfw_off", {}):  # activo por defecto; solo se apaga con /nsfw off
        return False

    motivo_txt = None
    if texto:
        if _RE_NSFW_PORNO.search(texto):
            motivo_txt = "pornografia"
        elif _RE_NSFW_GORE.search(texto):
            motivo_txt = "gore"
    msg = _desenvolver(msg)  # mensajes temporales / ver una vez / documento con texto
    tipo, sub = _tipo_nsfw(msg)
    if not motivo_txt and not tipo:
        return False

    # Los admins pueden mandar lo que quieran. Si no se sabe, no se toca a nadie.
    if _es_admin(cli, chat, origen, duda=True):
        if tipo:
            print("NSFW: no reviso un", tipo, "de", _jid_str(origen.Sender),
                  "porque es admin (o no pude leer los admins del grupo)", flush=True)
        return False

    if motivo_txt:
        _nsfw_sancionar(cli, message, origen, motivo_txt, "ban", {"tipo": "enlace"})
        return True

    urgente = texto.startswith(("/", "!")) or (gid, _jid_str(origen.Sender)) in _ADD
    if urgente:
        try:
            v = _nsfw_analizar(cli, msg, tipo, sub)
        except Exception:
            print("ERROR en el filtro NSFW:")
            traceback.print_exc()
            return False
        if v:
            _nsfw_sancionar(cli, message, origen, v["motivo"], v["accion"], v)
            return True
        return False

    _NSFW_POOL.submit(_nsfw_tarea, cli, message, msg, tipo, sub)
    return False


def _nsfw_probar(cli, message, chat, q, tipo):
    """/nsfw probar: pasa por el filtro el archivo al que se respondio y explica que vio, con
    los puntajes. No borra ni expulsa a nadie. Sirve para saber por que algo se escapo."""
    try:
        t0 = time.time()
        with _NSFW_SEM:
            datos = cli.download_any(q)
            if not datos:
                raise RuntimeError("no pude descargar el archivo")
            veredicto, frames = _nsfw_revisar_bytes(datos, tipo)
        seg = time.time() - t0
        lineas = [f"Prueba del filtro: {tipo}, {len(frames)} cuadro(s), {seg:.1f} s", _nsfw_estado_detector()]
        if not frames:
            lineas.append("No pude sacar ningun cuadro de ese archivo, asi que no se puede revisar.")
        elif veredicto is None:
            lineas.append("Resultado: LIMPIO, no lo habria borrado.")
        elif veredicto.get("accion") == "ban":
            lineas.append("Resultado: LO HABRIA BORRADO Y EXPULSADO a quien lo mando.")
        else:
            lineas.append("Resultado: LO HABRIA BORRADO (dudoso; expulsa si reincide).")
        if _NUDE["det"] is not None and frames:
            lineas.append("Partes del cuerpo (mejor puntaje de todos los cuadros / minimo para contar):")
            mejores = _nsfw_mejores(frames)
            if mejores:
                for c, (s, mn) in sorted(mejores.items(), key=lambda kv: -kv[1][0]):
                    lineas.append(f"- {_NSFW_NOMBRES.get(c, c)}: {s:.2f} / {mn:.2f} "
                                  + ("-> cuenta" if s >= mn else "-> no llega"))
            else:
                lineas.append("- no vio ninguna (ni con puntaje bajo)")
            if any(f.get("dibujo") for f in frames):
                lineas.append("Lo trato como dibujo/caricatura.")
        cli.send_message(chat, "\n".join(lineas), quoted=message)
    except Exception as e:
        print("NSFW: fallo /nsfw probar:", repr(e)[:200], flush=True)
        traceback.print_exc()
        try:
            cli.send_message(chat, "No pude probar ese archivo: " + str(e)[:200], quoted=message)
        except Exception:
            pass


def _huella_citada(message) -> str:
    """Huella (SHA256) del sticker/imagen/video al que se esta respondiendo."""
    try:
        q = message.Message.extendedTextMessage.contextInfo.quotedMessage
    except Exception:
        return ""
    for campo in ("stickerMessage", "imageMessage", "videoMessage"):
        try:
            if q.HasField(campo):
                h = getattr(q, campo).fileSHA256
                return bytes(h).hex() if h else ""
        except Exception:
            continue
    return ""


def _cmd_nsfw(cli, message, chat, origen, partes):
    """/nsfw on|off|estado | log | falso [N] | ok   (solo admins; un usuario normal no recibe nada).
    log y falso tambien funcionan desde cualquier chat si se agrega la clave."""
    args = list(partes[1:])
    con_clave = any(_clave_valida(a) for a in args)
    args = [a for a in args if not _clave_valida(a)]
    es_adm = origen.IsGroup and _es_admin(cli, chat, origen, duda=False)
    if not es_adm and not con_clave:
        return
    gid = _jid_str(chat) if origen.IsGroup else ""
    op = args[0].lower() if args else "estado"

    # ---- /nsfw log ----
    if op in ("log", "registro"):
        with _DB_LOCK:
            filas = [e for e in DB.get("nsfw_log", []) if con_clave or e.get("gid") == gid]
        if not filas:
            cli.send_message(chat, "No hay detecciones registradas.", quoted=message)
            return
        txt = "Ultimas detecciones (usa /nsfw falso N si fue un error):\n"
        for e in filas[-10:][::-1]:
            quien = e.get("quien") or e.get("nombre") or e.get("usuario", "")
            txt += (f"\n#{e['id']} {e.get('fecha', '')} - {quien}\n"
                    f"   {e.get('tipo', '')} {e.get('clase', '')} {e.get('score', '')}"
                    f"{' (dibujo)' if e.get('dibujo') else ''} -> {e.get('accion', '')}"
                    f"{' / ' + e['estado'] if e.get('estado') else ''}\n")
        cli.send_message(chat, txt.strip(), quoted=message)
        return

    # ---- /nsfw falso [N]: el bot se equivoco ----
    if op in ("falso", "error", "perdonar"):
        n = next((int(a) for a in args[1:] if a.isdigit()), None)
        with _DB_LOCK:
            cand = [e for e in DB.get("nsfw_log", []) if con_clave or e.get("gid") == gid]
            if n is not None:
                e = next((x for x in cand if x.get("id") == n), None)
            else:
                e = next((x for x in reversed(cand) if x.get("estado") != "falso positivo"), None)
        if e is None:
            cli.send_message(chat, "No encontre esa deteccion. Mira /nsfw log", quoted=message)
            return
        _nsfw_permitir_huella(e.get("huella", ""))
        _borrar_strikes_nsfw(e.get("gid", ""), e.get("usuario", ""))
        lineas = ["Marcado como falso positivo: ese archivo ya no se vuelve a marcar."]
        clave = e.get("clave_ban", "")
        gid_e = e.get("gid", "")
        ids_e = {str(e["usuario"])} if e.get("usuario") else set()
        if clave:
            with _DB_LOCK:
                d0 = DB.get("baneados", {}).get(gid_e, {}).get(clave)
            ids_e |= _ids_de_entrada(clave, d0) if isinstance(d0, dict) else {str(clave)}
        quitados_e = _desbanear([gid_e], ids_e) if ids_e else []
        for _g, k_e, datos in quitados_e[:1]:
            lineas.append(f"Desbaneado: {_numero_visible(k_e, datos)}")
            try:
                r = _reinvitar(cli, _jid_de_str(origen.Chat, e["gid"]), origen.Sender, datos)
                lineas.append(_TXT_REINVITAR[r].capitalize() + ".")
            except Exception as ex:
                print("NSFW: reinvitar fallo:", repr(ex)[:200], flush=True)
        _nsfw_log_set(e["id"], estado="falso positivo")
        cli.send_message(chat, "\n".join(lineas), quoted=message)
        return

    # ---- /nsfw probar (respondiendo a un sticker/imagen/video): que ve el filtro ----
    if op in ("probar", "prueba", "test", "analizar"):
        try:
            q = _desenvolver(message.Message.extendedTextMessage.contextInfo.quotedMessage)
            tipo, _sub = _tipo_nsfw(q)
        except Exception:
            q, tipo = None, None
        if not tipo:
            cli.send_message(chat, "Responde a un sticker, imagen o video con /nsfw probar para ver que "
                                   "detecta el filtro y con que puntajes.", quoted=message)
            return
        _NSFW_POOL.submit(_nsfw_probar, cli, message, chat, q, tipo)  # en segundo plano
        return

    # ---- /nsfw reintentar: volver a cargar el detector (despues de liberar disco) ----
    if op in ("reintentar", "recargar", "reiniciar"):
        with _NUDE_LOCK:
            ya_activo = _NUDE["det"] is not None
            if not ya_activo:
                _NUDE["fallo"] = False
                _NUDE["error"] = ""
        if ya_activo:
            cli.send_message(chat, _nsfw_estado_detector(), quoted=message)
            return
        cli.send_message(chat, "Intentando cargar el detector (puede tardar unos minutos si hay que "
                               "instalar algo). Escribe /nsfw estado para ver como va.", quoted=message)
        _NSFW_POOL.submit(_nudenet)
        return

    # ---- /nsfw ok (respondiendo a un sticker/imagen/video) ----
    if op in ("ok", "permitir"):
        huella = _huella_citada(message)
        if not huella:
            cli.send_message(chat, "Responde a un sticker, imagen o video con /nsfw ok para que nunca se marque.",
                             quoted=message)
            return
        _nsfw_permitir_huella(huella)
        cli.send_message(chat, "Listo: ese archivo ya no se marcara como pornografia.", quoted=message)
        return

    # ---- on / off / estado (solo admins dentro del grupo) ----
    if not es_adm:
        return
    activo = gid not in DB.get("nsfw_off", {})
    if op in ("on", "off"):
        with _DB_LOCK:
            DB.setdefault("nsfw_off", {})
            if op == "on":
                DB["nsfw_off"].pop(gid, None)
            else:
                DB["nsfw_off"][gid] = True
        _guardar_db()
        extra = ""
        if op == "on":
            extra += "\n" + _nsfw_estado_detector()
            try:
                _, bot_admin = _info_grupo(cli, chat, forzar=True)
                if bot_admin is False:
                    extra += "\nOjo: el bot NO es admin, asi que no podra borrar ni expulsar."
            except Exception:
                pass
        cli.send_message(
            chat,
            ("Filtro anti porno activado: borro el mensaje y expulso a quien lo mande (los admins quedan libres)."
             if op == "on" else "Filtro anti porno desactivado en este grupo.") + extra,
            quoted=message,
        )
        return
    cli.send_message(
        chat,
        f"Filtro anti porno: {'activado' if activo else 'desactivado'}.\n"
        + _nsfw_estado_detector()
        + f"\nUmbrales: fotos/videos {NSFW_UMBRAL} | stickers {NSFW_UMBRAL_STICKER} | dibujos {NSFW_UMBRAL_DIBUJO}"
        + f"\nExpulsa con una deteccion fuerte (fotos >= {NSFW_FUERTE}, stickers >= {NSFW_FUERTE_STICKER}, o dos"
        + f" partes del cuerpo a la vez) o {NSFW_CONFIRMAR} cuadros; lo dudoso solo se borra"
        + f" ({NSFW_DUDOSOS_MAX} dudosos en {NSFW_DUDOSOS_HORAS} h = expulsion)."
        + f"\nArchivos permitidos (falsos positivos aprendidos): {len(DB.get('nsfw_ok', {}))}"
        + "\nComandos: /nsfw on|off | log | falso [N] | ok | probar (respondiendo a un sticker) | reintentar",
        quoted=message,
    )


def _borrar_strikes_nsfw(gid: str, usuario: str):
    with _DB_LOCK:
        DB.get("nsfw_dudosos", {}).get(gid, {}).pop(usuario, None)
    _guardar_db()


# ---------- /full: solo los admins pueden escribir ----------

def _cmd_full(cli, message, chat, origen, partes):
    """/full [on|off]: on (por defecto) = solo admins escriben; off = escriben todos.
    Solo admins; un usuario normal no recibe nada. El bot debe ser admin."""
    if not origen.IsGroup or not _es_admin(cli, chat, origen, duda=False):
        return
    op = partes[1].lower() if len(partes) > 1 else "on"
    if op not in ("on", "off"):
        cli.send_message(chat, "Uso: /full (solo admins escriben)  o  /full off (escriben todos)", quoted=message)
        return
    poner = getattr(cli, "set_group_announce", None) or getattr(cli, "SetGroupAnnounce", None)
    if poner is None:
        cli.send_message(chat, "Esta version de neonize no puede cambiar eso del grupo.", quoted=message)
        return
    try:
        poner(chat, op == "on")
    except Exception as e:
        print("Full: no pude cambiar el grupo:", repr(e)[:300], flush=True)
        cli.send_message(chat, "No pude cambiarlo. El bot tiene que ser admin del grupo.", quoted=message)
        return
    cli.send_message(
        chat,
        "Grupo cerrado: solo los admins pueden escribir. Para abrirlo: /full off"
        if op == "on" else "Grupo abierto: todos pueden escribir otra vez.",
        quoted=message,
    )




# ---------- /linkw: enlace de invitacion del grupo ----------

def _cmd_linkw(cli, message, chat, origen, partes):
    """Manda el enlace de invitacion del grupo. Solo admins (a los demas no se
    les responde nada). El bot debe ser admin del grupo para poder pedirlo."""
    if not origen.IsGroup:
        cli.send_message(chat, "/linkw solo funciona en grupos.", quoted=message)
        return
    if not _es_admin(cli, chat, origen, duda=False):
        return
    pedir = getattr(cli, "get_group_invite_link", None) or getattr(cli, "GetGroupInviteLink", None)
    if pedir is None:
        cli.send_message(chat, "Esta version de neonize no puede pedir el enlace del grupo.", quoted=message)
        return
    try:
        enlace = str(pedir(chat) or "").strip()
    except Exception as e:
        print("linkw: no pude pedir el enlace:", repr(e)[:300])
        enlace = ""
    if not enlace:
        cli.send_message(chat, "No pude sacar el enlace. El bot tiene que ser admin del grupo.", quoted=message)
        return
    if not enlace.startswith("http"):
        enlace = "https://chat.whatsapp.com/" + enlace.lstrip("/")
    cli.send_message(chat, "Enlace de invitacion del grupo:\n" + enlace, quoted=message)


# ---------- stickers (corren como trabajo con limite por persona) ----------

def _sticker_desde_archivo(cli, chat, message, cmd, entrada, tmp, usuario, huella, formato=""):
    """Convierte el archivo `entrada` (video/foto) en sticker segun `cmd` y lo manda."""
    if cmd == "/stk":
        salida = os.path.join(tmp, "sticker.webp")
        foto_a_sticker(entrada, salida, formato)
        with open(salida, "rb") as f:
            cli.send_sticker(chat, f.read(), quoted=message, passthrough=True)
        _guardar_seguro(usuario, "stk", salida, None, entrada, 0, huella, formato)
        return

    # /SV: sticker CON SONIDO (si falla, cae al modo anterior)
    if cmd == "/sv":
        try:
            webp, audio, dur = enviar_sticker_con_sonido(cli, chat, entrada, tmp, message, formato)
        except Exception as e:
            print("Sticker con sonido fallo, uso modo anterior:", repr(e))
        else:
            _guardar_seguro(usuario, "sv", webp, audio, entrada, dur, huella, formato)
            return

    # /SVA, /SVN (y /SV si fallo lo de arriba): sticker animado
    salida = os.path.join(tmp, "sticker.webp")
    dur = video_a_sticker(entrada, salida, formato=formato)
    with open(salida, "rb") as f:
        cli.send_sticker(chat, f.read(), quoted=message, passthrough=True)
    _guardar_seguro(usuario, cmd.lstrip("/"), salida, None, entrada, dur, huella, formato)

    # /SV (modo anterior): ademas manda el audio (opus)
    if cmd == "/sv":
        audio = os.path.join(tmp, "audio.ogg")
        if extraer_audio(entrada, audio, dur):
            cli.send_audio(chat, audio, ptt=False, quoted=message)
        else:
            cli.send_message(chat, "El video no tiene sonido.", quoted=message)

    # /SVA: sticker SIN audio (ya enviado) + el audio del video aparte, en MP3
    if cmd == "/sva":
        if not _enviar_mp3(cli, chat, message, entrada, "audio", tmp):
            cli.send_message(chat, "El video no tiene sonido.", quoted=message)


def _hacer_sticker(cli, chat, message, cmd, media, formato=""):
    try:
        origen = message.Info.MessageSource
        usuario = _jid_str(origen.Sender)
        libre = bool(origen.IsFromMe)  # el dueño no tiene limites

        # Anti-repetidos: primero con la huella que ya trae el mensaje (sin descargar)
        sufijo = f"|{formato}" if formato else ""
        huella = _huella_media(media)
        huella = huella + sufijo if huella else ""
        if not libre and _avisar_duplicado(cli, chat, message, usuario, cmd, huella):
            return

        datos = cli.download_any(media)
        if not huella:
            huella = hashlib.sha1(datos).hexdigest() + sufijo
            if not libre and _avisar_duplicado(cli, chat, message, usuario, cmd, huella):
                return

        with tempfile.TemporaryDirectory() as tmp:
            entrada = os.path.join(tmp, "entrada")
            with open(entrada, "wb") as f:
                f.write(datos)
            _sticker_desde_archivo(cli, chat, message, cmd, entrada, tmp, usuario, huella, formato)
    except Exception as e:
        print("Error creando sticker:", e)
        cli.send_message(chat, "No pude crear el sticker. Prueba con un video mas corto.", quoted=message)


def _buscar_sticker(msg):
    """El sticker al que se responde (o el propio mensaje si es un sticker)."""
    if msg.HasField("stickerMessage"):
        return msg
    citado = msg.extendedTextMessage.contextInfo.quotedMessage
    if citado.HasField("stickerMessage"):
        return citado
    return None


def _hacer_toimg(cli, chat, message, media):
    try:
        datos = cli.download_any(media)
        with tempfile.TemporaryDirectory() as tmp:
            entrada = os.path.join(tmp, "sticker.webp")
            salida = os.path.join(tmp, "imagen.png")
            with open(entrada, "wb") as f:
                f.write(datos)
            _ffmpeg(["-i", entrada, "-frames:v", "1", salida])
            cli.send_image(chat, salida, quoted=message)
    except Exception as e:
        print("Error /toimg:", repr(e)[:200])
        cli.send_message(
            chat, "No pude convertir ese sticker (los animados a veces no se pueden).",
            quoted=message,
        )


# ---------- stickers guardados (/stikers y /link) ----------

STICKERS_DIR = "stickers_guardados"  # aqui se guardan los .webp (y el .ogg si tienen sonido)
STICKERS_INDEX = os.path.join(STICKERS_DIR, "indice.json")
MAX_GUARDADOS = 100  # por persona; al pasarse se borra el mas viejo
POR_PAGINA = 10  # stickers por pagina en /stikers
DUPLICADO_SEG = 10 * 60  # no repetir el mismo video/foto/TikTok en este tiempo (0 = permitir)
# Direccion publica del bot para dar enlaces de descarga en /link, ej: http://1.2.3.4:25565
# (la misma IP:PUERTO que usas para /qr). Si esta vacia, /link solo reenvia el sticker.
PUBLIC_URL = os.environ.get("PUBLIC_URL", "http://au3.nodaroo.fun:26266")

_ST_LOCK = threading.Lock()


def _st_cargar() -> dict:
    try:
        with open(STICKERS_INDEX, encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict) and isinstance(d.get("items"), list):
            d.setdefault("siguiente", 1 + max([i.get("id", 0) for i in d["items"]] or [0]))
            return d
    except Exception:
        pass
    return {"siguiente": 1, "items": []}


_ST = _st_cargar()


def _st_guardar():
    """Escribe el indice. Llamar con _ST_LOCK tomado."""
    os.makedirs(STICKERS_DIR, exist_ok=True)
    tmp = STICKERS_INDEX + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(_ST, f, ensure_ascii=False)
    os.replace(tmp, STICKERS_INDEX)  # escritura atomica


def _duracion(ruta: str) -> float:
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", ruta],
            capture_output=True, text=True, check=True,
        )
        return max(0.0, float(r.stdout.strip().split("\n")[0]))
    except Exception:
        return 0.0


def _huella_media(media) -> str:
    """Huella (SHA-256) del video/foto que ya viene en el mensaje, sin descargar."""
    try:
        for campo in ("videoMessage", "imageMessage"):
            if media.HasField(campo):
                h = getattr(getattr(media, campo), "fileSHA256", b"")
                return bytes(h).hex() if h else ""
    except Exception:
        pass
    return ""


def _puede(item: dict, usuario: str, libre: bool) -> bool:
    """Cada quien ve lo suyo; el dueño del bot (IsFromMe) ve todo."""
    return libre or item["usuario"] == usuario


def _tipo(item: dict) -> str:
    if item.get("audio"):
        return "sonido"
    return "foto" if item.get("cmd") == "stk" else "mudo"


def _borrar_archivos(item: dict):
    for k in ("webp", "audio", "mini"):
        if item.get(k):
            try:
                os.remove(os.path.join(STICKERS_DIR, item[k]))
            except OSError:
                pass


def _guardar_sticker(usuario, cmd, webp, audio, entrada, seg_max, huella, formato="") -> dict:
    """Copia el sticker (y su audio) a STICKERS_DIR y lo anota en el indice."""
    dur = round(min(_duracion(entrada), seg_max), 1) if seg_max else 0.0
    os.makedirs(STICKERS_DIR, exist_ok=True)
    with _ST_LOCK:
        n = _ST["siguiente"]
        _ST["siguiente"] = n + 1
    token = secrets.token_urlsafe(9)  # el enlace publico no se puede adivinar
    f_webp = f"{n}_{token}.webp"
    shutil.copyfile(webp, os.path.join(STICKERS_DIR, f_webp))
    f_audio = None
    if audio and os.path.exists(audio):
        f_audio = f"{n}_{token}.ogg"
        shutil.copyfile(audio, os.path.join(STICKERS_DIR, f_audio))
    # miniatura liviana (primer cuadro, 112 px) para la galeria web: nunca rompe el guardado
    f_mini = f"{n}_{token}_m.webp"
    try:
        _ffmpeg([
            "-i", entrada, "-frames:v", "1",
            "-vf", _recorte(formato) + "scale=112:112:force_original_aspect_ratio=decrease,format=rgba,"
                   "pad=112:112:(ow-iw)/2:(oh-ih)/2:color=0x00000000",
            "-c:v", "libwebp", "-q:v", "55", os.path.join(STICKERS_DIR, f_mini),
        ])
        if not os.path.exists(os.path.join(STICKERS_DIR, f_mini)):
            f_mini = None
    except Exception as e:
        print("No pude hacer la miniatura:", repr(e)[:120])
        f_mini = None
    peso = os.path.getsize(webp) + (os.path.getsize(audio) if f_audio else 0)
    item = {
        "id": n, "usuario": usuario, "cmd": cmd, "ts": time.time(),
        "dur": dur, "peso": peso, "webp": f_webp, "audio": f_audio,
        "token": token, "huella": huella, "mini": f_mini,
    }
    with _ST_LOCK:
        _ST["items"].append(item)
        mios = [i for i in _ST["items"] if i["usuario"] == usuario]
        for viejo in mios[:-MAX_GUARDADOS]:
            _ST["items"].remove(viejo)
            _borrar_archivos(viejo)
        _st_guardar()
    return item


GUARDAR_STICKERS = os.environ.get("GUARDAR_STICKERS", "0") == "1"  # 0 = ya no se guardan (ahorra disco)


def _guardar_seguro(*args):
    """Guardar nunca debe romper el envio: si falla, solo lo anota en consola.
    Con GUARDAR_STICKERS=0 (por defecto) no guarda nada."""
    if not GUARDAR_STICKERS:
        return None
    try:
        return _guardar_sticker(*args)
    except Exception as e:
        print("No pude guardar el sticker:", repr(e)[:200])
        return None


def _buscar_duplicado(usuario: str, cmd: str, huella: str):
    """Sticker que esta misma persona ya hizo con el mismo archivo y comando
    dentro de DUPLICADO_SEG segundos (o None)."""
    if not DUPLICADO_SEG or not huella:
        return None
    limite = time.time() - DUPLICADO_SEG
    with _ST_LOCK:
        for it in reversed(_ST["items"]):
            if it["ts"] < limite:
                continue
            if it["usuario"] == usuario and it["cmd"] == cmd and it.get("huella") == huella:
                return it
    return None


def _avisar_duplicado(cli, chat, message, usuario, cmd, huella) -> bool:
    it = _buscar_duplicado(usuario, cmd.lstrip("/"), huella)
    if not it:
        return False
    cli.send_message(
        chat,
        f"Ya lo convertiste (sticker #{it['id']}). /link {it['id']}",
        quoted=message,
    )
    return True


def _servir_sticker(h, token: str):
    """Responde GET /s/<token>.webp del servidor web."""
    item = None
    with _ST_LOCK:
        for it in _ST["items"]:
            if it["token"] == token:
                item = it
                break
    ruta = os.path.join(STICKERS_DIR, item["webp"]) if item else ""
    if not item or not os.path.exists(ruta):
        h.send_response(404)
        h.end_headers()
        return
    with open(ruta, "rb") as f:
        datos = f.read()
    h.send_response(200)
    h.send_header("Content-Type", "image/webp")
    h.send_header("Content-Length", str(len(datos)))
    h.send_header("Cache-Control", "private, max-age=3600")
    h.end_headers()
    h.wfile.write(datos)


# ----- filtros de /stikers: fecha, duracion y peso -----

_NUM = r"(\d+(?:[.,]\d+)?)"
_RE_MEDIDA = re.compile(
    r"\b(dur|peso)[a-z]*\s*(>=|<=|>|<|=)?\s*" + _NUM + r"(?:\s*(?:-|\.\.|a)\s*" + _NUM + r")?",
    re.I,
)
_RE_FECHA = re.compile(
    r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b|\b(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b"
)


def _num(x: str) -> float:
    return float(x.replace(",", "."))


def _parse_filtros(args):
    """-> (filtros, descripcion, pagina). Ejemplos:
       hoy | ayer | semana | mes | 2026-11-25 | 20/11 | 2026-11-20..2026-11-25
       dur 3-6 | dur>4 | dur<3 | peso<300 | peso 100-300 (KB) | sonido | mudo | foto | pag 2"""
    t = " ".join(args).lower()
    f, desc = {}, []

    for m in _RE_MEDIDA.finditer(t):
        campo = "dur" if m.group(1).lower().startswith("dur") else "peso"
        op, a, b = m.group(2), _num(m.group(3)), m.group(4)
        if b:
            rango = (a, _num(b))
        elif op in (">", ">="):
            rango = (a, float("inf"))
        elif op in ("<", "<="):
            rango = (0.0, a)
        elif campo == "dur":
            rango = (a - 0.5, a + 0.5)  # "dur 5" = unos 5 segundos
        else:
            rango = (0.0, a)  # "peso 300" = hasta 300 KB
        f[campo] = rango
        desc.append(m.group(0).strip())
    t = _RE_MEDIDA.sub(" ", t)

    pagina = 1
    mp = re.search(r"\bpag(?:ina)?\s*(\d+)\b", t)
    if mp:
        pagina = max(1, int(mp.group(1)))
        t = t[:mp.start()] + " " + t[mp.end():]

    palabras = set(re.findall(r"[a-z]+", t))
    for tipo in ("sonido", "mudo", "foto"):
        if tipo in palabras:
            f["tipo"] = tipo
            desc.append(tipo)

    hoy = date.today()
    ini = fin = None
    if "hoy" in palabras:
        ini = fin = hoy
    elif "ayer" in palabras:
        ini = fin = hoy - timedelta(days=1)
    elif "semana" in palabras:
        ini, fin = hoy - timedelta(days=6), hoy
    elif "mes" in palabras:
        ini, fin = hoy - timedelta(days=29), hoy
    else:
        fechas = []
        for m in _RE_FECHA.finditer(t):
            try:
                if m.group(1):
                    fechas.append(date(int(m.group(1)), int(m.group(2)), int(m.group(3))))
                else:
                    anio = int(m.group(6)) if m.group(6) else hoy.year
                    if anio < 100:
                        anio += 2000
                    fechas.append(date(anio, int(m.group(5)), int(m.group(4))))
            except ValueError:
                pass
        if fechas:
            ini, fin = min(fechas), max(fechas)
    if ini:
        f["desde"] = datetime.combine(ini, datetime.min.time()).timestamp()
        f["hasta"] = datetime.combine(fin, datetime.max.time()).timestamp()
        desc.append(ini.isoformat() if ini == fin else f"{ini.isoformat()}..{fin.isoformat()}")
    return f, desc, pagina


def _coincide(it: dict, f: dict) -> bool:
    if "desde" in f and not (f["desde"] <= it["ts"] <= f["hasta"]):
        return False
    if "dur" in f and not (f["dur"][0] <= it["dur"] <= f["dur"][1]):
        return False
    if "peso" in f and not (f["peso"][0] <= it["peso"] / 1024 <= f["peso"][1]):
        return False
    if "tipo" in f and _tipo(it) != f["tipo"]:
        return False
    return True


def _cmd_stikers(cli, message, chat, usuario, libre, partes):
    args = partes[1:]

    # /stikers borrar N
    if args and args[0].lower() in ("borrar", "eliminar", "del"):
        n = args[1].lstrip("#") if len(args) > 1 else ""
        if not n.isdigit():
            cli.send_message(chat, "Uso: /stikers borrar N", quoted=message)
            return
        with _ST_LOCK:
            it = next((i for i in _ST["items"] if i["id"] == int(n) and _puede(i, usuario, libre)), None)
            if it:
                _ST["items"].remove(it)
                _borrar_archivos(it)
                _st_guardar()
        cli.send_message(
            chat, f"Sticker #{n} borrado." if it else f"No encuentro el sticker #{n} en tu lista.",
            quoted=message,
        )
        return

    f, desc, pagina = _parse_filtros(args)
    with _ST_LOCK:
        mios = [i for i in _ST["items"] if _puede(i, usuario, libre)]
    if not mios:
        cli.send_message(
            chat, "No tienes stickers guardados.", quoted=message
        )
        return
    lista = [i for i in mios if _coincide(i, f)]
    lista.sort(key=lambda i: i["ts"], reverse=True)
    if not lista:
        cli.send_message(
            chat, f"Ningun sticker coincide con: {', '.join(desc) or 'esos filtros'}.", quoted=message
        )
        return

    paginas = (len(lista) + POR_PAGINA - 1) // POR_PAGINA
    pagina = min(pagina, paginas)
    trozo = lista[(pagina - 1) * POR_PAGINA: pagina * POR_PAGINA]
    lineas = [
        f"Tus stickers: {len(lista)}" + (f" ({', '.join(desc)})" if desc else "")
        + f" - pag {pagina}/{paginas}"
    ]
    for i in trozo:
        fecha = datetime.fromtimestamp(i["ts"]).strftime("%d/%m %H:%M")
        dur = "foto" if i["cmd"] == "stk" else f"{i['dur']:g}s"
        lineas.append(f"#{i['id']}  {fecha}  {dur}  {round(i['peso'] / 1024)}KB  {_tipo(i)}")
    if pagina < paginas:
        lineas.append(f"/stikers pag {pagina + 1}")
    if PUBLIC_URL:
        lineas.append(f"Todos los stickers: {PUBLIC_URL.rstrip('/')}/stikers1")
    cli.send_message(chat, "\n".join(lineas), quoted=message)


def _cmd_link(cli, message, chat, usuario, libre, partes):
    with _ST_LOCK:
        todos = list(_ST["items"])
    if len(partes) > 1:
        # Con numero: sirve el sticker N de CUALQUIER usuario (la galeria publica
        # /stikers1 ya muestra los de todos, asi que no hay nada que ocultar).
        n = partes[1].lstrip("#")
        item = next((i for i in todos if n.isdigit() and i["id"] == int(n)), None)
        if item is None:
            cli.send_message(chat, f"No encuentro el sticker #{n}.", quoted=message)
            return
    else:
        mios = [i for i in todos if _puede(i, usuario, libre)]
        if not mios:
            cli.send_message(
                chat, "No tienes stickers guardados. Usa /link N con el numero de un sticker.",
                quoted=message,
            )
            return
        item = mios[-1]  # el ultimo que hiciste
    _ejecutar(cli, chat, message, "envio de sticker", _enviar_guardado, item)


def _enviar_guardado(cli, chat, message, item):
    try:
        ruta = os.path.join(STICKERS_DIR, item["webp"])
        if not os.path.exists(ruta):
            cli.send_message(chat, "Ese sticker ya no esta en el disco.", quoted=message)
            return
        enviado = False
        if item.get("audio"):
            ruta_audio = os.path.join(STICKERS_DIR, item["audio"])
            if os.path.exists(ruta_audio):
                try:
                    enviar_sticker_sonido_archivos(cli, chat, ruta, ruta_audio, message)
                    enviado = True
                except Exception as e:
                    print("Reenvio con sonido fallo, mando sin sonido:", repr(e)[:200])
        if not enviado:
            with open(ruta, "rb") as f:
                cli.send_sticker(chat, f.read(), quoted=message, passthrough=True)
    except Exception as e:
        print("Error /link:", repr(e)[:200])
        cli.send_message(chat, "No pude enviar ese sticker.", quoted=message)


# ---------- galeria web de stickers (/galeria, /paquete) ----------
# Cada persona recibe un enlace PRIVADO  PUBLIC_URL/g/<clave>  con SUS stickers
# (el dueno del bot ve todos). Desde ahi: ver en miniatura, compartir a WhatsApp,
# descargar uno, descargar todo el paquete en ZIP, seleccionar varios y borrar.
# Con /galeria nuevo se cambia la clave y el enlace viejo deja de funcionar.

GALERIA_ARCHIVO = "galeria_tokens.json"
WA_ENVIO_MAX_ARCHIVOS = 10  # con mas paquetes que esto se mandan juntos en un ZIP
_GAL_LOCK = threading.Lock()


def _gal_cargar() -> dict:
    try:
        with open(GALERIA_ARCHIVO, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


_GAL = _gal_cargar()  # {clave: {"usuario": str, "libre": bool}}


def _gal_guardar():
    """Escribe las claves. Llamar con _GAL_LOCK tomado."""
    tmp = GALERIA_ARCHIVO + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(_GAL, f)
    os.replace(tmp, GALERIA_ARCHIVO)


def _gal_token(usuario: str, libre: bool, nuevo: bool = False) -> str:
    with _GAL_LOCK:
        if nuevo:
            for t in [t for t, v in _GAL.items() if v["usuario"] == usuario]:
                del _GAL[t]
        tok = next((t for t, v in _GAL.items() if v["usuario"] == usuario), None)
        if tok is None:
            tok = secrets.token_urlsafe(12)
            _GAL[tok] = {"usuario": usuario, "libre": libre}
        else:
            _GAL[tok]["libre"] = libre
        _gal_guardar()
    return tok


def _gal_rec(tok: str):
    with _GAL_LOCK:
        rec = _GAL.get(tok)
        return dict(rec) if rec else None


def _gal_items(rec: dict) -> list:
    with _ST_LOCK:
        lista = [i for i in _ST["items"] if _puede(i, rec["usuario"], rec["libre"])]
    lista.sort(key=lambda i: i["ts"], reverse=True)
    return lista


def _responder_web(h, codigo: int, datos: bytes = b"", tipo: str = "text/plain; charset=utf-8", extra=None):
    h.send_response(codigo)
    h.send_header("Content-Type", tipo)
    h.send_header("Content-Length", str(len(datos)))
    for k, v in (extra or {}).items():
        h.send_header(k, v)
    h.end_headers()
    if datos and h.command != "HEAD":
        h.wfile.write(datos)


def _zip_a_archivo(items: list, destino) -> int:
    """Mete los .webp (y .ogg de los que tienen sonido) en un ZIP. Devuelve cuantos."""
    n = 0
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_STORED) as z:  # el webp ya esta comprimido
        for it in items:
            ruta = os.path.join(STICKERS_DIR, it["webp"])
            if not os.path.exists(ruta):
                continue
            z.write(ruta, f"sticker_{it['id']}.webp")
            n += 1
            if it.get("audio"):
                ra = os.path.join(STICKERS_DIR, it["audio"])
                if os.path.exists(ra):
                    z.write(ra, f"sticker_{it['id']}.ogg")
    return n


# ---------- paquetes .wastickers (se importan a WhatsApp con una app de stickers) ----------
# Requisitos de WhatsApp: 3 a 30 stickers por paquete, todos fijos o todos animados,
# 512x512 WebP; fijos <= 100 KB; animados <= 500 KB y <= 10 s; icono PNG 96x96 <= 50 KB.

WA_MIN, WA_MAX = 3, 30
WA_MAX_MS = 10_000
WA_PESO_FIJO, WA_PESO_ANIMADO = 100 * 1024, 500 * 1024
_WA_SEM = threading.Semaphore(2)  # convertir gasta CPU y memoria: pocos a la vez


def _wa_cuadrado(im, lado: int):
    """Cuadro RGBA 512x512 sin deformar (relleno transparente)."""
    from PIL import Image

    im = im.convert("RGBA")
    escala = lado / max(im.size)
    tam = (max(1, round(im.width * escala)), max(1, round(im.height * escala)))
    if tam != im.size:
        im = im.resize(tam)
    lienzo = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    lienzo.paste(im, ((lado - tam[0]) // 2, (lado - tam[1]) // 2))
    return lienzo if lado == 512 else lienzo.resize((512, 512))


def _wa_sticker(ruta: str, salida: str) -> bool:
    """Deja en `salida` una copia que cumple los limites. Devuelve True si es animado.
    El original no se toca."""
    from PIL import Image

    with Image.open(ruta) as im:
        animado = getattr(im, "n_frames", 1) > 1
        cuadros, duraciones, total = [], [], 0
        if animado:
            for i in range(im.n_frames):
                im.seek(i)
                im.load()
                ms = max(8, int(im.info.get("duration") or 100))
                ms = min(ms, WA_MAX_MS - total)
                if ms < 8:
                    break  # se recorta a 10 segundos
                cuadros.append(im.convert("RGBA"))
                duraciones.append(ms)
                total += ms
        completo = not animado or len(cuadros) == im.n_frames
        limite = WA_PESO_ANIMADO if animado else WA_PESO_FIJO
        dentro = (
            im.size == (512, 512) and im.format == "WEBP"
            and os.path.getsize(ruta) <= limite
            and (not animado or (completo and sum(duraciones) <= WA_MAX_MS))
        )
        if dentro:
            shutil.copyfile(ruta, salida)
            return animado
        if not animado:
            im.seek(0)
            cuadros = [im.convert("RGBA")]

    # (calidad, usar 1 de cada N cuadros, lado interno): de mejor a mas liviano
    for calidad, paso, lado in ((70, 1, 512), (45, 1, 512), (35, 2, 448), (25, 2, 384),
                                (20, 3, 320), (12, 4, 256), (5, 6, 192)):
        if animado:
            elegidos = [_wa_cuadrado(c, lado) for c in cuadros[::paso]]
            tiempos = [sum(duraciones[i:i + paso]) for i in range(0, len(duraciones), paso)]
            elegidos[0].save(
                salida, "WEBP", save_all=True, append_images=elegidos[1:],
                duration=tiempos, loop=0, quality=calidad, method=2,
                background=(0, 0, 0, 0),
            )
        else:
            _wa_cuadrado(cuadros[0], lado).save(salida, "WEBP", quality=calidad, method=4)
        _firmar_webp(salida)
        if os.path.getsize(salida) <= limite:
            with Image.open(salida) as r:  # cuadros iguales se unen: puede quedar fijo
                quedo_animado = getattr(r, "n_frames", 1) > 1
            if quedo_animado or os.path.getsize(salida) <= WA_PESO_FIJO:
                return quedo_animado
    raise RuntimeError("no cabe en el limite de WhatsApp")


def _wa_icono(ruta: str, salida: str):
    from PIL import Image

    with Image.open(ruta) as im:
        icono = _wa_cuadrado(im, 512).resize((96, 96))
    icono.save(salida, "PNG", optimize=True)
    if os.path.getsize(salida) > 50 * 1024:
        icono.quantize(128).save(salida, "PNG", optimize=True)


def _wa_grupos(lista: list) -> list:
    """Parte en grupos de 3 a 30. Si en total hay menos de 3, repite para completar."""
    if not lista:
        return []
    if len(lista) < WA_MIN:
        return [[lista[i % len(lista)] for i in range(WA_MIN)]]
    grupos = [lista[i:i + WA_MAX] for i in range(0, len(lista), WA_MAX)]
    falta = WA_MIN - len(grupos[-1])
    if falta > 0:  # el ultimo toma prestados del anterior
        grupos[-1] = grupos[-2][-falta:] + grupos[-1]
        grupos[-2] = grupos[-2][:-falta]
    return grupos


def _wa_paquetes(items: list, tmp: str):
    """Crea los .wastickers con TODOS los stickers. Devuelve (rutas, incluidos, omitidos)."""
    fijos, animados, omitidos = [], [], 0
    with _WA_SEM:
        for n, it in enumerate(items):
            salida = os.path.join(tmp, f"wa_{n}.webp")
            try:
                es_animado = _wa_sticker(os.path.join(STICKERS_DIR, it["webp"]), salida)
                (animados if es_animado else fijos).append(salida)
            except Exception as e:
                omitidos += 1
                print(f"Paquete: omito el sticker {it.get('id')}:", repr(e)[:150])

    grupos = [("Animados", g) for g in _wa_grupos(animados)]
    grupos += [("Fijos", g) for g in _wa_grupos(fijos)]
    rutas = []
    for k, (tipo, grupo) in enumerate(grupos, 1):
        ruta = os.path.join(tmp, f"stickers_{k:02d}_{tipo.lower()}.wastickers")
        icono = os.path.join(tmp, f"icono_{k}.png")
        _wa_icono(grupo[0], icono)
        base = int(time.time()) * 1000 + k * 100
        with zipfile.ZipFile(ruta, "w", zipfile.ZIP_STORED) as z:
            z.writestr("title.txt", f"{tipo} {k} de {len(grupos)}")
            z.writestr("author.txt", STICKER_AUTOR)
            z.write(icono, f"{base}.png")
            for i, st in enumerate(grupo, 1):
                z.write(st, f"{base + i}.webp")
        rutas.append(ruta)
    return rutas, len(fijos) + len(animados), omitidos


def _wa_juntar(rutas: list, destino: str):
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_STORED) as z:
        for r in rutas:
            z.write(r, os.path.basename(r))


def _galeria_pagina(rec: dict, items: list) -> str:
    datos = {
        "base": "/stikers1" if rec.get("publico") else "/g/" + rec["tok"],
        "soloVer": bool(rec.get("publico")),
        "items": [
            {"id": i["id"], "ts": int(i["ts"]), "dur": round(i.get("dur", 0), 1),
             "peso": i["peso"], "tipo": _tipo(i), "token": i["token"]}
            for i in items
        ],
    }
    js = json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
    titulo = "Todos los stickers" if rec["libre"] else "Mis stickers"
    return _GALERIA_HTML.replace("__TITULO__", titulo).replace("__DATOS__", js)


def _galeria_get(h, tok, resto: str, publico: bool = False):
    if publico:  # /stikers1: sin clave, ve TODOS los stickers, no puede borrar
        rec = {"usuario": "", "libre": True, "tok": None, "publico": True}
    else:
        rec = _gal_rec(tok)
        if not rec:
            _responder_web(h, 404)
            return
        rec["tok"] = tok
    q = urllib.parse.parse_qs(urllib.parse.urlsplit(h.path).query)
    items = _gal_items(rec)
    resto = resto.rstrip("/")

    if resto == "":
        _responder_web(h, 200, _galeria_pagina(rec, items).encode("utf-8"), "text/html; charset=utf-8",
              {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})
        return

    m = re.fullmatch(r"/([fma])/(\d{1,9})\.(webp|ogg)", resto)
    if m:
        tipo, n = m.group(1), int(m.group(2))
        it = next((i for i in items if i["id"] == n), None)
        nombre = None
        if it:
            if tipo == "a":
                nombre = it.get("audio")
            elif tipo == "m" and it.get("mini") and os.path.exists(os.path.join(STICKERS_DIR, it["mini"])):
                nombre = it["mini"]  # miniatura liviana (1er cuadro, 112 px)
            else:
                nombre = it["webp"]
        ruta = os.path.join(STICKERS_DIR, nombre) if nombre else ""
        if not nombre or not os.path.exists(ruta):
            _responder_web(h, 404)
            return
        with open(ruta, "rb") as f:
            datos = f.read()
        extra = {"Cache-Control": "private, max-age=3600"}
        if q.get("d"):
            extra["Content-Disposition"] = f'attachment; filename="sticker_{n}.{"ogg" if tipo == "a" else "webp"}"'
        _responder_web(h, 200, datos, "audio/ogg" if tipo == "a" else "image/webp", extra)
        return

    if resto == "/paquete.wastickers":
        pedidos = {int(x) for x in q.get("ids", [""])[0].split(",") if x.isdigit()}
        elegidos = [i for i in items if not pedidos or i["id"] in pedidos]  # TODOS
        with tempfile.TemporaryDirectory() as tmp:
            rutas, n, _ = _wa_paquetes(elegidos, tmp)
            if not rutas:
                _responder_web(h, 404)
                return
            if len(rutas) == 1:
                final, nombre, tipo_mime = rutas[0], f"stickers_{n}.wastickers", "application/octet-stream"
            else:  # un navegador baja un solo archivo: los paquetes van dentro de un ZIP
                final = os.path.join(tmp, "todos.zip")
                _wa_juntar(rutas, final)
                nombre, tipo_mime = f"stickers_{n}_{len(rutas)}_paquetes.zip", "application/zip"
            h.send_response(200)
            h.send_header("Content-Type", tipo_mime)
            h.send_header("Content-Length", str(os.path.getsize(final)))
            h.send_header("Content-Disposition", f'attachment; filename="{nombre}"')
            h.end_headers()
            with open(final, "rb") as f:
                shutil.copyfileobj(f, h.wfile)
        return

    if resto == "/paquete.zip":
        pedidos = {int(x) for x in q.get("ids", [""])[0].split(",") if x.isdigit()}
        elegidos = [i for i in items if not pedidos or i["id"] in pedidos]
        if not elegidos:
            _responder_web(h, 404)
            return
        with tempfile.TemporaryFile() as tf:  # en disco, no en memoria
            n = _zip_a_archivo(elegidos, tf)
            if not n:
                _responder_web(h, 404)
                return
            largo = tf.tell()
            tf.seek(0)
            h.send_response(200)
            h.send_header("Content-Type", "application/zip")
            h.send_header("Content-Length", str(largo))
            h.send_header(
                "Content-Disposition",
                f'attachment; filename="stickers_{datetime.now():%Y%m%d}_{n}.zip"',
            )
            h.end_headers()
            shutil.copyfileobj(tf, h.wfile)
        return

    _responder_web(h, 404)


def _galeria_borrar(h, tok: str):
    rec = _gal_rec(tok)
    if not rec:
        _responder_web(h, 404)
        return
    try:
        largo = min(int(h.headers.get("Content-Length", "0")), 20000)
        datos = json.loads(h.rfile.read(largo) or b"{}")
        ids = {int(x) for x in datos.get("ids", []) if str(x).isdigit()}
    except Exception:
        _responder_web(h, 400)
        return
    borrados = []
    with _ST_LOCK:
        for it in list(_ST["items"]):
            if it["id"] in ids and _puede(it, rec["usuario"], rec["libre"]):
                _ST["items"].remove(it)
                _borrar_archivos(it)
                borrados.append(it["id"])
        if borrados:
            _st_guardar()
    _responder_web(h, 200, json.dumps({"borrados": borrados}).encode(), "application/json")


def _ayuda() -> str:
    """Texto de /menu con el enlace de la galeria publica."""
    extra = f"\nTodos los stickers: {PUBLIC_URL.rstrip('/')}/stikers1" if PUBLIC_URL else ""
    return AYUDA + extra


def _cmd_galeria(cli, message, chat, origen, usuario, libre, partes):
    if not PUBLIC_URL:
        cli.send_message(
            chat,
            "Falta configurar PUBLIC_URL (la IP:PUERTO publica del bot, ej: http://1.2.3.4:25565) "
            "para poder dar el enlace de la galeria.",
            quoted=message,
        )
        return
    nuevo = len(partes) > 1 and partes[1].lower() in ("nuevo", "reset", "cambiar")
    tok = _gal_token(usuario, libre, nuevo)
    texto = (
        "Tu galeria de stickers (es privada, no la compartas):\n"
        f"{PUBLIC_URL.rstrip('/')}/g/{tok}"
        + ("\nEl enlace anterior ya no funciona." if nuevo else "\nPara cambiarlo: /galeria nuevo")
    )
    if origen.IsGroup:  # en un grupo el enlace lo veria todo el mundo: va por privado
        try:
            _send_original(origen.Sender, texto)
            cli.send_message(chat, "Te mande el enlace de tu galeria por privado.", quoted=message)
        except Exception as e:
            print("No pude mandar la galeria por privado:", repr(e)[:200])
            cli.send_message(
                chat, "No pude escribirte por privado. Pide /galeria desde un chat privado con el bot.",
                quoted=message,
            )
        return
    cli.send_message(chat, texto, quoted=message)


def _enviar_zip_original(cli, chat, message, items, tmp):
    ruta = os.path.join(tmp, "stickers.zip")
    with open(ruta, "wb") as f:
        n = _zip_a_archivo(items, f)
    if not n:
        cli.send_message(chat, "Esos stickers ya no estan en el disco.", quoted=message)
        return
    cli.send_document(
        chat, ruta, caption=f"ZIP original: {n} stickers (con audios)",
        filename=f"stickers_{datetime.now():%Y%m%d}_{n}.zip", quoted=message,
    )


def _enviar_paquete(cli, chat, message, items, original=False):
    """Manda TODOS los stickers pedidos como paquetes .wastickers (o ZIP original)."""
    try:
        with tempfile.TemporaryDirectory() as tmp:
            if original:
                _enviar_zip_original(cli, chat, message, items, tmp)
                return
            rutas, n, omitidos = _wa_paquetes(items, tmp)
            if not rutas:
                cli.send_message(chat, "No pude convertir ningun sticker.", quoted=message)
                return
            if len(rutas) > WA_ENVIO_MAX_ARCHIVOS:
                final = os.path.join(tmp, "todos.zip")
                _wa_juntar(rutas, final)
                cli.send_document(
                    chat, final, caption=f"{len(rutas)} paquetes. Descomprime el ZIP.",
                    filename=f"stickers_{n}_{len(rutas)}_paquetes.zip", quoted=message,
                )
            else:
                for ruta in rutas:
                    cli.send_document(
                        chat, ruta, caption=os.path.basename(ruta),
                        filename=os.path.basename(ruta), quoted=message,
                    )
            texto = (
                f"Listo: {n} stickers en {len(rutas)} paquete(s).\n"
                "Para agregarlos: abre cada archivo .wastickers con una app de stickers "
                "compatible (por ejemplo Sticker Maker) y toca Agregar a WhatsApp.\n"
                "Van sin audio y los animados se recortan a 10 s. "
                "Para los originales con audio: /paquete zip"
            )
            if omitidos:
                texto += f"\nNo pude incluir {omitidos} sticker(s)."
            cli.send_message(chat, texto, quoted=message)
    except Exception as e:
        print("Error /paquete:", repr(e)[:300])
        traceback.print_exc()
        cli.send_message(chat, "No pude armar el paquete.", quoted=message)


def _cmd_paquete(cli, message, chat, usuario, libre, partes):
    original = any(p.lower() == "zip" for p in partes[1:])
    f, desc, _ = _parse_filtros([p for p in partes[1:] if p.lower() != "zip"])  # filtros de /stikers
    with _ST_LOCK:
        mios = [i for i in _ST["items"] if _puede(i, usuario, libre)]
    lista = [i for i in mios if _coincide(i, f)]
    lista.sort(key=lambda i: i["ts"], reverse=True)
    if not lista:
        cli.send_message(
            chat,
            "Ningun sticker coincide con esos filtros." if mios else "No tienes stickers guardados.",
            quoted=message,
        )
        return
    _ejecutar(cli, chat, message, "paquete de stickers", _enviar_paquete, lista, original)


_GALERIA_HTML = r'''<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex"><meta name="referrer" content="no-referrer">
<title>__TITULO__</title>
<style>
:root{--fondo:#dfe7ef;--panel:#f7f9fb;--tinta:#18212c;--suave:#566676;--linea:#bfcbd8;--acento:#14934f;--sobre:#fff;--peligro:#b42318}
@media(prefers-color-scheme:dark){:root{--fondo:#121922;--panel:#1b2530;--tinta:#e8eef4;--suave:#93a3b3;--linea:#2c3a48;--acento:#2bc16e;--sobre:#06210f;--peligro:#ff8a7a}}
*{box-sizing:border-box}
body{margin:0;background:var(--fondo) radial-gradient(var(--linea) 1px,transparent 1px) 0 0/18px 18px;color:var(--tinta);font:16px/1.4 ui-rounded,"SF Pro Rounded",Nunito,system-ui,sans-serif;padding:env(safe-area-inset-top) 0 calc(92px + env(safe-area-inset-bottom))}
main{max-width:760px;margin:0 auto;padding:0 16px}
h1{font-size:1.6rem;margin:22px 0 2px}
#cuenta{margin:0 0 14px;color:var(--suave)}
h2{font-size:.95rem;font-weight:600;color:var(--suave);margin:18px 0 8px}
button,.btn{font:inherit;color:inherit;cursor:pointer}
:focus-visible{outline:3px solid var(--acento);outline-offset:2px}
.filtros{display:flex;gap:8px;flex-wrap:wrap}
.chip{border:1.5px solid var(--linea);background:var(--panel);border-radius:999px;padding:6px 12px;font-size:.88rem}
.chip[aria-pressed=true]{background:var(--tinta);color:var(--fondo);border-color:var(--tinta)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,80px);gap:10px}
.tile{position:relative;width:80px;height:80px;padding:0;border:0;border-radius:18px;background:var(--panel);display:grid;place-items:center}
.tile img{width:66px;height:66px;object-fit:contain;filter:drop-shadow(2px 0 0 #fff) drop-shadow(-2px 0 0 #fff) drop-shadow(0 2px 0 #fff) drop-shadow(0 -2px 0 #fff) drop-shadow(0 2px 3px rgba(0,0,0,.3))}
.dato{position:absolute;right:5px;bottom:4px;font-size:.68rem;color:var(--suave);background:var(--panel);border-radius:6px;padding:0 4px}
.tile.on{outline:3px solid var(--acento);outline-offset:-3px}
.tile.on::after{content:"✓";position:absolute;left:5px;top:4px;width:20px;height:20px;border-radius:50%;background:var(--acento);color:var(--sobre);font-size:.8rem;line-height:20px;text-align:center}
#vacio{background:var(--panel);border-radius:16px;padding:18px;margin-top:18px}
.barra{position:fixed;left:0;right:0;bottom:0;background:var(--panel);border-top:1px solid var(--linea);padding:10px 12px calc(10px + env(safe-area-inset-bottom))}
.barra div{max-width:760px;margin:0 auto;display:flex;gap:8px;flex-wrap:wrap}
[hidden]{display:none!important}
.btn{display:inline-block;text-align:center;text-decoration:none;border:1.5px solid var(--linea);background:transparent;border-radius:12px;padding:10px 14px;min-height:44px}
.barra .btn{padding:10px 9px;font-size:.94rem}.barra div{gap:6px}#m-sel{flex-wrap:nowrap}
.prim{background:var(--acento);border-color:var(--acento);color:var(--sobre);font-weight:600}
.peligro{color:var(--peligro)}
.grow{flex:1}
[aria-disabled=true]{opacity:.45;pointer-events:none}
dialog{width:min(100%,420px);margin:auto auto 0;border:0;border-radius:22px 22px 0 0;padding:20px 18px calc(18px + env(safe-area-inset-bottom));background:var(--panel);color:var(--tinta)}
dialog::backdrop{background:rgba(10,16,24,.55)}
@media(min-width:560px){dialog{margin:auto;border-radius:22px}}
#vista{display:block;margin:0 auto 10px;width:160px;height:160px;object-fit:contain}
#info{text-align:center;color:var(--suave);margin:0 0 14px;font-size:.92rem}
.acciones{display:grid;gap:8px}
#aviso{position:fixed;left:50%;bottom:calc(84px + env(safe-area-inset-bottom));transform:translateX(-50%);background:var(--tinta);color:var(--fondo);padding:8px 16px;border-radius:12px;font-size:.92rem;z-index:5}
#aviso:empty{display:none}
</style></head>
<body><main>
<h1>__TITULO__</h1>
<p id="cuenta"></p>
<div class="filtros" role="group" aria-label="Filtrar stickers">
<button class="chip" data-f="todos" aria-pressed="true">Todos</button>
<button class="chip" data-f="sonido" aria-pressed="false">Con sonido</button>
<button class="chip" data-f="mudo" aria-pressed="false">Sin sonido</button>
<button class="chip" data-f="foto" aria-pressed="false">Fotos</button>
</div>
<div id="lista"></div>
<p id="vacio" hidden>No hay stickers aquí todavía. Envía un video al bot con /SV o una foto con /stk y aparecerá en esta lista.</p>
</main>
<div class="barra"><div id="m-normal">
<button class="btn" id="b-sel">Seleccionar</button>
<a class="btn" id="b-orig" download>ZIP</a>
<a class="btn prim grow" id="b-zip" download>Descargar paquete</a>
</div><div id="m-sel" hidden>
<button class="btn" id="b-cancel">Salir</button>
<button class="btn prim grow" id="b-comp">Compartir</button>
<a class="btn" id="b-zip2" download>ZIP</a>
<button class="btn peligro" id="b-borr">Borrar</button>
</div></div>
<dialog id="hoja">
<img id="vista" alt="">
<p id="info"></p>
<div class="acciones">
<button class="btn prim" id="a-comp">Compartir en WhatsApp</button>
<a class="btn" id="a-desc" download>Descargar sticker</a>
<a class="btn" id="a-aud" download hidden>Descargar audio</a>
<button class="btn" id="a-link">Copiar enlace</button>
<button class="btn peligro" id="a-borr">Borrar</button>
<button class="btn" id="a-cerrar">Cerrar</button>
</div></dialog>
<div id="aviso" role="status"></div>
<script id="datos" type="application/json">__DATOS__</script>
<script>
(function(){
var D=JSON.parse(document.getElementById('datos').textContent),B=D.base,items=D.items;
var filtro='todos',sel=new Set(),modo=false,actual=null;
if(D.soloVer){$('#b-borr').hidden=true;$('#a-borr').hidden=true}
function $(s){return document.querySelector(s)}
function peso(b){return b>=1048576?(b/1048576).toFixed(1).replace('.',',')+' MB':Math.round(b/1024)+' KB'}
function visibles(){return items.filter(function(i){return filtro==='todos'||i.tipo===filtro})}
function dia(ts){var d=new Date(ts*1000),h=new Date(),a=new Date(h.getFullYear(),h.getMonth(),h.getDate()),b=new Date(d.getFullYear(),d.getMonth(),d.getDate()),n=Math.round((a-b)/864e5);
 if(n===0)return'Hoy';if(n===1)return'Ayer';return d.toLocaleDateString('es',{day:'numeric',month:'long',year:d.getFullYear()===h.getFullYear()?undefined:'numeric'})}
var tAviso;function aviso(t){var e=$('#aviso');e.textContent=t;clearTimeout(tAviso);if(t)tAviso=setTimeout(function(){e.textContent=''},3500)}
function pubUrl(it){return location.origin+'/s/'+it.token+'.webp'}
function porId(id){return items.find(function(i){return i.id===id})}
function pintar(){
 var v=visibles(),c=$('#lista'),grupo=null,grid=null;c.textContent='';
 $('#vacio').hidden=v.length>0;
 v.forEach(function(it){
  var g=dia(it.ts);
  if(g!==grupo){grupo=g;var s=document.createElement('section'),h=document.createElement('h2');h.textContent=g;grid=document.createElement('div');grid.className='grid';s.append(h,grid);c.append(s)}
  var b=document.createElement('button');b.type='button';b.className='tile'+(sel.has(it.id)?' on':'');b.dataset.id=it.id;
  b.setAttribute('aria-label','Sticker '+it.id+(it.tipo==='foto'?'':', '+it.dur+' segundos'));
  var im=new Image();im.src=B+'/m/'+it.id+'.webp';im.alt='';im.loading='lazy';im.decoding='async';b.append(im);
  if(it.tipo!=='foto'){var t=document.createElement('span');t.className='dato';t.textContent=(it.tipo==='sonido'?'♪ ':'')+it.dur+' s';b.append(t)}
  grid.append(b)});
 var tot=items.reduce(function(a,i){return a+i.peso},0);
 $('#cuenta').textContent=items.length+(items.length===1?' sticker, ':' stickers, ')+peso(tot);
 barra()}
function zipUrl(ids){return B+'/paquete.zip'+(ids?'?ids='+ids.join(','):'')}
function barra(){
 var v=visibles(),n=sel.size;
 $('#m-normal').hidden=modo;$('#m-sel').hidden=!modo;
 var z=$('#b-zip');z.href=B+'/paquete.wastickers'+(filtro==='todos'?'':'?ids='+v.map(function(i){return i.id}).join(','));
 z.textContent='Para WhatsApp ('+v.length+')';$('#b-orig').href=zipUrl(filtro==='todos'?null:v.map(function(i){return i.id}));$('#b-orig').setAttribute('aria-disabled',v.length?'false':'true');z.setAttribute('aria-disabled',v.length?'false':'true');
 var z2=$('#b-zip2'),ids=Array.from(sel);z2.href=zipUrl(ids);z2.textContent='ZIP ('+n+')';z2.setAttribute('aria-disabled',n?'false':'true');
 $('#b-comp').textContent='Compartir ('+n+')';$('#b-comp').disabled=!n;$('#b-borr').disabled=!n}
function abrir(id){
 var it=porId(id);if(!it)return;actual=it;
 $('#vista').src=B+'/f/'+id+'.webp';
 var f=new Date(it.ts*1000).toLocaleString('es',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'});
 $('#info').textContent='#'+id+', '+f+(it.tipo==='foto'?'':', '+it.dur+' s')+', '+peso(it.peso)+(it.tipo==='sonido'?'. Al compartir va sin sonido; el audio está en el ZIP.':'');
 $('#a-desc').href=B+'/f/'+id+'.webp?d=1';
 var au=$('#a-aud');au.hidden=it.tipo!=='sonido';if(it.tipo==='sonido')au.href=B+'/a/'+id+'.ogg?d=1';
 $('#hoja').showModal()}
async function compartir(ids){
 var lista=ids.map(porId).filter(Boolean).slice(0,30);if(!lista.length)return;
 aviso('Preparando…');
 try{
  var files=await Promise.all(lista.map(async function(it){var r=await fetch(B+'/f/'+it.id+'.webp');return new File([await r.blob()],'sticker_'+it.id+'.webp',{type:'image/webp'})}));
  if(navigator.canShare&&navigator.canShare({files:files})){await navigator.share({files:files});aviso('');return}
 }catch(e){if(e&&e.name==='AbortError'){aviso('');return}}
 location.href='https://wa.me/?text='+encodeURIComponent(lista.map(pubUrl).join('\n'))}
async function borrar(ids){
 if(!ids.length||!confirm(ids.length===1?'¿Borrar este sticker?':'¿Borrar '+ids.length+' stickers?'))return;
 try{
  var r=await fetch(B+'/borrar',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({ids:ids})});
  if(!r.ok)throw 0;var ok=new Set((await r.json()).borrados||[]);
  items=items.filter(function(i){return!ok.has(i.id)});ok.forEach(function(i){sel.delete(i)});
  if($('#hoja').open)$('#hoja').close();pintar();aviso(ok.size+(ok.size===1?' sticker borrado':' stickers borrados'))
 }catch(e){aviso('No se pudo borrar. Intenta otra vez.')}}
$('#lista').addEventListener('click',function(e){var b=e.target.closest('.tile');if(!b)return;var id=+b.dataset.id;
 if(modo){sel.has(id)?sel.delete(id):sel.add(id);b.classList.toggle('on');barra()}else abrir(id)});
document.querySelectorAll('.chip').forEach(function(c){c.addEventListener('click',function(){
 filtro=c.dataset.f;document.querySelectorAll('.chip').forEach(function(x){x.setAttribute('aria-pressed',x===c)});pintar()})});
$('#b-sel').onclick=function(){modo=true;sel.clear();pintar()};
$('#b-cancel').onclick=function(){modo=false;sel.clear();pintar()};
$('#b-comp').onclick=function(){compartir(Array.from(sel))};
$('#b-borr').onclick=function(){borrar(Array.from(sel))};
$('#a-comp').onclick=function(){compartir([actual.id])};
$('#a-borr').onclick=function(){borrar([actual.id])};
$('#a-cerrar').onclick=function(){$('#hoja').close()};
$('#a-link').onclick=async function(){try{await navigator.clipboard.writeText(pubUrl(actual));aviso('Enlace copiado')}catch(e){prompt('Copia este enlace:',pubUrl(actual))}};
$('#hoja').addEventListener('click',function(e){if(e.target===this)this.close()});
pintar();
})();
</script></body></html>
'''


# ---------- clave para usar el bot en PRIVADO ----------

CLAVE_PRIVADO = os.environ.get("CLAVE_PRIVADO", "videxlol")
AUTORIZADOS_ARCHIVO = "autorizados.json"
_AUT_LOCK = threading.Lock()


def _cargar_autorizados() -> set:
    try:
        with open(AUTORIZADOS_ARCHIVO, encoding="utf-8") as f:
            d = json.load(f)
        return set(d) if isinstance(d, list) else set()
    except Exception:
        return set()


_AUTORIZADOS = _cargar_autorizados()


def _autorizado(usuario: str) -> bool:
    with _AUT_LOCK:
        return usuario in _AUTORIZADOS


def _autorizar(usuario: str, si: bool):
    with _AUT_LOCK:
        if si:
            _AUTORIZADOS.add(usuario)
        else:
            _AUTORIZADOS.discard(usuario)
        tmp = AUTORIZADOS_ARCHIVO + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(sorted(_AUTORIZADOS), f)
        os.replace(tmp, AUTORIZADOS_ARCHIVO)


def _cmd_clave(cli, message, chat, usuario, partes):
    arg = partes[1] if len(partes) > 1 else ""
    if arg.lower() == "salir":
        _autorizar(usuario, False)
        cli.send_message(chat, "Listo, cerre tu acceso en privado.", quoted=message)
    elif arg and hmac.compare_digest(arg.lower().encode(), CLAVE_PRIVADO.lower().encode()):
        _autorizar(usuario, True)
        cli.send_message(
            chat, "Clave correcta. Ya puedes usar los comandos por privado. /menu para verlos.",
            quoted=message,
        )
    # clave incorrecta o vacia: no responde nada


# ---------- bot ----------

@client.event(ConnectedEv)
def al_conectar(cli: NewClient, ev: ConnectedEv):
    ESTADO["conectado"] = True
    ESTADO["qr"] = None
    print("Bot conectado a WhatsApp")
    _NSFW_POOL.submit(_nudenet)  # precarga (e instala si falta) el detector del filtro anti porno


# ---------- avisos de WhatsApp: sesion cerrada, ban temporal, version vieja ----------
# Antes, si WhatsApp sacaba al bot ("device removed") el programa se quedaba mudo sin
# decir nada. Ahora se entera, lo avisa claro en la consola y se prepara para vincular
# de nuevo. Cada evento se registra solo si tu version de neonize lo trae.

_ARCHIVO_SESION = "bot_sesion.sqlite3"  # el mismo nombre que NewClient(...) de arriba


def _evento_neonize(nombre):
    try:
        import neonize.events as _eventos

        return getattr(_eventos, nombre, None)
    except Exception:
        return None


def _registrar_aviso(nombre_ev, texto, accion=None, ruidoso=True):
    clase = _evento_neonize(nombre_ev)
    if clase is None:
        return False

    @client.event(clase)
    def _aviso(cli, ev):
        detalle = str(ev).strip().replace("\n", " ")[:300]
        if ruidoso:
            print("=" * 60, flush=True)
            print(f"[AVISO WHATSAPP] {texto}", flush=True)
            if detalle:
                print("detalle:", detalle, flush=True)
            print("=" * 60, flush=True)
        else:
            print(f"[WA] {texto}", flush=True)
        if accion:
            try:
                accion(ev)
            except Exception:
                traceback.print_exc()

    return True


def _reiniciar_para_vincular():
    """WhatsApp saco este dispositivo: la sesion ya no sirve. Borra sus archivos y reinicia
    el programa para vincular de nuevo (QR en /qr, o codigo si pones TELEFONO).
    Si pasa 3 veces en 10 minutos NO reinicia mas (evita un bucle)."""
    time.sleep(3)
    ahora = time.time()
    try:
        n = int(os.environ.get("BOT_REINICIOS", "0") or 0)
        t0 = float(os.environ.get("BOT_REINICIO_T0", "0") or 0)
    except ValueError:
        n, t0 = 0, 0.0
    if ahora - t0 > 600:
        n, t0 = 0, ahora
    n += 1
    if n > 3:
        print(
            "[AVISO] La sesion se cerro 3 veces en 10 minutos: no reinicio mas.\n"
            "Mira en el telefono si el bot sigue en Dispositivos vinculados y si WhatsApp\n"
            "limito el numero. Cuando lo arregles, reinicia el programa a mano.",
            flush=True,
        )
        return
    for sufijo in ("", "-wal", "-shm", "-journal"):
        ruta = os.path.abspath(_ARCHIVO_SESION + sufijo)
        try:
            os.remove(ruta)
        except FileNotFoundError:
            pass
        except Exception as e:
            print("No pude borrar", ruta, "->", repr(e)[:150], flush=True)
    os.environ["BOT_REINICIOS"] = str(n)
    os.environ["BOT_REINICIO_T0"] = str(t0)
    print("Reiniciando para vincular de nuevo...", flush=True)
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:
        pass
    os.execv(sys.executable, [sys.executable] + sys.argv)


def _sesion_cerrada(ev):
    ESTADO["conectado"] = False
    threading.Thread(target=_reiniciar_para_vincular, daemon=True).start()


def _ban_temporal(ev):
    seg = 1800
    try:
        exp = float(getattr(ev, "Expire", 0) or 0)
        if exp > 1e6:  # Go manda la duracion en nanosegundos
            seg = int(exp / 1e9)
        elif exp > 0:
            seg = int(exp)
    except Exception:
        pass
    seg = max(600, min(seg, 86400))
    _FRENO["hasta"] = time.time() + seg
    print(f"[AVISO] El bot deja de enviar mensajes durante {seg // 60} min.", flush=True)


_registrar_aviso(
    "LoggedOutEv",
    "WhatsApp cerro la sesion del bot (dispositivo eliminado). Pudieron quitarlo en el "
    "telefono (Dispositivos vinculados) o WhatsApp lo saco por actividad automatica.",
    _sesion_cerrada,
)
_registrar_aviso("TemporaryBanEv", "WhatsApp puso un BAN TEMPORAL a este numero.", _ban_temporal)
_registrar_aviso(
    "ClientOutdatedEv",
    "WhatsApp dice que esta version de neonize esta vieja. Actualiza con:  pip install -U neonize",
)
_registrar_aviso(
    "StreamReplacedEv",
    "Otra copia del bot se conecto con esta misma sesion. No lo tengas abierto en dos sitios.",
)
_registrar_aviso(
    "ConnectFailureEv",
    "WhatsApp rechazo la conexion (puede ser un limite o bloqueo del numero).",
)
_registrar_aviso("DisconnectedEv", "desconectado de WhatsApp (se reconecta solo)", ruidoso=False)


# Cada chat tiene su cola y su hilo: al_recibir vuelve enseguida (no frena la
# recepcion de WhatsApp), se respeta el orden dentro del chat y un chat lento
# no deja sin respuesta a los demas.
_COLAS_CHAT = {}  # chat -> deque de (cli, message)
_COLAS_CHAT_LOCK = threading.Lock()


def _atender(cli, message):
    try:
        _procesar(cli, message)
    except Exception:
        print("ERROR al procesar un mensaje:")
        traceback.print_exc()


def _vaciar_cola(chat: str):
    while True:
        with _COLAS_CHAT_LOCK:
            cola = _COLAS_CHAT[chat]
            if not cola:
                del _COLAS_CHAT[chat]
                return
            cli, message = cola.popleft()
        _atender(cli, message)


def _encolar(chat: str, cli, message):
    with _COLAS_CHAT_LOCK:
        cola = _COLAS_CHAT.get(chat)
        if cola is not None:  # ya hay un hilo atendiendo este chat
            cola.append((cli, message))
            return
        _COLAS_CHAT[chat] = deque([(cli, message)])
    threading.Thread(target=_vaciar_cola, args=(chat,), daemon=True).start()


@client.event(MessageEv)
def al_recibir(cli: NewClient, message: MessageEv):
    try:
        o = message.Info.MessageSource
        t = obtener_texto(message.Message)
        if t.startswith(("/", "!")):
            print(
                "MSG", "GRUPO" if o.IsGroup else "PRIVADO",
                _jid_str(o.Chat), "de", _jid_str(o.Sender), "->", t[:40], flush=True,
            )
        _encolar(_jid_str(o.Chat), cli, message)
    except Exception:
        print("ERROR en al_recibir:")
        traceback.print_exc()


def _procesar(cli: NewClient, message: MessageEv):
    msg = message.Message
    texto = obtener_texto(msg)
    if _ban_revisar(cli, message):
        return
    if _antilink_revisar(cli, message, msg, texto):
        return
    if _groserias_revisar(cli, message, msg, texto):
        return
    if _nsfw_revisar(cli, message, msg, texto):
        return
    if _add_recibir(cli, message, msg, texto):
        return
    if not texto:
        return

    origen = message.Info.MessageSource
    chat = origen.Chat
    remitente = origen.Sender
    partes = texto.split()
    cmd = partes[0].lower()
    usuario = _jid_str(remitente)
    libre = bool(origen.IsFromMe)

    # PRIVADO: el bot no responde a nadie hasta que escriba /clave TU_CLAVE.
    # En grupos no hace falta (y la clave escrita en un grupo se ignora).
    if not origen.IsGroup:
        if cmd in ("/clave", "!clave"):
            _cmd_clave(cli, message, chat, usuario, partes)
            return
        if not _autorizado(usuario):
            return  # silencio total
    elif cmd in ("/clave", "!clave"):
        return

    if cmd in ("/bot", "!bot"):
        _cmd_bot(cli, message, chat, origen, partes)
        return

    # /bot off: silencio total, salvo los comandos de moderacion de un admin
    if origen.IsGroup and _bot_apagado(_jid_str(chat)):
        if cmd not in CMDS_MODERACION or not _es_admin(cli, chat, origen, duda=False):
            return

    if cmd in ("/antilink", "!antilink"):
        _cmd_antilink(cli, message, chat, origen, partes)
        return

    if cmd in ("/ban", "!ban", "/banear"):
        _cmd_ban(cli, message, chat, origen, partes)
        return

    if cmd in ("/unban", "!unban", "/desban"):
        _cmd_unban(cli, message, chat, origen, partes)
        return

    if cmd in ("/baneados", "!baneados"):
        _cmd_baneados(cli, message, chat, origen, partes)
        return

    if cmd in ("/unbane", "!unbane"):
        _cmd_unbane(cli, message, chat, origen, partes)
        return

    if cmd in ("/linkw", "!linkw"):
        _cmd_linkw(cli, message, chat, origen, partes)
        return

    if cmd in ("/groserias", "!groserias"):
        _cmd_groserias(cli, message, chat, origen, partes)
        return

    if cmd in ("/nsfw", "!nsfw", "/antiporno"):
        _cmd_nsfw(cli, message, chat, origen, partes)
        return

    if cmd in ("/full", "!full"):
        _cmd_full(cli, message, chat, origen, partes)
        return

    if cmd in ("/stikers", "/stickers", "!stikers"):
        _cmd_stikers(cli, message, chat, usuario, libre, partes)
        return

    if cmd in ("/link", "!link"):
        _cmd_link(cli, message, chat, usuario, libre, partes)
        return

    if cmd in ("/galeria", "!galeria", "/gallery"):
        _cmd_galeria(cli, message, chat, origen, usuario, libre, partes)
        return

    if cmd in ("/paquete", "!paquete", "/pack"):
        _cmd_paquete(cli, message, chat, usuario, libre, partes)
        return

    if cmd[:1] in ("/", "!") and cmd[1:] in ("menu", "ayuda", "help", "comandos"):
        try:
            cli.send_message(chat, _ayuda(), quoted=message)
        except Exception:
            print("ERROR enviando /menu:")
            traceback.print_exc()
            try:
                _send_original(chat, _ayuda())
            except Exception:
                traceback.print_exc()
        return

    if cmd == "/cola":
        with _COLA_LOCK:
            a, e = _COLA["activos"], _COLA["esperando"]
        cli.send_message(
            chat, f"Trabajando: {a}/{MAX_SIMULTANEOS}. En cola: {e}.", quoted=message
        )
        return

    if cmd in ("/tiktok", "/tt"):
        url = partes[1] if len(partes) > 1 else ""
        if not _RE_TT.match(url):
            cli.send_message(
                chat, "Uso: /tiktok URL  (mp3 = audio, /SV = sticker)",
                quoted=message,
            )
            return
        extras = [p.lower() for p in partes[2:]]
        cmd_stk = next((p for p in extras if p in ("/sv", "/sva", "/svn")), None)
        if cmd_stk:  # /tiktok URL /SV -> sticker con el video de TikTok
            formato, malo = _formato_de(extras)
            if malo:
                cli.send_message(chat, f"Formato {malo} no valido. Mira /formatos.", quoted=message)
                return
            if not libre and _tt_repetido(usuario, url, cmd_stk + formato):
                cli.send_message(chat, "Ya pediste ese TikTok hace poco. Espera unos minutos.", quoted=message)
                return
            print("Comando recibido: /tiktok", url, cmd_stk)
            _ejecutar(cli, chat, message, "sticker de TikTok", _tt_sticker, url, cmd_stk, formato)
            return
        solo_audio = any(p in ("mp3", "audio") for p in extras)
        if not libre and _tt_repetido(usuario, url, solo_audio):
            cli.send_message(
                chat, "Ya pediste ese TikTok hace poco. Espera unos minutos.",
                quoted=message,
            )
            return
        print("Comando recibido: /tiktok", url)
        _ejecutar(cli, chat, message, "descarga de TikTok", _tt_descargar, url, solo_audio)
        return

    if cmd in CMDS_REDES:
        _cmd_red(cli, message, chat, usuario, libre, cmd, partes)
        return

    if cmd == "/yts":
        consulta = " ".join(partes[1:])[:150]
        if not consulta:
            cli.send_message(chat, "Uso: /yts nombre del video o cancion", quoted=message)
            return
        _ejecutar(cli, chat, message, "busqueda en YouTube", _yt_buscar, consulta)
        return

    if cmd == "/add":
        _cmd_add(cli, message, msg, chat, usuario, partes)
        return

    if cmd == "/cancelar":
        with _ADD_LOCK:
            habia = _ADD.pop((_jid_str(chat), usuario), None)
        if habia is not None:
            cli.send_message(chat, "Cancelado.", quoted=message)
        return

    if cmd == "/formatos":
        cli.send_message(chat, TEXTO_FORMATOS, quoted=message)
        return

    if cmd in ("/voz", "/efecto"):
        efecto = partes[1].lower() if len(partes) > 1 else ""
        media = _media_para_mp3(msg)
        if (cmd == "/efecto" and efecto not in EFECTOS) or media is None:
            cli.send_message(
                chat,
                "Responde a un audio o video con /voz o /efecto NOMBRE\nEfectos: " + ", ".join(EFECTOS),
                quoted=message,
            )
            return
        _ejecutar(cli, chat, message, "nota de voz", _hacer_voz, media,
                  efecto if cmd == "/efecto" else "")
        return

    if cmd == "/mp3":
        media = _media_para_mp3(msg)
        if media is None:
            cli.send_message(chat, "Responde a un video o audio con /mp3.", quoted=message)
            return
        _ejecutar(cli, chat, message, "conversion a mp3", _hacer_mp3, media)
        return

    if cmd in ("/ping", "!ping"):
        cli.send_message(chat, f"pong\nActivo hace {_tiempo_activo()}", quoted=message)
        return

    if cmd == "!grupo":
        nombre = " ".join(partes[1:]) or "Grupo nuevo"
        try:
            info = cli.create_group(nombre, [remitente])
            cli.send_message(chat, f"Grupo '{nombre}' creado.")
            gid = getattr(info, "JID", None)
            if gid is not None:
                cli.send_message(gid, "Hola, grupo creado por el bot.")
        except Exception as e:
            print("Error creando grupo:", e)
            cli.send_message(chat, "No pude crear el grupo.")
        return

    if cmd == "/toimg":
        st = _buscar_sticker(msg)
        if st is None:
            cli.send_message(chat, "Responde a un sticker con /toimg.", quoted=message)
            return
        _ejecutar(cli, chat, message, "conversion de sticker", _hacer_toimg, st)
        return

    if cmd not in ("/sv", "/sva", "/svn", "/stk"):
        return
    print(f"Comando recibido: {cmd}")

    media, tipo = buscar_media(msg)
    if media is None:
        return  # sin video/foto: no responde nada
    if cmd in ("/sv", "/sva", "/svn") and tipo != "video":
        cli.send_message(chat, "Ese comando necesita un video.", quoted=message)
        return
    if cmd == "/stk" and tipo != "imagen":
        cli.send_message(chat, "/stk necesita una foto.", quoted=message)
        return

    formato, malo = _formato_de(partes[1:])
    if malo:
        cli.send_message(chat, f"Formato {malo} no valido. Mira /formatos.", quoted=message)
        return
    _ejecutar(cli, chat, message, "sticker", _hacer_sticker, cmd, media, formato)


def pedir_codigo_vinculacion():
    """Pide el codigo de 8 caracteres. Hay que hacerlo con el socket ya
    conectado y sin sesion, por eso corre en un hilo con reintentos."""
    pedir = getattr(client, "pair_phone", None) or getattr(client, "PairPhone")
    for intento in range(1, 9):
        time.sleep(5)
        if ESTADO["conectado"]:
            return
        try:
            codigo = pedir(TELEFONO, True)
            ESTADO["codigo"] = codigo
            print("=" * 40)
            print("CODIGO DE VINCULACION:", codigo)
            print("=" * 40)
            return
        except Exception as e:
            print(f"Intento {intento}/8 pidiendo codigo fallo:", e)
    print("No pude pedir el codigo. Usa el QR en /qr")


if __name__ == "__main__":
    threading.Thread(target=revisar_herramientas, daemon=True).start()
    iniciar_servidor_qr()
    if TELEFONO:
        threading.Thread(target=pedir_codigo_vinculacion, daemon=True).start()
    if DISCRETO:
        print("[DISCRETO] activo: envios con ritmo humano, topes en grupos y aviso si cierran la sesion", flush=True)
    client.connect()  # bloquea; sin TELEFONO muestra un QR en la terminal
