from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

Value = Annotated[float, Field(ge=0, le=1e15)]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Flow(Contract):
    duration_s: Value
    src_packets: Value
    dst_packets: Value
    src_bytes: Value
    dst_bytes: Value
    src_mean: Value
    label: str | None = Field(default=None, min_length=1, max_length=80)


class Batch(Contract):
    source: str = Field(default="live", max_length=100)
    flows: list[Flow] = Field(min_length=1, max_length=256)


class Alert(Contract):
    flow: Flow
    score: float
    top: dict[str, float]
    flagged: bool


class Window(Contract):
    model: str
    timestamp: float
    source: str
    events: list[Alert]
    threshold: float
    fps: int
    p95: float


class Tuning(Contract):
    model: str | None = None
    threshold: Value
