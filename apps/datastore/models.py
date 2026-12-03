"""Tablas de la base diaria del panel."""

from typing import Any

from django.db import models

from apps.datastore.services.shared_hours import (
    OBSERVED_FIELDS,
    SharedHoursManager,
    reject_unversioned_edit,
)

"""BKD.130.002 - Modelos de la base diaria
Registros de horas de Clockify por mes y el control de cada corrida de
sincronizacion. Ver docs/llenado-de-la-base.md.
"""


class SyncRun(models.Model):
    """Una corrida de sincronizacion (diaria o manual)."""

    kind = models.CharField(max_length=20)
    status = models.CharField(
        max_length=10,
        choices=[
            ("running", "En curso"),
            ("ok", "Correcta"),
            ("failed", "Fallida"),
        ],
        default="running",
    )
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    months = models.JSONField(default=list)
    entries = models.IntegerField(default=0)
    requests = models.IntegerField(default=0)
    error = models.TextField(blank=True)
    # Fecha de lockTimeEntries al iniciar ("" = sin bloqueo; None = no se
    # consulto) y por que se revisaron los meses mas antiguos.
    lock_seen = models.CharField(max_length=40, null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        """Las corridas recientes primero."""

        ordering = ["-started_at", "-pk"]


class DataRevision(models.Model):
    """Persistent generation of committed source data, independent of cache."""

    version = models.PositiveBigIntegerField(default=0)


class EvaExtraction(models.Model):
    """Published Summary inventory extraction and its source evidence."""

    cut = models.DateField(db_index=True)
    started_at = models.DateTimeField()
    finished_at = models.DateTimeField(null=True)
    published = models.BooleanField(default=False)
    metrics = models.JSONField(default=dict)
    issues = models.JSONField(default=list)


class DmKpiPeriod(models.Model):
    """One independent monthly KPI report, updated only while open."""

    month = models.DateField(unique=True)
    closing_day = models.DateField()
    status = models.CharField(
        max_length=12,
        choices=[
            ("open", "Abierto"),
            ("closed", "Cerrado"),
            ("pending", "Cierre pendiente"),
        ],
        default="open",
    )
    latest_observation = models.ForeignKey(
        "DmKpiObservation",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="current_for_periods",
    )
    updated_at = models.DateTimeField(auto_now=True)
    closed_at = models.DateTimeField(null=True, blank=True)


class DmKpiObservation(models.Model):
    """Saved daily cut; a period points to the current or final observation."""

    period = models.ForeignKey(
        DmKpiPeriod, on_delete=models.CASCADE, related_name="observations"
    )
    cut = models.DateField(unique=True)
    source = models.ForeignKey(
        EvaExtraction, null=True, blank=True, on_delete=models.PROTECT
    )
    source_observed_at = models.DateTimeField()
    captured_at = models.DateTimeField(auto_now=True)
    origin = models.CharField(max_length=24, default="local_inventory")
    issues = models.JSONField(default=list)


class DmKpiMetric(models.Model):
    """Counts by DM and observation; percentages have one derived authority."""

    observation = models.ForeignKey(
        DmKpiObservation, on_delete=models.CASCADE, related_name="metrics"
    )
    manager = models.CharField(max_length=512)
    slug = models.CharField(max_length=512)
    total = models.PositiveIntegerField()
    on_time = models.PositiveIntegerField()
    late = models.PositiveIntegerField()
    over_budget = models.PositiveIntegerField()
    time_unknown = models.PositiveIntegerField(default=0)
    cost_unknown = models.PositiveIntegerField(default=0)

    class Meta:
        """One DM per saved cut, with coherent non-overlapping counts."""

        ordering = ["manager"]
        constraints = [
            models.UniqueConstraint(
                fields=["observation", "manager"],
                name="dm_kpi_observation_manager",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    total=models.F("on_time")
                    + models.F("late")
                    + models.F("time_unknown")
                ),
                name="dm_kpi_time_counts_total",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    total__gte=models.F("over_budget")
                    + models.F("cost_unknown")
                ),
                name="dm_kpi_cost_counts_total",
            ),
        ]


class EvaMonthlyClosePolicy(models.Model):
    """First month eligible for automatic closing from observed evidence."""

    id = models.PositiveSmallIntegerField(
        primary_key=True, default=1, editable=False
    )
    first_month = models.DateField()


class EvaMonthlyClose(models.Model):
    """Write-once monthly report, independent of later source updates."""

    month = models.DateField(unique=True)
    cut = models.DateField(unique=True)
    extraction = models.ForeignKey(EvaExtraction, on_delete=models.PROTECT)
    source_observed_at = models.DateTimeField()
    closed_at = models.DateTimeField(auto_now_add=True)
    rows = models.JSONField(default=list)
    source_issues = models.JSONField(default=list)

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Reject overwriting an already recorded close."""
        if not self._state.adding:
            raise ValueError(
                "Un cierre mensual no se sobrescribe automáticamente."
            )
        return super().save(*args, **kwargs)


class EvidenceDocument(models.Model):
    """Immutable, compressed source content shared by equal observations."""

    digest = models.CharField(max_length=64, primary_key=True)
    codec = models.CharField(max_length=24, default="json-zlib-v1")
    content = models.BinaryField()
    raw_bytes = models.PositiveBigIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)


class EvaAzureSource(models.Model):
    """One observed Summary plus its Azure evidence in one extraction."""

    extraction = models.ForeignKey(EvaExtraction, on_delete=models.CASCADE)
    azure_id = models.CharField(max_length=80)
    name = models.CharField(max_length=255)
    payload = models.JSONField()
    payload_document = models.ForeignKey(
        EvidenceDocument, null=True, blank=True, on_delete=models.PROTECT
    )
    metrics = models.JSONField(default=dict)

    def resolved_payload(self) -> Any:
        """Read original content in either inline or compact storage."""
        from apps.datastore.services.evidence_store import source_payload

        return source_payload(self)

    class Meta:
        """Provider identity is unique within an observed extraction."""

        constraints = [
            models.UniqueConstraint(
                fields=["extraction", "azure_id"],
                name="eva_run_azure_source",
            )
        ]


class EvaScopeSnapshot(models.Model):
    """One separate sprint/CR scope, including closed and pending scopes."""

    source = models.ForeignKey(EvaAzureSource, on_delete=models.CASCADE)
    project_id = models.CharField(max_length=100)
    scope = models.CharField(max_length=40)
    row = models.JSONField()

    class Meta:
        """One scope per provider source, without merging CR variants."""

        constraints = [
            models.UniqueConstraint(
                fields=["source", "scope"],
                name="eva_source_scope",
            )
        ]


class AzureHistoryFeed(models.Model):
    """Revision stream isolated by organization and configured PAT scope."""

    identity = models.CharField(max_length=64, unique=True)
    cursor = models.TextField(blank=True)
    complete_through = models.DateTimeField(null=True)
    updated_at = models.DateTimeField(null=True)
    error = models.CharField(max_length=100, blank=True)


class AzureWorkItemRevision(models.Model):
    """Immutable revision, including the project and deletion at that time."""

    feed = models.ForeignKey(AzureHistoryFeed, on_delete=models.CASCADE)
    work_item_id = models.PositiveBigIntegerField()
    revision = models.PositiveIntegerField()
    project_name = models.CharField(max_length=255)
    changed_at = models.DateTimeField()
    deleted = models.BooleanField(default=False)
    fields = models.JSONField()

    class Meta:
        """One revision per item; indexed selection of the latest as of cut."""

        constraints = [
            models.UniqueConstraint(
                fields=["feed", "work_item_id", "revision"],
                name="azure_history_revision",
            )
        ]
        indexes = [
            models.Index(
                fields=["feed", "project_name", "changed_at"],
                name="azure_history_project_date",
            )
        ]


class AzureHistoricalCut(models.Model):
    """Materialized historical counts for an inventory source and local day."""

    feed = models.ForeignKey(AzureHistoryFeed, on_delete=models.CASCADE)
    source = models.ForeignKey(EvaAzureSource, on_delete=models.CASCADE)
    cut = models.DateField()
    feed_through = models.DateTimeField()
    metrics = models.JSONField()

    class Meta:
        """A derived cut is refreshed when its source stream advances."""

        constraints = [
            models.UniqueConstraint(
                fields=["feed", "source", "cut"],
                name="azure_source_historical_cut",
            )
        ]


class ClockifyCatalog(models.Model):
    """Completeness marker for one workspace's project catalog."""

    workspace_id = models.CharField(max_length=80, unique=True)
    synced_at = models.DateTimeField()


class ClockifyProjectRecord(models.Model):
    """Provider identity, separate from the internal business project ID."""

    catalog = models.ForeignKey(ClockifyCatalog, on_delete=models.CASCADE)
    external_id = models.CharField(max_length=80)
    name = models.CharField(max_length=500)
    client_id = models.CharField(max_length=80, blank=True)
    position = models.PositiveIntegerField()
    tasks_synced_at = models.DateTimeField(null=True)

    class Meta:
        """A project ID belongs to one workspace catalog."""

        constraints = [
            models.UniqueConstraint(
                fields=["catalog", "external_id"],
                name="clockify_catalog_project",
            )
        ]


class ClockifyTaskRecord(models.Model):
    """A task belongs to its provider project; payload preserves API fields."""

    project = models.ForeignKey(ClockifyProjectRecord, on_delete=models.CASCADE)
    external_id = models.CharField(max_length=80)
    position = models.PositiveIntegerField()
    payload = models.JSONField()

    class Meta:
        """Task identity is scoped to its project."""

        constraints = [
            models.UniqueConstraint(
                fields=["project", "external_id"], name="clockify_catalog_task"
            )
        ]


class SheetSnapshot(models.Model):
    """Una hoja de Google Sheets tal como estaba en la ultima sincronizacion.

    Las pantallas la leen desde aqui en lugar de pedirla a Google.
    """

    name = models.CharField(max_length=150, unique=True)
    rows = models.JSONField()
    row_count = models.IntegerField(default=0)
    synced_at = models.DateTimeField()


class Client(models.Model):
    """Cliente o cuenta, una sola vez aunque cada hoja lo escriba distinto."""

    name = models.CharField(max_length=255)
    key = models.CharField(max_length=255, unique=True)

    def __str__(self) -> str:
        return self.name


class ClientAlias(models.Model):
    """Forma de escribir un cliente (sin acentos ni mayusculas) y su cliente.

    Para unir dos nombres distintos (GNP y Grupo Nacional Provincial) se
    cambia el cliente de la variante en el admin: queda como manual y las
    siguientes sincronizaciones la respetan.
    """

    key = models.CharField(max_length=255, unique=True)
    client = models.ForeignKey(
        Client, on_delete=models.CASCADE, related_name="aliases"
    )
    spellings = models.JSONField(default=list)
    manual = models.BooleanField(default=False)

    def __str__(self) -> str:
        return f"{self.key} -> {self.client}"


class Person(models.Model):
    """Persona (Delivery Manager, recurso, Account Manager, usuario)."""

    name = models.CharField(max_length=255)
    key = models.CharField(max_length=255, unique=True)
    clockify_user_id = models.CharField(max_length=40, blank=True)
    roles = models.JSONField(default=list)

    def __str__(self) -> str:
        return self.name


class PersonAlias(models.Model):
    """Forma de escribir una persona y la persona a la que corresponde."""

    key = models.CharField(max_length=255, unique=True)
    person = models.ForeignKey(
        Person, on_delete=models.CASCADE, related_name="aliases"
    )
    spellings = models.JSONField(default=list)
    manual = models.BooleanField(default=False)

    def __str__(self) -> str:
        return f"{self.key} -> {self.person}"


class Project(models.Model):
    """Proyecto por su ID interno.

    Las variantes _S#, _CR# y _QA# apuntan a su proyecto base.
    """

    internal_id = models.CharField(max_length=80, unique=True)
    base_id = models.CharField(max_length=80, db_index=True)
    name = models.CharField(max_length=255, blank=True)
    service = models.CharField(max_length=60, blank=True)
    client = models.ForeignKey(
        Client, null=True, blank=True, on_delete=models.SET_NULL
    )
    delivery_manager = models.ForeignKey(
        Person, null=True, blank=True, on_delete=models.SET_NULL
    )
    sources = models.JSONField(default=list)
    spellings = models.JSONField(default=list)

    def __str__(self) -> str:
        return self.internal_id


class AzureProject(models.Model):
    """Team Project de Azure DevOps de la ultima sincronizacion."""

    name = models.CharField(max_length=255, unique=True)
    # Orden en que Azure entrega los proyectos.
    position = models.IntegerField(default=0)
    risk_fields = models.JSONField(default=list)
    # Los campos de Risk se leyeron bien; si no, el RAID no se da por bueno.
    risk_fields_ok = models.BooleanField(default=True)
    # Version observada en la cache al sincronizar (diagnostico). La
    # frescura persistente se invalida mediante risk_fields_ok, no por TTL.
    raid_version = models.IntegerField(default=0)
    synced_at = models.DateTimeField()

    def __str__(self) -> str:
        return self.name


class AzureWorkItem(models.Model):
    """Un work item; payload es exactamente lo que devolvio Azure."""

    LATEST = "latest"
    RAID = "raid"
    PANEL = "panel"

    project = models.ForeignKey(
        AzureProject, on_delete=models.CASCADE, related_name="work_items"
    )
    # latest: los 1,000 mas recientes con los campos del dashboard.
    # raid: riesgos y oportunidades Active/Proposed con todos los campos.
    # panel: los 750 del panel IXS, con todos sus campos y relaciones.
    kind = models.CharField(max_length=10)
    position = models.IntegerField()
    work_item_id = models.IntegerField()
    item_type = models.CharField(max_length=60, blank=True)
    state = models.CharField(max_length=60, blank=True)
    title = models.CharField(max_length=500, blank=True)
    iteration_path = models.CharField(max_length=500, blank=True)
    assigned_to = models.CharField(max_length=255, blank=True)
    changed_at = models.DateTimeField(null=True, blank=True)
    payload = models.JSONField()

    class Meta:
        """Indices de las lecturas por proyecto y de las busquedas por tipo."""

        indexes = [
            models.Index(fields=["project", "kind", "position"]),
            models.Index(fields=["project", "kind", "work_item_id"]),
            models.Index(fields=["item_type", "state"]),
            models.Index(fields=["changed_at"]),
        ]


class AzureIteration(models.Model):
    """Iteracion de un Team Project, en el orden del arbol."""

    project = models.ForeignKey(
        AzureProject, on_delete=models.CASCADE, related_name="iterations"
    )
    position = models.IntegerField()
    name = models.CharField(max_length=255)
    path = models.CharField(max_length=500)
    start_date = models.DateTimeField(null=True, blank=True)
    finish_date = models.DateTimeField(null=True, blank=True)
    payload = models.JSONField()

    class Meta:
        """Lectura por proyecto en el orden del arbol."""

        indexes = [models.Index(fields=["project", "position"])]


class AzurePanelSnapshot(models.Model):
    """Complete Daily/IXS source coverage, separate from limited fields."""

    project = models.OneToOneField(AzureProject, on_delete=models.CASCADE)
    total_items = models.PositiveIntegerField()
    synced_at = models.DateTimeField()


class SyncLock(models.Model):
    """Candado de un paso de la sincronizacion: una sola ejecucion a la vez."""

    name = models.CharField(max_length=40, unique=True)
    holder = models.CharField(max_length=120)
    locked_at = models.DateTimeField()


class ClockifyMonthSync(models.Model):
    """Mes de Clockify ya guardado en la base y su resumen."""

    month = models.DateField(unique=True)
    entries_count = models.IntegerField()
    total_seconds = models.BigIntegerField()
    synced_at = models.DateTimeField()
    run = models.ForeignKey(SyncRun, on_delete=models.PROTECT)


class ClockifyTimeEntry(models.Model):
    """Un registro del reporte detallado de Clockify."""

    entry_id = models.CharField(max_length=40, primary_key=True)
    project_id = models.CharField(max_length=40)
    project_name = models.CharField(max_length=255, blank=True)
    task_id = models.CharField(max_length=40, blank=True)
    task_name = models.CharField(max_length=255, blank=True)
    user_id = models.CharField(max_length=40, blank=True)
    user_name = models.CharField(max_length=255, blank=True)
    tags = models.JSONField(default=list)
    description = models.TextField(blank=True)
    billable = models.BooleanField(default=False)
    # Inicio y fin tal como los entrega Clockify (ISO 8601), para que el
    # mapeo existente los lea igual que en el reporte.
    start = models.CharField(max_length=40, blank=True)
    end = models.CharField(max_length=40, blank=True)
    entry_date = models.DateField(null=True)
    month = models.DateField()
    duration_seconds = models.IntegerField()

    objects = SharedHoursManager()

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Published ROC observations must not drift on direct general edits."""
        from django.db import transaction

        fields = kwargs.get("update_fields")
        observed = OBSERVED_FIELDS.intersection(fields or OBSERVED_FIELDS)
        with transaction.atomic():
            if not self._state.adding and observed:
                queryset = type(self).objects.filter(pk=self.pk)
                previous = (
                    queryset.select_for_update().values(*observed).first()
                )
                if previous and any(
                    getattr(self, name) != value
                    for name, value in previous.items()
                ):
                    reject_unversioned_edit(queryset)
            super().save(*args, **kwargs)

    class Meta:
        """Indices de las consultas por proyecto, persona y mes."""

        indexes = [
            models.Index(fields=["project_id", "month"]),
            models.Index(fields=["user_id", "entry_date"]),
            models.Index(fields=["month"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(duration_seconds__gte=0),
                name="clockify_entry_duration_not_negative",
            ),
        ]


class FacturabilityClose(models.Model):
    """Version publicada de un cierre mensual de Facturabilidad."""

    month = models.DateField()
    view = models.CharField(max_length=16)
    revision = models.PositiveIntegerField(default=1)
    metrics = models.JSONField()
    source = models.CharField(max_length=255)
    published_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Cada versión conserva su identidad de mes y vista."""

        constraints = [
            models.UniqueConstraint(
                fields=("month", "view", "revision"),
                name="facturability_close_revision_unique",
            )
        ]


class FacturabilityCorrection(models.Model):
    """Cambio manual aplicado al detalle mensual de facturabilidad."""

    month = models.DateField(db_index=True)
    payload = models.JSONField()
    author = models.CharField(max_length=150, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
