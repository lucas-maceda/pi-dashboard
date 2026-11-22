import httpx
import pytest
from falsos import TokensFalsos

from dashboard.conectores.gmail import espec_gmail, obtener_gmail, remitente


def _mensaje(mid, de, ms):
    return {"id": mid, "internalDate": str(ms), "payload": {"headers": [{"name": "From", "value": de}]}}


MENSAJES = {
    "m1": _mensaje("m1", '"Ana López" <ana@x.com>', 1700000000000),
    "m2": _mensaje("m2", "bob@x.com", 1699996400000),
}


def _manejador(lista, peticiones):
    def manejar(p):
        peticiones.append(p)
        if p.url.path.endswith("/messages"):
            return httpx.Response(200, json=lista)
        return httpx.Response(200, json=MENSAJES[p.url.path.rsplit("/", 1)[1]])
    return manejar


def test_remitente():
    assert remitente(MENSAJES["m1"]) == "Ana López"
    assert remitente(MENSAJES["m2"]) == "bob@x.com"
    assert remitente({"payload": {}}) == "(desconocido)"


@pytest.mark.anyio
async def test_cuenta_no_leidos_y_lista_remitentes_con_cache():
    peticiones, cache = [], {}
    tokens = TokensFalsos(_manejador({"messages": [{"id": "m1"}, {"id": "m2"}]}, peticiones))
    dato = await obtener_gmail(tokens, "a@gmail.com", cache)
    assert dato == {"no_leidos": 2, "hay_mas": False, "mensajes": [
        {"de": "Ana López", "fecha": "2023-11-14T22:13:20+00:00"},
        {"de": "bob@x.com", "fecha": "2023-11-14T21:13:20+00:00"},
    ]}
    assert peticiones[0].url.params.get_list("labelIds") == ["INBOX", "UNREAD", "CATEGORY_PERSONAL"]
    assert peticiones[1].url.params["metadataHeaders"] == "From"
    assert len(peticiones) == 3
    await obtener_gmail(tokens, "a@gmail.com", cache)
    assert len(peticiones) == 4  # los remitentes ya estaban en caché


@pytest.mark.anyio
async def test_hay_mas_y_la_cache_olvida_los_leidos():
    peticiones, cache = [], {"viejo": {"de": "x", "fecha": "y"}}
    tokens = TokensFalsos(_manejador({"messages": [{"id": "m2"}], "nextPageToken": "t"}, peticiones))
    dato = await obtener_gmail(tokens, "a@gmail.com", cache)
    assert dato["hay_mas"] is True and dato["no_leidos"] == 1
    assert set(cache) == {"m2"}


@pytest.mark.anyio
async def test_bandeja_vacia():
    tokens = TokensFalsos(_manejador({"resultSizeEstimate": 0}, []))
    assert await obtener_gmail(tokens, "a@gmail.com", {}) == {"no_leidos": 0, "hay_mas": False, "mensajes": []}


def test_remitente_con_palabras_codificadas():
    # «José Pérez» en base64 y «María» en quoted-printable
    m = _mensaje("m", "=?UTF-8?B?Sm9zw6kgUMOpcmV6?= <jose@x.com>", 0)
    assert remitente(m) == "José Pérez"
    assert remitente(_mensaje("m", "=?UTF-8?Q?Mar=C3=ADa?= <m@x.com>", 0)) == "María"


@pytest.mark.anyio
async def test_mensaje_borrado_entre_la_lista_y_la_consulta():
    cache = {}

    def manejar(p):
        if p.url.path.endswith("/messages"):
            return httpx.Response(200, json={"messages": [{"id": "m1"}, {"id": "borrado"}, {"id": "m2"}]})
        if p.url.path.endswith("/borrado"):
            return httpx.Response(404)
        return httpx.Response(200, json=MENSAJES[p.url.path.rsplit("/", 1)[1]])

    dato = await obtener_gmail(TokensFalsos(manejar), "a@gmail.com", cache)
    assert dato["no_leidos"] == 3
    assert [m["de"] for m in dato["mensajes"]] == ["Ana López", "bob@x.com"]
    assert set(cache) == {"m1", "m2"}


def test_espec_gmail_solo_con_cuenta():
    crear = espec_gmail(tokens=None)
    assert crear({"id": "w", "tipo": "gmail", "config": {"cuenta": None}}) is None
    espec = crear({"id": "w", "tipo": "gmail", "config": {"cuenta": "a@gmail.com"}})
    assert espec.id == "gmail:a@gmail.com" and espec.intervalo == 60


def test_remitente_con_coma_en_el_nombre_codificado():
    m = _mensaje("m", "=?UTF-8?Q?P=C3=A9rez,_Jos=C3=A9?= <j@x.com>", 0)
    assert remitente(m) == "Pérez, José"


def test_remitente_con_texto_parecido_al_marcador_no_falla():
    assert remitente(_mensaje("m", "PALABRA0X <a@b.com>", 0)) == "PALABRA0X"
    assert remitente(_mensaje("m", '"PALABRA5X" <a@b.com>', 0)) == "PALABRA5X"
    assert remitente(_mensaje("m", "\x000\x00 <a@b.com>", 0)) != ""
