"""Dobles de prueba compartidos por los tests de los conectores."""
import httpx

from dashboard.fuentes import SinConectar


class TokensFalsos:
    """Hace de oauth.Tokens: manda las peticiones a un MockTransport sin pedir tokens."""

    def __init__(self, manejar, cuentas=("ana",)):
        self.http = httpx.AsyncClient(transport=httpx.MockTransport(manejar))
        self._cuentas = list(cuentas)

    def cuenta_unica(self, servicio):
        if not self._cuentas:
            raise SinConectar("Conecta la cuenta desde el PC")
        return self._cuentas[0]

    async def pedir(self, servicio, cuenta, metodo, url, **kwargs):
        respuesta = await self.http.request(metodo, url, **kwargs)
        respuesta.raise_for_status()
        return respuesta
