"""Persistent global executive agreements and follow-ups."""

import uuid
from collections.abc import Iterable
from typing import Any

from django.db import models

from apps.portal.services.roc_entry_storage import COMMON, RocEntryManager


class FinancialReview(models.Model):
    """Append-only validation of one financial exception and its evidence."""

    account = models.CharField(max_length=250, db_index=True)
    project = models.CharField(max_length=250)
    opportunity = models.CharField(max_length=500, blank=True)
    start = models.DateField()
    end = models.DateField()
    evidence_key = models.CharField(max_length=64)
    status = models.CharField(
        max_length=16,
        choices=[("pending", "Pendiente"), ("validated", "Validado")],
    )
    note = models.TextField()
    actor = models.CharField(max_length=250)
    recorded_at = models.DateTimeField(auto_now_add=True)


class FinancialAccountGroup(models.Model):
    """Explicit financial consolidation, independent of customer spelling."""

    name = models.CharField(max_length=250, unique=True)


class FinancialAccountMember(models.Model):
    """Membership does not merge or delete the individual account."""

    group = models.ForeignKey(
        FinancialAccountGroup, on_delete=models.PROTECT, related_name="members"
    )
    account = models.CharField(max_length=250, unique=True)


class CaptureCollection(models.Model):
    """Schema and provenance of an independently migrated collection."""

    name = models.CharField(max_length=100, primary_key=True)
    category = models.CharField(max_length=24)
    headers = models.JSONField(default=list)
    present = models.BooleanField(default=False)
    has_header = models.BooleanField(default=False)
    revision = models.PositiveBigIntegerField(default=0)
    imported_at = models.DateTimeField(auto_now_add=True)
    source_observed_at = models.DateTimeField(null=True)
    source_checksum = models.CharField(max_length=64)
    source_rows = models.PositiveIntegerField(default=0)


class CaptureFields(models.Model):
    """One independently addressable record, retaining native field types."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    collection = models.ForeignKey(CaptureCollection, on_delete=models.PROTECT)
    position = models.PositiveIntegerField()
    uid = models.CharField(max_length=250, blank=True, db_index=True)
    project_id = models.CharField(max_length=250, blank=True, db_index=True)
    cells = models.JSONField(default=list)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        """Order compatibility rows and prevent duplicate positions."""

        abstract = True
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(
                fields=["collection", "position"],
                name="%(class)s_collection_position",
            )
        ]


class ProjectCapture(CaptureFields):
    """Planning, actions, risks, people, client records and communications."""


class AiArtifact(CaptureFields):
    """AI history, memory, minutes and Drive configuration per project."""


class CaptureChange(models.Model):
    """Committed changes preserve the previous content and database actor."""

    collection = models.ForeignKey(CaptureCollection, on_delete=models.PROTECT)
    revision = models.PositiveBigIntegerField()
    record_key = models.CharField(max_length=36, blank=True)
    actor = models.CharField(max_length=250, blank=True)
    operation = models.CharField(max_length=24)
    before = models.JSONField(null=True)
    after = models.JSONField(null=True)
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Locate the revision history of a collection efficiently."""

        ordering = ["pk"]
        indexes = [models.Index(fields=["collection", "revision"])]


class ExecutiveAgreement(models.Model):
    """Acuerdo o pendiente global con responsable y seguimiento."""

    account = models.CharField(max_length=150, blank=True)
    meeting_source = models.CharField(
        max_length=12,
        choices=[("direction", "Dirección"), ("board", "Consejo")],
        default="direction",
    )
    meeting_date = models.DateField(null=True, blank=True)
    title = models.CharField(max_length=200)
    kind = models.CharField(
        max_length=12,
        choices=[("agreement", "Acuerdo"), ("pending", "Pendiente")],
        default="pending",
    )
    owner = models.CharField(max_length=150, blank=True)
    due_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=12,
        choices=[
            ("open", "Abierto"),
            ("progress", "En curso"),
            ("done", "Completado"),
        ],
        default="open",
    )
    notes = models.CharField(max_length=2000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        """Muestra primero los registros recientes."""

        ordering = ["-created_at", "-pk"]


class AccountLogo(models.Model):
    """Small validated account logo, stored with the database backup."""

    key = models.CharField(max_length=150, unique=True)
    account = models.CharField(max_length=150)
    image = models.BinaryField()
    updated_at = models.DateTimeField(auto_now=True)


class RocClockifyImport(models.Model):
    """Corte completo de reportes filtrados por el grupo ROC de Clockify."""

    workspace_id = models.CharField(max_length=100)
    group_id = models.CharField(max_length=100)
    start_date = models.DateField()
    end_date = models.DateField()
    imported_at = models.DateTimeField(auto_now_add=True)
    entry_count = models.PositiveIntegerField()
    total_seconds = models.BigIntegerField()
    classification_snapshot = models.JSONField(default=dict)
    hours_revision = models.PositiveBigIntegerField(default=0)
    raw_document = models.ForeignKey(
        "datastore.EvidenceDocument",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
    )


class RocClockifyMonth(models.Model):
    """Verified remote months, separate from confirmed local additions."""

    workspace_id = models.CharField(max_length=100)
    group_id = models.CharField(max_length=100)
    month = models.DateField()
    end_date = models.DateField()
    entries = models.PositiveIntegerField()
    seconds = models.BigIntegerField()
    summary_digest = models.CharField(max_length=64)
    detailed_at = models.DateTimeField()
    verified_at = models.DateTimeField()
    general_stamp = models.CharField(max_length=64, blank=True)
    raw_document = models.ForeignKey(
        "datastore.EvidenceDocument", on_delete=models.PROTECT
    )

    class Meta:
        """Keep workspace, ROC population and month observations independent."""

        constraints = [
            models.UniqueConstraint(
                fields=["workspace_id", "group_id", "month"],
                name="roc_verified_month",
            )
        ]


class RocTimeEntrySnapshot(models.Model):
    """Exact ROC hours when the general source is absent or has changed."""

    digest = models.CharField(max_length=64, primary_key=True)
    entry_id = models.CharField(max_length=100)
    project_id = models.CharField(max_length=100, blank=True)
    project = models.CharField(max_length=500, blank=True)
    description = models.TextField(blank=True)
    task = models.CharField(max_length=500, blank=True)
    user_id = models.CharField(max_length=100)
    user = models.CharField(max_length=300)
    tags = models.JSONField(default=list)
    billable = models.BooleanField()
    entry_date = models.DateField()
    month = models.DateField()
    duration_seconds = models.BigIntegerField()

    class Meta:
        """Snapshots cannot introduce negative observed durations."""

        constraints = [
            models.CheckConstraint(
                condition=models.Q(duration_seconds__gte=0),
                name="roc_snapshot_duration_nonnegative",
            )
        ]


class RocClockifyEntry(models.Model):
    """ROC membership/classification references exact shared or dated hours."""

    import_run = models.ForeignKey(RocClockifyImport, on_delete=models.CASCADE)
    entry_id = models.CharField(max_length=100, unique=True)
    client = models.CharField(max_length=500, blank=True)
    group = models.CharField(max_length=100, default="ROC")
    entry_type = models.CharField(max_length=100, blank=True)
    service = models.CharField(max_length=100, blank=True)
    source_entry = models.ForeignKey(
        "datastore.ClockifyTimeEntry",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="roc_observations",
    )
    snapshot = models.ForeignKey(
        RocTimeEntrySnapshot,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="observations",
    )

    objects = RocEntryManager()

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Accept the report's existing field names at the storage boundary."""
        values = {key: kwargs.pop(key) for key in COMMON if key in kwargs}
        raw = kwargs.pop("raw", None)
        super().__init__(*args, **kwargs)
        if values:
            defaults: dict[str, Any] = {
                key: ""
                for key in (
                    "project_id",
                    "project",
                    "description",
                    "task",
                    "user_id",
                    "user",
                )
            }
            defaults["tags"] = []
            defaults.update(values)
            self._observation_values = defaults
            for key, value in defaults.items():
                setattr(self, key, value)
        if raw is not None:
            self._raw_observation = raw

    @property
    def raw(self) -> Any:
        """Original source JSON, stored once per report rather than per row."""
        from apps.portal.services.roc_entry_storage import raw_observation

        return raw_observation(self)

    @raw.setter
    def raw(self, value: Any) -> None:
        self._raw_observation = value

    def refresh_from_db(
        self,
        using: str | None = None,
        fields: Iterable[str] | None = None,
        from_queryset: models.QuerySet[Any] | None = None,
    ) -> None:
        """Refresh projected hours as well as the stored observation fields."""
        super().refresh_from_db(
            using=using, fields=fields, from_queryset=from_queryset
        )
        current = (
            type(self).objects.using(using or self._state.db).get(pk=self.pk)
        )
        values = {key: getattr(current, key) for key in COMMON}
        self._observation_values = values
        for key, value in values.items():
            setattr(self, key, value)
        self.__dict__.pop("_raw_observation", None)

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Publish a changed observation without mutating the general source."""
        from django.db import transaction

        from apps.portal.services.roc_entry_storage import (
            prepare_reference,
            save_raw_documents,
            touch_imports,
        )

        with transaction.atomic():
            import_ids = {self.import_run_id}
            if self.pk:
                import_ids.update(
                    type(self)
                    ._base_manager.filter(pk=self.pk)
                    .values_list("import_run_id", flat=True)
                )
            fields = kwargs.get("update_fields")
            if fields is None or set(fields).intersection(COMMON):
                prepare_reference(self)
                if fields is not None:
                    kwargs["update_fields"] = (set(fields) - COMMON.keys()) | {
                        "source_entry",
                        "snapshot",
                    }
            save_raw_documents([self])
            super().save(*args, **kwargs)
            touch_imports(import_ids)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        """Deleting one observation also invalidates prepared hour totals."""
        from django.db import transaction

        from apps.portal.services.roc_entry_storage import touch_imports

        with transaction.atomic():
            import_id = self.import_run_id
            result = super().delete(*args, **kwargs)
            touch_imports([import_id])
            return result

    class Meta:
        """Each ROC observation has exactly one authoritative hours version."""

        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(source_entry__isnull=False, snapshot__isnull=True)
                    | models.Q(
                        source_entry__isnull=True, snapshot__isnull=False
                    )
                ),
                name="roc_observation_single_source",
            )
        ]


class RocMonthlyCapacity(models.Model):
    """Capacidad mensual asignada, con calendario y recursos de su fuente."""

    month = models.DateField(unique=True)
    working_days = models.PositiveSmallIntegerField()
    resources = models.PositiveSmallIntegerField()
    hours_per_day = models.DecimalField(max_digits=4, decimal_places=2)
    capacity_hours = models.DecimalField(max_digits=10, decimal_places=2)
    source = models.CharField(max_length=250)
    updated_at = models.DateTimeField(auto_now=True)


class RocMonthlyHours(models.Model):
    """Prepared monthly observations, valid only for their exact inputs."""

    import_run = models.ForeignKey(RocClockifyImport, on_delete=models.CASCADE)
    month = models.DateField()
    source_signature = models.CharField(max_length=64)
    seconds = models.PositiveBigIntegerField()
    billable_seconds = models.PositiveBigIntegerField()
    entries = models.PositiveIntegerField()
    people = models.PositiveIntegerField()
    services = models.JSONField(default=dict)
    consumption = models.JSONField(default=dict)
    prepared_at = models.DateTimeField(auto_now=True)

    class Meta:
        """Each import publishes at most one coherent observation per month."""

        constraints = [
            models.UniqueConstraint(
                fields=["import_run", "month"], name="roc_prepared_import_month"
            ),
            models.CheckConstraint(
                condition=models.Q(billable_seconds__lte=models.F("seconds")),
                name="roc_prepared_billable_within_total",
            ),
        ]


class FinancialPreparation(models.Model):
    """Published financial period bound to an exact source generation."""

    signature = models.CharField(max_length=64, primary_key=True)
    start = models.DateField()
    end = models.DateField()
    explicit_period = models.BooleanField()
    as_of = models.DateField()
    source_revision = models.CharField(max_length=100)
    complete = models.BooleanField(default=False)
    snapshot = models.ForeignKey(
        "datastore.EvidenceDocument", on_delete=models.PROTECT
    )
    prepared_at = models.DateTimeField(auto_now=True)


class CommercialRateSnapshot(models.Model):
    """Latest observed USD quote for a day, with its original evidence."""

    day = models.DateField(unique=True)
    observed_at = models.DateTimeField()
    source = models.CharField(max_length=250)
    document = models.ForeignKey(
        "datastore.EvidenceDocument", on_delete=models.PROTECT
    )


class DashboardRefresh(models.Model):
    """Expiring coordination state; never a financial or operational close."""

    key = models.CharField(max_length=180, primary_key=True)
    token = models.UUIDField()
    state = models.CharField(
        max_length=12,
        choices=[
            (value, value) for value in ("queued", "running", "ready", "failed")
        ],
    )
    partial = models.BooleanField(default=False)
    expires_at = models.DateTimeField(db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        """Only known lifecycle states can be published."""

        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    state__in=["queued", "running", "ready", "failed"]
                ),
                name="dashboard_refresh_valid_state",
            )
        ]


class OperationalPreparation(models.Model):
    """Operational projections kept separate from approved monthly closes."""

    signature = models.CharField(max_length=64, primary_key=True)
    kind = models.CharField(max_length=20)
    parameters = models.JSONField(default=dict)
    start = models.DateField(null=True)
    end = models.DateField(null=True)
    explicit_period = models.BooleanField(default=False)
    as_of = models.DateField()
    source_revision = models.CharField(max_length=100)
    document = models.ForeignKey(
        "datastore.EvidenceDocument", on_delete=models.PROTECT
    )
    complete = models.BooleanField(default=True)
    prepared_at = models.DateTimeField(auto_now=True)


class FinancialProjectCost(models.Model):
    """Original entry-level cost evidence for one published period."""

    preparation = models.ForeignKey(
        FinancialPreparation, on_delete=models.CASCADE, related_name="projects"
    )
    project_key = models.CharField(max_length=255)
    project_id = models.CharField(max_length=255)
    result = models.ForeignKey(
        "datastore.EvidenceDocument", null=True, on_delete=models.PROTECT
    )
    error = models.TextField(blank=True)

    class Meta:
        """Project aliases are kept separate for the existing deduplication."""

        constraints = [
            models.UniqueConstraint(
                fields=["preparation", "project_key"],
                name="financial_prepared_project_unique",
            )
        ]


class ServiceResult(models.Model):
    """Persisted service answers and prompts with explicit validity."""

    key = models.CharField(max_length=64, primary_key=True)
    namespace = models.CharField(max_length=40, db_index=True)
    value = models.JSONField()
    expires_at = models.DateTimeField(null=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)


class RocMonthlyBudget(models.Model):
    """Presupuesto de servicios confirmado, independiente de capacidad."""

    month = models.DateField(unique=True)
    total_hours = models.PositiveIntegerField()
    services = models.JSONField(default=dict)
    source = models.CharField(max_length=250)


class ProjectOriginalPlan(models.Model):
    """Versiones del plan original capturado; no modifica fechas de Azure."""

    project_id = models.CharField(max_length=200, db_index=True)
    revision = models.PositiveIntegerField()
    start = models.DateField(null=True, blank=True)
    finish = models.DateField()
    stages = models.JSONField(default=list)
    reason = models.CharField(max_length=500, blank=True)
    actor = models.CharField(max_length=250)
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Una sola versión por número y bloque."""

        constraints = [
            models.UniqueConstraint(
                fields=["project_id", "revision"],
                name="project_original_plan_revision",
            )
        ]
