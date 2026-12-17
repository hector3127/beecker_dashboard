"""Clockify identity discovery for imported Planilla Master personnel."""

import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from apps.capacidad.constants import MONTH_PATTERN
from apps.clockify.constants import FORBIDDEN_STATUS, SUCCESS_STATUS_LIMIT
from apps.clockify.services.clockify_client import ClockifyClient
from apps.gse.exceptions import GseError
from apps.gse.services.base_writer import SheetStore
from core.exceptions import DashboardError, describe_error
from core.utils.locks import LockTimeoutError, script_lock
from core.utils.text import to_text

"""BKD.100.015 - IDs de Clockify
Busca usuarios o IDs del mes sincronizado y guarda vínculos locales de RH.
Los libros de Planilla y Bandas/rol permanecen en modo de sólo lectura.
"""

USERS_PAGE_SIZE = 200
USERS_MAX_PAGES = 1000
USERS_TIME_LIMIT_SECONDS = 40
LOCK_SECONDS = 5
SOURCE_USERS = "Lista de usuarios"
NOTICE_REPORT = (
    "La clave no permitió listar usuarios. Se obtuvieron los IDs presentes "
    "en la base local del mes; puedes elegir otro mes para completar "
    "pendientes."
)
NOTICE_USERS = (
    "Vínculos guardados en la base local de Planilla Máster. "
    "Las coincidencias ambiguas quedan pendientes; no se modifican hojas."
)

JsonObject = dict[str, Any]
Candidate = tuple[str, str]


class IdentityRecord(Protocol):
    """The identity fields shared by local and legacy report records."""

    resource: str
    user_id: str


MonthHours = Callable[[str, bool, list[str] | None], Sequence[IdentityRecord]]


@dataclass(frozen=True)
class LocalIdentity:
    """An identity observed in synchronized hours; no invented hour values."""

    resource: str
    user_id: str


def local_month_identities(month, force=False, project_ids=None):
    """Only positive local identity evidence, without downloading hours."""
    from apps.datastore.models import ClockifyTimeEntry

    return [
        LocalIdentity(name, uid)
        for name, uid in (
            ClockifyTimeEntry.objects.filter(month=month + "-01")
            .exclude(user_id="")
            .values_list("user_name", "user_id")
            .distinct()
        )
    ]


@dataclass(frozen=True, slots=True)
class IdsContext:
    """Lo que necesita la busqueda de IDs de Clockify."""

    sheets: SheetStore | None
    client: ClockifyClient | None
    workspace: str
    load_month_hours: MonthHours
    clock: Callable[[], float] = time.monotonic


def get_clockify_ids(
    context: IdsContext,
    month: object,
    report_only: object,
) -> JsonObject:
    """
    Busca IDs de Clockify y los vincula a Planilla Máster en la base local.

    Args:
        context: Hojas, cliente de Clockify y reporte del mes.
        month: Mes YYYY-MM para el reporte cuando no hay lista de usuarios.
        report_only: Salta la lista de usuarios y usa solo el reporte.

    Returns:
        {"ok", "guardados", "pendientes", "fuente", "aviso"} o
        {"ok": False, "error"}.
    """
    try:
        return find_and_save_ids(context, month, bool(report_only))
    except DashboardError as error:
        return {"ok": False, "error": describe_error(error)}


def find_and_save_ids(
    context: IdsContext,
    month: object,
    report_only: bool,
) -> JsonObject:
    """
    Reune los candidatos y los guarda.

    Raises:
        GseError: Cuando el mes, Clockify o Planilla Máster no sirven.
    """
    if not isinstance(month, str) or not MONTH_PATTERN.fullmatch(month):
        raise GseError("Mes inválido.")
    if month < "2026-01":
        raise GseError(
            "Los vínculos de Planilla Máster se consultan desde 2026."
        )

    from apps.profitability.workforce_identities import require_workforce

    source_hr = require_workforce()
    expected = (
        source_hr.pk,
        source_hr.revision,
        source_hr.fingerprint,
        source_hr.synced_at,
    )
    candidates: list[Candidate] = []
    source = SOURCE_USERS

    if not report_only:
        if context.client is None or not context.workspace:
            raise GseError("Clockify no está configurado.")

        users = list_users(context)

        if users is None:
            report_only = True
        else:
            candidates.extend(users)

    if report_only:
        source = f"Clockify local · {month}"
        records = context.load_month_hours(month, False, None)
        candidates.extend(
            (record.resource, record.user_id)
            for record in records
            if record.user_id
        )

    result = save_ids(context.sheets, candidates, expected)
    result["fuente"] = source
    result["aviso"] = (
        NOTICE_REPORT + " " + NOTICE_USERS if report_only else NOTICE_USERS
    )

    return result


def list_users(context: IdsContext) -> list[Candidate] | None:
    """
    Lista nombre e ID de los usuarios del workspace.

    Args:
        context: Hojas, cliente de Clockify y reporte del mes.

    Returns:
        Los usuarios, o None si la clave no puede listarlos (HTTP 403).

    Raises:
        GseError: Cuando Clockify falla o la lista no termina a tiempo.
    """
    client = context.client
    assert client is not None
    started = context.clock()
    users: list[Candidate] = []

    for page in range(1, USERS_MAX_PAGES + 1):
        response = client.get_users_page(
            context.workspace,
            page,
            USERS_PAGE_SIZE,
        )

        if response.status_code == FORBIDDEN_STATUS:
            return None

        if response.status_code >= SUCCESS_STATUS_LIMIT:
            raise GseError(
                f"Clockify HTTP {response.status_code} al listar usuarios.",
            )

        page_users = read_users(response)
        users.extend(
            (to_text(item.get("name")), item_id(item)) for item in page_users
        )

        if len(page_users) < USERS_PAGE_SIZE:
            return users

        if context.clock() - started > USERS_TIME_LIMIT_SECONDS:
            raise GseError(
                "Listado de usuarios demasiado largo; no se guardaron IDs "
                "parciales.",
            )

    raise GseError("No se completó la lista de usuarios.")


def read_users(response: Any) -> list[JsonObject]:
    """
    Lista de usuarios de una pagina (arreglo o {"users": [...]}).

    Raises:
        GseError: Cuando la respuesta no trae la lista.
    """
    try:
        data = response.json()
    except ValueError as error:
        raise GseError("Clockify no devolvio JSON valido.") from error

    users = data.get("users") if isinstance(data, dict) else data

    if not isinstance(users, list):
        raise GseError("Respuesta sin lista de usuarios.")

    return users


def item_id(item: JsonObject) -> str:
    """ID de un usuario como texto; vacio si no trae."""
    return to_text(item.get("id")) if item.get("id") else ""


def save_ids(
    sheets: SheetStore | None, candidates: Sequence[Candidate], expected=None
) -> JsonObject:
    """Save local Planilla identity links; the sheet argument is never used."""
    try:
        with script_lock(LOCK_SECONDS):
            return write_ids(sheets, candidates, expected)
    except LockTimeoutError as error:
        raise GseError(
            "Los vínculos están siendo actualizados. Reintenta."
        ) from error


def write_ids(
    sheets: SheetStore | None, candidates: Sequence[Candidate], expected=None
) -> JsonObject:
    """Compatibility entry point with no worksheet writes or column inserts."""
    from apps.profitability.workforce_identities import save_workforce_ids

    return save_workforce_ids(candidates, expected)
