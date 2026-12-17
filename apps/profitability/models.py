"""Sources and accounts that never modify the operational catalog."""

import uuid

from django.db import models


class SourceSnapshot(models.Model):
    """Independent source revision, retaining the last valid input."""

    name = models.CharField(max_length=150, primary_key=True)
    rows = models.JSONField(default=list)
    fingerprint = models.CharField(max_length=64)
    revision = models.PositiveBigIntegerField(default=1)
    synced_at = models.DateTimeField()
    error = models.TextField(blank=True)


class Account(models.Model):
    """Module identity; an internal UUID is not an official customer ID."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    key = models.CharField(max_length=255, unique=True)
    name = models.CharField(max_length=255)
    external_id = models.CharField(max_length=255, blank=True)
    source = models.ForeignKey(SourceSnapshot, on_delete=models.PROTECT)
    source_row = models.PositiveIntegerField()
    active = models.BooleanField(default=True)


class WorkforcePerson(models.Model):
    """HR identity independent of operational people and their aliases."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source = models.ForeignKey(SourceSnapshot, on_delete=models.PROTECT)
    key = models.CharField(max_length=255)
    name = models.CharField(max_length=255)
    present = models.BooleanField(default=True)
    clockify_user_id = models.CharField(max_length=40, blank=True)
    link_status = models.CharField(max_length=20, default="unmatched")
    candidates = models.JSONField(default=list)
    issues = models.JSONField(default=list)

    class Meta:
        """Names identify people only within their explicit HR source."""

        constraints = [
            models.UniqueConstraint(
                fields=["source", "key"], name="workforce_source_person"
            )
        ]


class EmploymentPeriod(models.Model):
    """Every employment spell, including rehires and historical antecedents."""

    person = models.ForeignKey(
        WorkforcePerson, on_delete=models.PROTECT, related_name="periods"
    )
    source_sheet = models.CharField(max_length=50)
    source_row = models.PositiveIntegerField()
    present = models.BooleanField(default=True)
    start = models.DateField()
    end = models.DateField(null=True, blank=True)
    current = models.BooleanField(default=False)
    in_scope = models.BooleanField(default=True)
    department = models.CharField(max_length=255, blank=True)
    job = models.CharField(max_length=255, blank=True)
    band = models.CharField(max_length=80, blank=True)
    band_since = models.DateField(null=True, blank=True)

    class Meta:
        """Keep the source coordinates for every employment spell."""

        constraints = [
            models.UniqueConstraint(
                fields=["person", "source_sheet", "source_row"],
                name="workforce_period_origin",
            )
        ]


class WorkforceChange(models.Model):
    """Dated changes and unexecuted requests retain different statuses."""

    person = models.ForeignKey(
        WorkforcePerson, on_delete=models.PROTECT, related_name="changes"
    )
    source_sheet = models.CharField(max_length=50)
    source_row = models.PositiveIntegerField()
    present = models.BooleanField(default=True)
    kind = models.CharField(max_length=20)
    status = models.CharField(max_length=20)
    effective = models.DateField(null=True, blank=True)
    previous_department = models.CharField(max_length=255, blank=True)
    previous_job = models.CharField(max_length=255, blank=True)
    previous_band = models.CharField(max_length=80, blank=True)
    department = models.CharField(max_length=255, blank=True)
    subdepartment = models.CharField(max_length=255, blank=True)
    job = models.CharField(max_length=255, blank=True)
    band = models.CharField(max_length=80, blank=True)
    issues = models.JSONField(default=list)

    class Meta:
        """Keep the source coordinates for every requested change."""

        constraints = [
            models.UniqueConstraint(
                fields=["person", "source_sheet", "source_row"],
                name="workforce_change_origin",
            )
        ]


class AnnualRateSchedule(models.Model):
    """Explicit yearly standard rates; earlier revisions remain auditable."""

    year = models.PositiveIntegerField()
    revision = models.PositiveIntegerField()
    fingerprint = models.CharField(max_length=64)
    rates = models.JSONField(default=dict)
    source_rows = models.JSONField(default=list)
    source_synced_at = models.DateTimeField()
    imported_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Each exercise owns its revisions, independently of the next year."""

        constraints = [
            models.UniqueConstraint(
                fields=["year", "revision"],
                name="workforce_annual_rate_revision",
            )
        ]


class OperationalEstimateImport(models.Model):
    """Immutable observations; an imported revision is not an approved KO."""

    source = models.ForeignKey(SourceSnapshot, on_delete=models.PROTECT)
    revision = models.PositiveIntegerField()
    fingerprint = models.CharField(max_length=64)
    rows = models.JSONField()
    imported_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Retain one immutable observation per source revision."""

        constraints = [
            models.UniqueConstraint(
                fields=["source", "revision"],
                name="operational_import_revision",
            )
        ]


class OperationalEstimateRow(models.Model):
    """Each source row remains separate, including conflicting Project IDs."""

    observation = models.ForeignKey(
        OperationalEstimateImport,
        on_delete=models.PROTECT,
        related_name="entries",
    )
    source_row = models.PositiveIntegerField()
    project_id = models.CharField(max_length=255, db_index=True)
    account = models.CharField(max_length=255)
    in_scope = models.BooleanField(default=True)
    values = models.JSONField()
    issues = models.JSONField(default=list)

    class Meta:
        """Source coordinates remain unique within each observation."""

        constraints = [
            models.UniqueConstraint(
                fields=["observation", "source_row"],
                name="operational_row_origin",
            )
        ]


class CommercialImport(models.Model):
    """Immutable DataRevenue observations, independent of approved baselines."""

    source = models.ForeignKey(SourceSnapshot, on_delete=models.PROTECT)
    revision = models.PositiveIntegerField()
    rows = models.JSONField()
    imported_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """One observation for each independent source revision."""

        constraints = [
            models.UniqueConstraint(
                fields=["source", "revision"], name="commercial_import_revision"
            )
        ]


class CommercialRow(models.Model):
    """Source coordinates and fields; repeated monthly hours stay unsummed."""

    observation = models.ForeignKey(
        CommercialImport, on_delete=models.PROTECT, related_name="entries"
    )
    source_row = models.PositiveIntegerField()
    project_id = models.CharField(max_length=255, db_index=True)
    account = models.CharField(max_length=255)
    opportunity = models.CharField(max_length=500)
    values = models.JSONField()
    issues = models.JSONField(default=list)
    in_scope = models.BooleanField(default=True)

    class Meta:
        """Repeated opportunity rows retain their own identity and evidence."""

        constraints = [
            models.UniqueConstraint(
                fields=["observation", "source_row"],
                name="commercial_row_origin",
            )
        ]


class ControlSnapshot(models.Model):
    """Prepared cross-source checks and entry ledgers owned by this module."""

    signature = models.CharField(max_length=64, primary_key=True)
    inputs = models.JSONField()
    rows = models.JSONField()
    issues = models.JSONField(default=list)
    prepared_at = models.DateTimeField(auto_now_add=True)
