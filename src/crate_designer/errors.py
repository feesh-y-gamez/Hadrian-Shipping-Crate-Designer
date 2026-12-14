"""Domain errors. The web layer turns them into HTTP 422 with these fields (UI-07)."""

from __future__ import annotations


class CrateDesignerError(Exception):
    code = "error"

    def __init__(
        self,
        message: str,
        *,
        part_id: str | None = None,
        field: str | None = None,
        rule: str | None = None,
        code: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.part_id = part_id
        self.field = field
        self.rule = rule
        if code:
            self.code = code

    def to_dict(self) -> dict:
        d = {"code": self.code, "message": self.message}
        for k in ("part_id", "field", "rule"):
            if getattr(self, k):
                d[k] = getattr(self, k)
        return d


class ConfigError(CrateDesignerError):
    code = "config_error"


class IntakeError(CrateDesignerError):
    code = "intake_error"


class DesignError(CrateDesignerError):
    code = "design_error"


class CheckFailed(CrateDesignerError):
    code = "check_failed"
