"""Acceso a Azure DevOps con la configuracion y la cache de Django."""

import hashlib
import logging
from collections.abc import Callable, Sequence

from django.conf import settings
from django.core.cache import cache

from apps.azure_devops.constants import (
    ITERATIONS_CACHE_SECONDS,
    MAX_PARALLEL_REQUESTS,
    PROJECTS_CACHE_SECONDS,
    WORK_ITEMS_CACHE_SECONDS,
)
from apps.azure_devops.exceptions import (
    AzureDevOpsConfigurationError,
    AzureDevOpsRequestError,
)
from apps.azure_devops.services import raid_cache
from apps.azure_devops.services.azure_client import (
    AzureDevOpsClient,
    JsonObject,
)
from apps.portal.services.service_results import service_store
from core.utils.parallel import map_in_parallel

"""BKD.030.008 - Acceso con cache a Azure DevOps
Guarda en cache la lista de proyectos, las iteraciones y los work items.
Cada consulta crea su propio cliente HTTP para poder ejecutarse en
paralelo sin compartir conexiones entre hilos.
"""

logger = logging.getLogger(__name__)


def store_enabled() -> bool:
    """Indica si Azure DevOps se lee de la base diaria."""
    return bool(settings.AZURE_STORE_ENABLED)


def stored_project_names() -> list[str] | None:
    """Proyectos de la base, o None si esta apagada o vacia."""
    if not store_enabled():
        return None
    # Import diferido: los modelos requieren las apps ya cargadas.
    from apps.datastore.services import azure_store

    return azure_store.read_project_names()


def stored_work_items(project_name: str) -> list[JsonObject] | None:
    """Work items de la base, o None si no estan."""
    if not store_enabled():
        return None
    from apps.datastore.services import azure_store

    return azure_store.read_work_items(project_name)


def stored_raid(project_name: str) -> raid_cache.RaidData | None:
    """RAID de la base si sigue vigente, o None."""
    if not store_enabled():
        return None
    from apps.datastore.services import azure_store

    return azure_store.read_raid(project_name)


def stored_iterations(project_name: str) -> list[JsonObject] | None:
    """Iteraciones de la base, o None si no estan."""
    if not store_enabled():
        return None
    from apps.datastore.services import azure_store

    return azure_store.read_iterations(project_name)


def is_stored(project_name: str) -> bool:
    """Indica si el proyecto esta en la base."""
    if not store_enabled():
        return False
    from apps.datastore.services import azure_store

    return azure_store.has_project(project_name)


def clear_raid_cache(project_name: str | None = None) -> None:
    """
    Invalida el RAID guardado de todos los Team Projects.

    Se llama despues de crear un registro RAID para que el dashboard
    ejecutivo lo muestre en la siguiente consulta.

    Args:
        project_name: Team Project afectado; None invalida todos.
    """
    raid_cache.clear_raid_cache(service_store("azure_gateway", cache))
    if store_enabled():
        from apps.datastore.services.azure_panel_store import invalidate

        invalidate(project_name)


class AzureDevOpsGateway:
    """Cliente de Azure DevOps con cache compartida."""

    def __init__(self) -> None:
        self.organization = settings.AZURE_DEVOPS_ORGANIZATION
        personal_access_token = settings.AZURE_DEVOPS_PAT

        if not self.organization or not personal_access_token:
            raise AzureDevOpsConfigurationError(
                "Define AZURE_DEVOPS_ORGANIZATION y AZURE_DEVOPS_PAT en el "
                "archivo .env.",
            )

        self._personal_access_token = personal_access_token
        self._store = service_store("azure_gateway", cache)
        token_fingerprint = hashlib.sha256(
            personal_access_token.encode("utf-8"),
        ).hexdigest()[:16]
        self._cache_prefix = f"azure:v1:{self.organization}:{token_fingerprint}"

    def list_project_names(self) -> list[str]:
        """
        Lista los Team Projects de la organizacion, con cache.

        Returns:
            Los nombres de los proyectos.
        """
        stored = stored_project_names()

        if stored:
            return stored

        cache_key = f"{self._cache_prefix}:projects"
        cached_names = self._store.get(cache_key)

        if isinstance(cached_names, list):
            return cached_names

        project_names = self._build_client().list_project_names()
        self._store.set(cache_key, project_names, PROJECTS_CACHE_SECONDS)

        return project_names

    def list_work_items(self, project_name: str) -> list[JsonObject]:
        """
        Lee los work items de un Team Project, con cache.

        Args:
            project_name: Nombre del Team Project.

        Returns:
            Los work items del proyecto.
        """
        stored = stored_work_items(project_name)

        if stored is not None:
            return stored

        cache_key = f"{self._cache_prefix}:work_items:{project_name}"
        cached_items = self._store.get(cache_key)

        if isinstance(cached_items, list):
            return cached_items

        work_items = self._build_client().list_work_items(project_name)
        self._store.set(cache_key, work_items, WORK_ITEMS_CACHE_SECONDS)

        return work_items

    def list_raid(self, project_name: str) -> raid_cache.RaidData:
        """
        Lee los work items RAID y los campos de Risk, con cache.

        Args:
            project_name: Nombre del Team Project.

        Returns:
            Los work items RAID y los campos de Risk.
        """
        stored = stored_raid(project_name)

        if stored is not None:
            return stored

        return raid_cache.read_raid(
            self._store,
            self._cache_prefix,
            self._build_client,
            project_name,
        )

    def list_iterations(
        self,
        project_name: str,
        force_refresh: bool = False,
    ) -> list[JsonObject]:
        """
        Lee las iteraciones de un Team Project, con cache de 15 minutos.

        Args:
            project_name: Nombre del Team Project.
            force_refresh: Ignora la cache y vuelve a consultar Azure.

        Returns:
            Las iteraciones en lista plana.
        """
        stored = None if force_refresh else stored_iterations(project_name)

        if stored is not None:
            return stored

        cache_key = f"{self._cache_prefix}:iterations:{project_name}"
        cached_iterations = self._store.get(cache_key)

        if isinstance(cached_iterations, list) and not force_refresh:
            return cached_iterations

        iterations = self._build_client().list_iterations(project_name)
        self._store.set(cache_key, iterations, ITERATIONS_CACHE_SECONDS)

        return iterations

    def create_client(self) -> AzureDevOpsClient:
        """Cliente HTTP nuevo, sin cache (consultas puntuales)."""
        return self._build_client()

    def prefetch(
        self,
        project_names: Sequence[str],
        include_iterations: bool,
    ) -> None:
        """
        Descarga en paralelo varios Team Projects y los deja en cache.

        Los errores se registran y se omiten: la consulta individual
        posterior vuelve a intentarlo y reporta el error.

        Args:
            project_names: Team Projects a precargar.
            include_iterations: Tambien precarga las iteraciones.
        """
        unique_names = [name for name in dict.fromkeys(project_names) if name]

        # Lo guardado en la base no necesita precarga; solo lo que falta.
        unique_names = [name for name in unique_names if not is_stored(name)]

        loaders: list[ProjectLoader] = [self.list_work_items]

        if include_iterations:
            loaders.append(self.list_iterations)

        tasks = [
            (loader, project_name)
            for project_name in unique_names
            for loader in loaders
        ]
        map_in_parallel(run_prefetch_task, tasks, MAX_PARALLEL_REQUESTS)

    def _build_client(self) -> AzureDevOpsClient:
        """Crea un cliente HTTP nuevo para la consulta actual."""
        return AzureDevOpsClient(
            self.organization,
            self._personal_access_token,
        )


ProjectLoader = Callable[[str], list[JsonObject]]


def run_prefetch_task(task: tuple[ProjectLoader, str]) -> None:
    """
    Ejecuta una precarga y registra el error si falla.

    Args:
        task: Funcion de carga y nombre del Team Project.
    """
    loader, project_name = task

    try:
        loader(project_name)
    except AzureDevOpsRequestError as error:
        logger.warning(
            "Precarga de Azure omitida para %s: %s",
            project_name,
            error.detail,
        )
