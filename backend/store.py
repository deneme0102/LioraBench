from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from sqlalchemy import (
    JSON,
    Column,
    Integer,
    MetaData,
    String,
    Table,
    create_engine,
    insert,
    select,
    update,
)

from benchmark.corpus import ROOT, digest

meta = MetaData()
jobs = Table(
    "jobs",
    meta,
    Column("id", String(36), primary_key=True),
    Column("status", String(12), nullable=False),
    Column("created", String(48), nullable=False),
    Column("profile", String(128), nullable=False),
    Column("spec", JSON, nullable=False),
    Column("config", JSON, nullable=False),
    Column("dataset_hash", String(64), nullable=False),
    Column("done", Integer, nullable=False),
    Column("total", Integer, nullable=False),
    Column("error", String(80)),
    Column("summary", JSON),
    Column("cohort", String(64)),
)
reports = Table(
    "reports",
    meta,
    Column("id", String(36), primary_key=True),
    Column("data", JSON, nullable=False),
)
reviews = Table(
    "reviews",
    meta,
    Column("id", String(36), primary_key=True),
    Column("run_id", String(36), nullable=False, index=True),
    Column("data", JSON, nullable=False),
)


def now():
    return datetime.now(UTC).isoformat()


class Store:
    def __init__(self, url: str):
        if url.startswith("sqlite"):
            (ROOT / "var").mkdir(exist_ok=True)
        self.engine = create_engine(url, pool_pre_ping=True)
        meta.create_all(self.engine)

    def enqueue(self, spec, profile, size, dataset_hash):
        uid = str(uuid4())
        with self.engine.begin() as db:
            db.execute(
                insert(jobs).values(
                    id=uid,
                    status="queued",
                    created=now(),
                    profile=spec.profile,
                    done=0,
                    total=size,
                    config=profile.model_dump(),
                    spec=spec.model_dump(),
                    dataset_hash=dataset_hash,
                )
            )
        return uid

    def update(self, uid, **fields):
        with self.engine.begin() as db:
            db.execute(update(jobs).where(jobs.c.id == uid).values(**fields))

    def finish(self, report, *, archived=False):
        uid = report["id"]
        summary = report["summary"]
        size = summary["success"]["n"]
        fields = {
            "status": "completed",
            "summary": summary,
            "cohort": report["cohort"],
            "done": size,
        }
        with self.engine.begin() as db:
            if archived:
                if db.scalar(select(jobs.c.id).where(jobs.c.id == uid)):
                    return
                db.execute(
                    insert(jobs).values(
                        id=uid,
                        created=report["started_at"],
                        profile=report["spec"]["profile"],
                        total=size,
                        config=report["model"],
                        spec=report["spec"],
                        dataset_hash=digest(report["dataset"]),
                        **fields,
                    )
                )
            else:
                db.execute(update(jobs).where(jobs.c.id == uid).values(**fields))
            db.execute(insert(reports).values(id=uid, data=report))

    def seed(self, folder: Path):
        from benchmark.check import verify

        for path in sorted(folder.glob("*/report.json")):
            report = verify(path, check_csv=True)
            self.finish(report, archived=True)

    def get(self, uid):
        with self.engine.connect() as db:
            row = db.execute(select(jobs).where(jobs.c.id == uid)).mappings().first()
        if row:
            return self.public(dict(row))
        return None

    @staticmethod
    def public(row):
        config = row.pop("config")
        row["model"] = config["model"]
        row["provider"] = config["provider"]
        return row

    def history(self):
        with self.engine.connect() as db:
            rows = db.execute(select(jobs).order_by(jobs.c.created.desc())).mappings().all()
        return [self.public(dict(r)) for r in rows]

    def report(self, uid):
        with self.engine.connect() as db:
            return db.scalar(select(reports.c.data).where(reports.c.id == uid))

    def next_job(self):
        with self.engine.begin() as db:
            row = (
                db.execute(
                    select(jobs)
                    .where(jobs.c.status == "queued")
                    .order_by(jobs.c.created, jobs.c.id)
                    .limit(1)
                )
                .mappings()
                .first()
            )
            if row:
                db.execute(update(jobs).where(jobs.c.id == row["id"]).values(status="running"))
                return dict(row)
        return None

    def recover(self):
        with self.engine.begin() as db:
            db.execute(
                update(jobs)
                .where(jobs.c.status == "running")
                .values(status="failed", error="interrupted")
            )

    def review(self, uid, data):
        with self.engine.begin() as db:
            db.execute(insert(reviews).values(id=str(uuid4()), run_id=uid, data=data))

    def get_reviews(self, uid):
        with self.engine.connect() as db:
            return list(db.scalars(select(reviews.c.data).where(reviews.c.run_id == uid)))
