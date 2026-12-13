from __future__ import annotations
import json
import os
import pathlib
import time
from datetime import date, datetime, timedelta
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from .models import DownloadTask


class StatsManager:
    def __init__(self, data_dir: pathlib.Path | str):
        self._dir = pathlib.Path(data_dir)
        self._file = self._dir / "stats.json"
        self._records: list[dict] = []
        self._load()

    def _load(self) -> None:
        if not self._file.exists():
            return
        try:
            data = json.loads(self._file.read_text(encoding="utf-8"))
            if isinstance(data, list):
                self._records = data
        except Exception:
            self._records = []

    def _save(self) -> None:
        self._dir.mkdir(parents=True, exist_ok=True)
        temp_file = self._file.with_suffix(".tmp")
        try:
            temp_file.write_text(
                json.dumps(self._records, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            temp_file.replace(self._file)
        except Exception:
            if temp_file.exists():
                try:
                    temp_file.unlink()
                except OSError:
                    pass

    def record(self, task: "DownloadTask") -> None:
        size = 0
        if task.file_path and os.path.isfile(task.file_path):
            try:
                size = os.path.getsize(task.file_path)
            except OSError:
                size = 0

        now = datetime.now()
        entry = {
            "timestamp": time.time(),
            "date": now.strftime("%Y-%m-%d"),
            "bytes": size,
            "title": task.title or "",
            "url": task.url or "",
        }
        self._records.append(entry)
        self._save()

    def get_summary(
        self,
        days: Optional[int] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> dict:
        records = self._filter_records(days, start_date, end_date)
        total_bytes = sum(int(r.get("bytes", 0)) for r in records)
        total_count = len(records)
        return {
            "total_bytes": total_bytes,
            "total_count": total_count,
        }

    @staticmethod
    def _record_date(record: dict) -> Optional[date]:
        ds = record.get("date")
        if isinstance(ds, str):
            try:
                return datetime.strptime(ds, "%Y-%m-%d").date()
            except ValueError:
                pass
        ts = record.get("timestamp")
        if ts is not None:
            try:
                return datetime.fromtimestamp(float(ts)).date()
            except (TypeError, ValueError, OSError):
                pass
        return None

    def _filter_records(
        self,
        days: Optional[int],
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> list[dict]:
        if start_date is not None and end_date is not None:
            if start_date > end_date:
                start_date, end_date = end_date, start_date
            filtered: list[dict] = []
            for r in self._records:
                rec_date = self._record_date(r)
                if rec_date is not None and start_date <= rec_date <= end_date:
                    filtered.append(r)
            return filtered
        if not days or days <= 0:
            return self._records
        cutoff = time.time() - (days * 86400)
        return [r for r in self._records if float(r.get("timestamp", 0)) >= cutoff]

    def get_daily(
        self,
        days: int = 7,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> list[dict]:
        if start_date is not None and end_date is not None:
            if start_date > end_date:
                start_date, end_date = end_date, start_date
            num_days = (end_date - start_date).days + 1
            anchor_start = start_date
        else:
            today = datetime.now().date()
            if days <= 0:
                if not self._records:
                    num_days = 7
                else:
                    first_date_str = min(r.get("date", today.strftime("%Y-%m-%d")) for r in self._records)
                    try:
                        first_date = datetime.strptime(first_date_str, "%Y-%m-%d").date()
                        delta = (today - first_date).days + 1
                        num_days = max(7, min(delta, 90))
                    except Exception:
                        num_days = 30
            else:
                num_days = days
            anchor_start = today - timedelta(days=num_days - 1)

        date_map: dict[str, dict] = {}
        for i in range(num_days):
            d = anchor_start + timedelta(days=i)
            ds = d.strftime("%Y-%m-%d")
            label = d.strftime("%d %b")
            date_map[ds] = {"date": ds, "label": label, "bytes": 0, "count": 0}

        for r in self._records:
            rec_ds = r.get("date")
            if isinstance(rec_ds, str) and rec_ds in date_map:
                date_map[rec_ds]["bytes"] += int(r.get("bytes", 0))
                date_map[rec_ds]["count"] += 1

        return list(date_map.values())

    def clear(self) -> None:
        self._records.clear()
        self._save()
