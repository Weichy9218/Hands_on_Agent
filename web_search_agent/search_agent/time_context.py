from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from search_agent.config import ConfigurationError


@dataclass(frozen=True)
class TimeContext:
    timezone_name: str
    now: datetime

    @property
    def today(self) -> str:
        return self.now.date().isoformat()

    @property
    def yesterday(self) -> str:
        return (self.now.date() - timedelta(days=1)).isoformat()

    @property
    def tomorrow(self) -> str:
        return (self.now.date() + timedelta(days=1)).isoformat()

    def to_dict(self) -> dict[str, str]:
        return {
            "timezone": self.timezone_name,
            "now_iso": self.now.isoformat(),
            "today": self.today,
            "yesterday": self.yesterday,
            "tomorrow": self.tomorrow,
            "weekday": self.now.strftime("%A"),
        }


def build_time_context(timezone_name: str) -> TimeContext:
    try:
        zone = ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError as exc:
        raise ConfigurationError(f"无效时区：{timezone_name}") from exc

    return TimeContext(timezone_name=timezone_name, now=datetime.now(zone))
