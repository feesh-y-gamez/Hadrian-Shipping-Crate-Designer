"""Settings: load, validate, hash, assumed values (CFG-01..06).

Prototype note: the whole Appendix A key set is loaded and validated; M1 adds the
remaining spec §4.1 keys (strength ratings, split limits) and their tests.
"""

from __future__ import annotations

import hashlib
import os
import sys
from decimal import Decimal
from pathlib import Path
from typing import Literal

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
    host: str = "127.0.0.1"
    port: int = Field(8080, ge=1, le=65535)
    manifest_path: Path
    blueprint_dir: Path
    log_dir: Path
    orders_dir: Path  # phase 2 (MUL-01)


class OrderCfg(_Section):
    po_number: str
    customer: str
    default_quantity_if_missing: PositiveInt = 1


class CostCfg(_Section):
    currency: str = "USD"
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
    person_lift_max_kg: PositiveFloat
    fork_opening_min_height_mm: PositiveFloat
    fork_opening_min_width_mm: PositiveFloat
    max_waste_ratio: float = Field(ge=0, lt=1)  # DES-15(b), Q-22
    geometry_tolerance_mm: PositiveFloat = 1.0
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
    hold_down_item: str
    foam_blocks_per_unit: int = Field(ge=0)
    foam_blocks_per_crate: int = Field(ge=0)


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


class Settings(_Section):
    runtime: Runtime
    order: OrderCfg
    cost: CostCfg
    design: DesignCfg
    structure: StructureCfg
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

    def assumed_values(self) -> list[tuple[str, str]]:
        """Flat (key, value) list that the blueprint prints (CFG-05, CST-09)."""
        rows: list[tuple[str, str]] = []
        for section in ("order", "cost", "design", "structure", "materials", "packaging"):
            for key, value in getattr(self, section).model_dump().items():
                rows.append((f"{section}.{key}", str(value)))
        return rows


def load_settings(path: str | os.PathLike | None = None) -> Settings:
    """Load the TOML file (CRATE_CONFIG overrides the default path, CFG-02)."""
    cfg_path = Path(path or os.environ.get("CRATE_CONFIG") or DEFAULT_CONFIG).resolve()
    try:
        raw = cfg_path.read_bytes()
    except OSError as exc:
        raise ConfigError(f"cannot read config file {cfg_path}: {exc}") from exc
    try:
        data = tomllib.loads(raw.decode("utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        raise ConfigError(f"config file is not valid TOML: {exc}") from exc

    runtime = data.get("runtime", {})
    for key in ("manifest_path", "blueprint_dir", "log_dir", "orders_dir"):  # DEP-05
        if key in runtime:
            runtime[key] = (cfg_path.parent / runtime[key]).resolve()
    data["config_path"] = cfg_path
    data["config_hash"] = hashlib.sha256(raw).hexdigest()[:12]  # CFG-05
    try:
        settings = Settings.model_validate(data)
    except ValidationError as exc:
        err = exc.errors()[0]
        key = ".".join(str(p) for p in err["loc"])
        raise ConfigError(f"config error: {key}: {err['msg']}", field=key) from exc
    ids = {item.id for item in settings.lumber_catalog}
    for key, value in settings.structure.model_dump().items():
        if key.endswith("_item") and value not in ids:
            raise ConfigError(
                f"config error: structure.{key}: '{value}' is not in lumber_catalog",
                field=f"structure.{key}",
            )
    return settings
