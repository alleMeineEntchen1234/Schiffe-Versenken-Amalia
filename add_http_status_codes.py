import pathlib

from fastapi import FastAPI, Response
from utils import Jinja2Templates

templates = Jinja2Templates(pathlib.Path(__file__).parent / "templates")

messages = {
    400: (
        "BAD_REQUEST",
        "Ungültige Anfrage",
        "Der Server kann die Anfrage aufgrund einer fehlerhaften Syntax des Clients nicht verstehen und verarbeiten. Dies deutet oft auf einen Fehler in der Anfrage selbst hin, wie z.B. eine falsch formatierte URL, ungültige JSON-Daten oder fehlende Parameter.",
    ),
    401: (
        "UNAUTHORIZED",
        "Nicht autorisiert",
        "Die Anfrage erfordert eine Benutzerauthentifizierung. Der Client muss sich identifizieren, um Zugriff auf die angeforderte Ressource zu erhalten. Dies passiert häufig, wenn der Benutzer nicht angemeldet ist oder ein ungültiges Authentifizierungstoken verwendet.",
    ),
    402: (
        "PAYMENT_REQUIRED",
        "Zahlung erforderlich",
        "Dieser Statuscode ist für zukünftige Verwendungszwecke reserviert und wird derzeit nicht standardmäßig genutzt. Er war ursprünglich für digitale Zahlungen und Micropayments gedacht, bei denen eine Zahlung notwendig ist, um die Anfrage abzuschließen.",
    ),
    403: (
        "FORBIDDEN",
        "Verboten",
        "Die Anfrage war gültig, aber der Server lehnt die Ausführung ab. Im Gegensatz zu 401 ist hier keine Authentifizierung hilfreich, da der Benutzer grundsätzlich keine Berechtigung hat, auf die Ressource zuzugreifen. Dies könnte daran liegen, dass die Zugriffsrechte des Benutzers nicht ausreichen.",
    ),
    404: (
        "NOT_FOUND",
        "Nicht gefunden",
        "Die angeforderte Ressource (z.B. eine Webseite, eine API-Endpunkt) wurde auf dem Server nicht gefunden. Dies ist einer der häufigsten HTTP-Fehler und bedeutet, dass die URL nicht auf eine existierende Ressource verweist.",
    ),
    405: (
        "METHOD_NOT_ALLOWED",
        "Methode nicht erlaubt",
        "Die vom Client verwendete HTTP-Methode (z.B. GET, POST, PUT) ist für die angeforderte Ressource nicht zulässig. Der Server kann die Ressource zwar identifizieren, aber die gewählte Methode wird für diesen Endpunkt nicht unterstützt.",
    ),
    406: (
        "NOT_ACCEPTABLE",
        "Nicht akzeptabel",
        "Der Server kann keine Repräsentation der angeforderten Ressource liefern, die mit den im 'Accept'-Header der Anfrage angegebenen Kriterien des Clients übereinstimmt. Das kann zum Beispiel bei nicht unterstützten Medientypen (z.B. XML statt JSON) passieren.",
    ),
    407: (
        "PROXY_AUTHENTICATION_REQUIRED",
        "Proxy-Authentifizierung erforderlich",
        "Der Client muss sich beim Proxy-Server authentifizieren, bevor er die eigentliche Anfrage an den Zielserver weiterleiten kann.",
    ),
    408: (
        "REQUEST_TIMEOUT",
        "Zeitüberschreitung der Anfrage",
        "Der Server hat innerhalb der ihm vorgegebenen Zeit keine vollständige Anfrage vom Client erhalten. Der Client hat die Verbindung möglicherweise zu langsam aufgebaut oder die Anfrage abgebrochen.",
    ),
    409: (
        "CONFLICT",
        "Konflikt",
        "Die Anfrage konnte aufgrund eines Konflikts mit dem aktuellen Zustand der Zielressource nicht abgeschlossen werden. Ein Beispiel wäre der Versuch, eine Datei zu erstellen, die bereits existiert, oder einen Datensatz zu aktualisieren, der von einem anderen Benutzer geändert wurde.",
    ),
    410: (
        "GONE",
        "Verschwunden",
        "Die angeforderte Ressource ist nicht mehr verfügbar und es ist unwahrscheinlich, dass sie in Zukunft wieder verfügbar sein wird. Dieser Status ist dauerhaft und sollte Suchmaschinen oder Clients signalisieren, dass die Ressource gelöscht wurde.",
    ),
    411: (
        "LENGTH_REQUIRED",
        "Länge erforderlich",
        "Der Server lehnt die Anfrage ab, weil der 'Content-Length'-Header nicht vorhanden ist und für die angeforderte Methode (z.B. POST) benötigt wird.",
    ),
    412: (
        "PRECONDITION_FAILED",
        "Vorbedingung fehlgeschlagen",
        "Eine oder mehrere der in den Anfrage-Headern gestellten Vorbedingungen (z.B. 'If-Match', 'If-None-Match') sind fehlgeschlagen. Dies wird oft verwendet, um 'optimistic locking' zu implementieren und Konflikte bei der gleichzeitigen Bearbeitung von Ressourcen zu verhindern.",
    ),
    413: (
        "REQUEST_ENTITY_TOO_LARGE",
        "Anfrageentität zu groß",
        "Die Anfrage ist größer, als der Server verarbeiten kann. Dies tritt häufig auf, wenn der Client versucht, eine zu große Datei hochzuladen.",
    ),
    414: (
        "REQUEST_URI_TOO_LONG",
        "Anfrage-URI zu lang",
        "Die vom Client angegebene URL ist zu lang, als dass der Server sie verarbeiten könnte. Dies geschieht selten, kann aber bei zu vielen oder zu großen Parametern in der URL vorkommen.",
    ),
    415: (
        "UNSUPPORTED_MEDIA_TYPE",
        "Nicht unterstützter Medientyp",
        "Der Server kann den Medientyp (im 'Content-Type'-Header angegeben) der Anfrage nicht verarbeiten. Zum Beispiel wird eine Anfrage mit 'application/xml' an einen Endpunkt gesendet, der nur 'application/json' akzeptiert.",
    ),
    416: (
        "REQUESTED_RANGE_NOT_SATISFIABLE",
        "Angeforderter Bereich nicht erfüllbar",
        "Der Client hat in einer Bereichsanfrage (z.B. beim Streamen von Videos) einen Bereich angefordert, der außerhalb der Ressource liegt. Zum Beispiel versucht der Client, Daten ab dem 1000. Byte aus einer Datei zu laden, die nur 500 Byte groß ist.",
    ),
    417: (
        "EXPECTATION_FAILED",
        "Erwartung fehlgeschlagen",
        "Der Server kann die in der Anfrage im 'Expect'-Header angegebene Erwartung nicht erfüllen.",
    ),
    418: (
        "IM_A_TEAPOT",
        "Ich bin eine Teekanne",
        "Dies ist ein Scherz-Statuscode aus einem alten RFC, der im Rahmen der Hyper Text Coffee Pot Control Protocol-Spezifikation (HTCPCP) definiert wurde. Er wird manchmal in Easter Eggs verwendet.",
    ),
    421: (
        "MISDIRECTED_REQUEST",
        "Fehlgeleitete Anfrage",
        "Die Anfrage wurde an einen Server gesendet, der nicht in der Lage ist, eine Antwort zu erstellen. Dies kann bei HTTP/2-Anfragen über TLS auftreten, wenn die Anfrage an einen Server gesendet wird, der nicht mit dem konfigurierten Zertifikat übereinstimmt.",
    ),
    422: (
        "UNPROCESSABLE_ENTITY",
        "Nicht verarbeitbare Entität",
        "Die Anfrage ist syntaktisch korrekt, aber die enthaltenen semantischen Anweisungen sind fehlerhaft. Dies wird häufig von Web-Frameworks verwendet, wenn die Validierung der gesendeten Daten fehlschlägt, obwohl das Format korrekt ist (z.B. falsche Werte in Feldern).",
    ),
    423: (
        "LOCKED",
        "Gesperrt",
        "Die Ressource, auf die zugegriffen werden soll, ist gesperrt. Dieser Statuscode wird oft im Zusammenhang mit WebDAV (Web-based Distributed Authoring and Versioning) verwendet.",
    ),
    424: (
        "FAILED_DEPENDENCY",
        "Fehlgeschlagene Abhängigkeit",
        "Die Methode konnte nicht auf der Ressource angewendet werden, weil eine Abhängigkeit nicht erfüllt wurde. Beispielsweise schlug die Anfrage fehl, weil eine zuvor notwendige Anfrage nicht erfolgreich war.",
    ),
    425: (
        "TOO_EARLY",
        "Zu früh",
        "Die Anfrage ist zu früh, da der Server erwartet, dass der Client die Anfrage erst nach einer gewissen Wartezeit sendet, um Wiederholungsangriffe zu verhindern.",
    ),
    426: (
        "UPGRADE_REQUIRED",
        "Upgrade erforderlich",
        "Der Client sollte ein anderes Protokoll verwenden. Der Server sendet diesen Status, um den Client aufzufordern, auf ein neueres Protokoll (z.B. von HTTP/1.1 auf HTTP/2) zu wechseln.",
    ),
    428: (
        "PRECONDITION_REQUIRED",
        "Vorbedingung erforderlich",
        "Der Server verlangt, dass die Anfrage bedingt ist. Der Client muss einen 'If-Match' oder 'If-Unmodified-Since' Header hinzufügen, um sicherzustellen, dass er auf der aktuellen Version der Ressource arbeitet.",
    ),
    429: (
        "TOO_MANY_REQUESTS",
        "Zu viele Anfragen",
        "Der Client hat in einem bestimmten Zeitraum zu viele Anfragen gesendet ('rate limiting'). Dies soll Server vor Missbrauch und Überlastung schützen.",
    ),
    431: (
        "REQUEST_HEADER_FIELDS_TOO_LARGE",
        "Anfrage-Header-Felder zu groß",
        "Der Server kann die Anfrage nicht verarbeiten, da die kombinierten Header-Felder zu groß sind. Dies kann bei zu vielen Cookies oder zu großen Authentifizierungs-Token auftreten.",
    ),
    451: (
        "UNAVAILABLE_FOR_LEGAL_REASONS",
        "Aus rechtlichen Gründen nicht verfügbar",
        "Der Zugriff auf die angeforderte Ressource ist aus rechtlichen Gründen gesperrt, z.B. aufgrund von Zensur oder Urheberrechtsverletzungen. Der Name leitet sich von dem Roman Fahrenheit 451 ab.",
    ),
    500: (
        "INTERNAL_SERVER_ERROR",
        "Interner Serverfehler",
        "Ein generischer Fehler, der auftritt, wenn der Server auf ein unerwartetes Problem stößt, das die Verarbeitung der Anfrage verhindert. Dies ist ein Sammelbegriff für serverseitige Probleme, die nicht genauer spezifiziert werden können.",
    ),
    501: (
        "NOT_IMPLEMENTED",
        "Nicht implementiert",
        "Der Server kennt die Anfragemethode, kann sie aber nicht unterstützen. Dies deutet darauf hin, dass die Funktionalität für die angeforderte Methode (z.B. ein neuer HTTP-Methoden-Standard) nicht auf dem Server implementiert ist.",
    ),
    502: (
        "BAD_GATEWAY",
        "Bad Gateway",
        "Der Server fungiert als Gateway oder Proxy und hat eine ungültige Antwort von einem Upstream-Server (dem Server, von dem er die Daten erhalten sollte) erhalten. Dies tritt oft bei Fehlern zwischen Web-Servern und ihren Backend-Diensten auf.",
    ),
    503: (
        "SERVICE_UNAVAILABLE",
        "Dienst nicht verfügbar",
        "Der Server ist derzeit nicht in der Lage, Anfragen zu bearbeiten, oft aufgrund von Überlastung oder Wartungsarbeiten. Dies ist ein temporärer Zustand, der sich voraussichtlich wieder beheben wird.",
    ),
    504: (
        "GATEWAY_TIMEOUT",
        "Gateway-Zeitüberschreitung",
        "Der Server agiert als Gateway und hat von dem Upstream-Server, auf den er zugreifen sollte, innerhalb der erlaubten Zeit keine Antwort erhalten. Ähnlich wie 502, aber hier geht es um eine Zeitüberschreitung.",
    ),
    505: (
        "HTTP_VERSION_NOT_SUPPORTED",
        "HTTP-Version nicht unterstützt",
        "Der Server unterstützt die vom Client in der Anfrage verwendete HTTP-Version nicht.",
    ),
    506: (
        "VARIANT_ALSO_NEGOTIATES",
        "Variante verhandelt ebenfalls",
        "Der Server hat eine Konfigurationsschleife festgestellt. Die ausgewählte Variante zur Repräsentation der Ressource verhandelt selbst wieder über Transparente-Inhaltsverhandlungen und ist daher keine korrekte Endpunkt-Ressource.",
    ),
    507: (
        "INSUFFICIENT_STORAGE",
        "Unzureichender Speicher",
        "Die Methode konnte nicht auf der Ressource angewendet werden, da der Server nicht genügend Speicherplatz hat, um die Anfrage abzuschließen. Dies ist oft im Zusammenhang mit WebDAV zu sehen.",
    ),
    508: (
        "LOOP_DETECTED",
        "Schleife erkannt",
        "Der Server hat eine endlose Schleife bei der Verarbeitung der Anfrage erkannt, oft im Zusammenhang mit WebDAV-Bindungen und Weiterleitungen.",
    ),
    510: (
        "NOT_EXTENDED",
        "Nicht erweitert",
        "Die Anfrage erfordert weitere Erweiterungen, die vom Server nicht unterstützt werden.",
    ),
    511: (
        "NETWORK_AUTHENTICATION_REQUIRED",
        "Netzwerkauthentifizierung erforderlich",
        "Der Client muss sich beim Netzwerk, um die Anfrage senden zu können. Dies ist häufig bei Captive Portals in öffentlichen Netzwerken (z.B. WLAN) der Fall, wo man zuerst die Nutzungsbedingungen akzeptieren muss.",
    ),
}


def _add_http_status(app: FastAPI, code, en, de, text):
    def render_template(request, exc):
        from main import consts
        from main import index
        from utils import url_for

        return templates.TemplateResponse(
            request,
            "http_status.html",
            {
                "code": code,
                "name_en": en,
                "name_de": de,
                "text": text,
                **consts(),
                "home_url": url_for(index),
            },
            status_code=code,
        )

    app.add_exception_handler(code, render_template)


def add_http_status_codes(app: FastAPI):
    for code, (en, de, text) in messages.items():
        _add_http_status(app, code, en, de, text)
    add_dependency_response(app)


def add_dependency_response(app: FastAPI):
    def render_template(request, exc):
        return exc.response

    app.add_exception_handler(DependencyResponse, render_template)


class DependencyResponse(Exception):
    def __init__(self, response: Response, *args: object) -> None:
        self.response = response
        super().__init__(*args)
