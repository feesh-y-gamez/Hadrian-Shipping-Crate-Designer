"""Settings: load, validate, hash, assumed values (CFG-01..06, DEP-05).

Every key is required: the code holds no default business values (CFG-01), so a
missing key stops start-up with `config error: <dotted.key>: <reason>` (CFG-03).
"""

from __future__ import annotations

import hashlib
import os
import sys
from decimal import Decimal
from pathlib import Path
from typing import Literal, NamedTuple

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    PositiveFloat,
    PositiveInt,
    ValidationError,
    field_validator,
)

from .errors import ConfigError

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover
    import tomli as tomllib

DEFAULT_CONFIG = Path(__file__).resolve().parents[2] / "config" / "crate_config.toml"

Money = Decimal


class _Section(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Runtime(_Section):
    host: str = Field(min_length=1)
    port: int = Field(ge=1, le=65535)
    manifest_path: Path
    blueprint_dir: Path
    log_dir: Path
    orders_dir: Path  # phase 2 (MUL-01)
    ui_time_limit_s: PositiveFloat  # UI-08


class OrderCfg(_Section):
    po_number: str
    customer: str
    default_quantity_if_missing: PositiveInt


class CostCfg(_Section):
    currency: str = Field(min_length=1)
    material_cost_per_sqft: Money = Field(ge=0)
    fastener_allowance_pct: Money = Field(ge=0)
    labor_rate_per_hour: Money = Field(ge=0)
    labor_minutes_per_piece: Money = Field(ge=0)
    freight_rate_per_lb: Money = Field(ge=0)
    dim_weight_divisor: PositiveInt
    oversize_length_ft: Money = Field(gt=0)
    oversize_surcharge: Money = Field(ge=0)
    overweight_lb: Money = Field(gt=0)
    overweight_surcharge: Money = Field(ge=0)


class DesignCfg(_Section):
    checker_grid_mm: PositiveFloat  # the checker's own voxel size (DES-18, M7)
    person_lift_max_kg: PositiveFloat
    fork_opening_min_height_mm: PositiveFloat
    fork_opening_min_width_mm: PositiveFloat
    max_waste_ratio: float = Field(ge=0, lt=1)  # DES-15(b), Q-22
    geometry_tolerance_mm: PositiveFloat  # ORD-05
    lateral_load_factor_g: PositiveFloat  # DES-10 restraint and wall loads (M4)
    exhaustive_split_max_parts: PositiveInt  # SPL-03 (M8)
    max_crate_gross_kg: PositiveFloat | None  # 0 (or "none") in the file = no cap

    @field_validator("max_crate_gross_kg", mode="before")
    @classmethod
    def _zero_or_none_means_no_cap(cls, value):
        # Spec §7: 0 = no cap. "none" is kept as an alias (A12, log #46).
        if isinstance(value, str) and value.strip().lower() == "none":
            return None
        if isinstance(value, (int, float)) and not isinstance(value, bool) and value == 0:
            return None
        return value

    fastener_mass_kg_per_crate_m2: float = Field(ge=0)


class StructureCfg(_Section):
    skid_item: str
    skid_count: int = Field(ge=3)
    runner_item: str
    deck_item: str
    bearer_item: str
    bearers_per_row: PositiveInt
    panel_item: str
    cleat_item: str
    cleat_spacing_mm: PositiveFloat
    min_cleat_length_mm: PositiveFloat
    handhold_item: str
    handhold_length_mm: PositiveFloat
    blocking_item: str
    hold_down_item: str  # laid flat in the foam room above the top tier (Q-27)
    skid_support_span_mm: PositiveFloat  # DES-10 skid span (Q-28)
    foam_blocks_per_unit: int = Field(ge=0)
    foam_blocks_per_crate: int = Field(ge=0)


class FastenerCfg(_Section):
    """Per-joint fastener rules (DES-02, BLP-07, M4)."""

    nail_size: str = Field(min_length=1)
    screw_size: str = Field(min_length=1)
    nail_spacing_mm: PositiveFloat
    lid_screw_spacing_mm: PositiveFloat
    screws_per_blocking: PositiveInt
    screws_per_hold_down: PositiveInt
    screws_per_handhold: PositiveInt


class MaterialsCfg(_Section):
    wood_spec: str
    fastener_types: list[Literal["nail", "screw"]]


class PackagingCfg(_Section):
    wrap_layers: PositiveInt
    wrap_thickness_mm: PositiveFloat
    wrap_cost_per_m2: Money = Field(ge=0)
    wrap_kg_per_m2: PositiveFloat
    box_wall_mm: PositiveFloat
    box_max_part_kg: PositiveFloat
    box_cost_per_m2: Money = Field(ge=0)
    box_cost_per_box: Money = Field(ge=0)
    box_kg_per_m2: PositiveFloat
    foam_type: str
    foam_density_kg_m3: PositiveFloat
    foam_cost_per_m3: Money = Field(ge=0)
    foam_min_wall_mm: PositiveFloat
    foam_min_block_mm: PositiveFloat
    foam_cut_increment_mm: PositiveFloat
    foam_oversize_mm: float = Field(ge=0)
    max_free_gap_mm: float = Field(ge=0)
    foam_only_max_kg: PositiveFloat
    pack_minutes_per_part: Money = Field(ge=0)
    foam_minutes_per_block: Money = Field(ge=0)


class LumberItem(_Section):
    id: str
    kind: Literal["board", "sheet"]
    thickness_mm: PositiveFloat
    width_mm: PositiveFloat
    max_length_mm: PositiveFloat
    density_kg_m3: PositiveFloat
    allowable_udl_kg_per_m_at_1m: PositiveFloat  # placeholder strength rating (DES-10)


# Unit of a key, read from its name (requirements Appendix A: "units are part of the
# key name"). Longest suffix first; "{cur}" is the configured currency.
_UNIT_SUFFIXES = [
    ("_kg_per_m_at_1m", "kg/m at 1 m span"),
    ("_kg_per_crate_m2", "kg per m² of crate surface"),
    ("_cost_per_m2", "{cur}/m²"),
    ("_cost_per_m3", "{cur}/m³"),
    ("_cost_per_box", "{cur} per box"),
    ("_cost_per_sqft", "{cur}/ft²"),
    ("_rate_per_hour", "{cur}/h"),
    ("_rate_per_lb", "{cur}/lb"),
    ("_kg_per_m2", "kg/m²"),
    ("_kg_m3", "kg/m³"),
    ("_minutes_per_part", "min per part"),
    ("_minutes_per_block", "min per block"),
    ("_minutes_per_piece", "min per piece"),
    ("_surcharge", "{cur}"),
    ("_divisor", "in³/lb"),
    ("_ratio", "share"),
    ("_pct", "%"),
    ("_mm", "mm"),
    ("_kg", "kg"),
    ("_ft", "ft"),
    ("_lb", "lb"),
    ("_g", "g"),
    ("_s", "s"),
]


def unit_of(key: str, currency: str) -> str:
    """The unit in a key's name, or "" if it has none."""
    for suffix, unit in _UNIT_SUFFIXES:
        if key.endswith(suffix):
            return unit.format(cur=currency)
    return ""


class AssumedValue(NamedTuple):
    key: str  # dotted, e.g. "cost.material_cost_per_sqft" or "lumber_catalog.2x4.width_mm"
    value: str
    unit: str


class Settings(_Section):
    runtime: Runtime
    order: OrderCfg
    cost: CostCfg
    design: DesignCfg
    structure: StructureCfg
    fasteners: FastenerCfg
    materials: MaterialsCfg
    packaging: PackagingCfg
    lumber_catalog: list[LumberItem] = Field(min_length=1)
    config_path: Path
    config_hash: str

    def lumber(self, item_id: str) -> LumberItem:
        for item in self.lumber_catalog:
            if item.id == item_id:
                return item
        raise ConfigError(f"lumber_catalog: no item '{item_id}'", field="lumber_catalog")

    def assumed_values(self) -> list[AssumedValue]:
        """Flat list of key, value and unit that the blueprint prints as assumed (CFG-05,
        CST-09): every business value in the file. Runtime keys (host, port, paths) are
        deployment settings, not assumptions about the crate, and are left out."""
        cur = self.cost.currency
        rows: list[AssumedValue] = []

        def add(key: str, value) -> None:
            text = ", ".join(map(str, value)) if isinstance(value, list) else str(value)
            if value is None:
                text = "none"
            rows.append(AssumedValue(key, text, unit_of(key, cur)))

        for section in (
            "order",
            "cost",
            "design",
            "structure",
            "fasteners",
            "materials",
            "packaging",
        ):
            for key, value in getattr(self, section).model_dump().items():
                add(f"{section}.{key}", value)
        for item in self.lumber_catalog:
            for key, value in item.model_dump().items():
                if key != "id":
                    add(f"lumber_catalog.{item.id}.{key}", value)
        return rows


def load_settings(path: str | os.PathLike | None = None) -> Settings:
    """Load the TOML file (CRATE_CONFIG overrides the default path, CFG-02)."""
    cfg_path = Path(path or os.environ.get("CRATE_CONFIG") or DEFAULT_CONFIG).resolve()
    try:
        raw = cfg_path.read_bytes()
    except OSError as exc:
        raise ConfigError(
            f"config error: CRATE_CONFIG: cannot read config file {cfg_path}: {exc}",
            field="CRATE_CONFIG",
        ) from exc
    try:
        data = tomllib.loads(raw.decode("utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        raise ConfigError(f"config error: {cfg_path.name}: not valid TOML: {exc}") from exc

    runtime = data.get("runtime", {})
    for key in ("manifest_path", "blueprint_dir", "log_dir", "orders_dir"):  # DEP-05
        if isinstance(runtime, dict) and isinstance(runtime.get(key), str):
            runtime[key] = (cfg_path.parent / runtime[key]).resolve()
    data["config_path"] = cfg_path
    data["config_hash"] = hashlib.sha256(raw).hexdigest()[:12]  # CFG-05
    try:
        settings = Settings.model_validate(data)
    except ValidationError as exc:
        err = exc.errors()[0]
        key = ".".join(str(p) for p in err["loc"])
        raise ConfigError(f"config error: {key}: {err['msg']}", field=key) from exc
    ids = [item.id for item in settings.lumber_catalog]
    for i, item_id in enumerate(ids):
        if item_id in ids[:i]:
            raise ConfigError(
                f"config error: lumber_catalog.{i}.id: duplicate id '{item_id}'",
                field=f"lumber_catalog.{i}.id",
            )
    for key, value in settings.structure.model_dump().items():
        if key.endswith("_item") and value not in ids:
            raise ConfigError(
                f"config error: structure.{key}: '{value}' is not in lumber_catalog",
                field=f"structure.{key}",
            )
    return settings
