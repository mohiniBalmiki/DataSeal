import json
from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, Integer, String, Text, UniqueConstraint, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


class VersionRow(Base):
    """Off-chain copy of a registered version. The chain holds only the root; this table keeps
    the per-file hashes so a failed check can say *which* files changed."""

    __tablename__ = "versions"
    __table_args__ = (UniqueConstraint("dataset_id", "idx"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    dataset_id: Mapped[str] = mapped_column(String(64), index=True)
    idx: Mapped[int] = mapped_column(Integer)
    label: Mapped[str] = mapped_column(String(200), default="")
    licence_uri: Mapped[str] = mapped_column(String(500), default="")
    algorithm: Mapped[str] = mapped_column(String(20), default="sha256")
    root: Mapped[str] = mapped_column(String(64))
    manifest: Mapped[str] = mapped_column(Text)
    tx_hash: Mapped[str] = mapped_column(String(80))
    gas_used: Mapped[int] = mapped_column(Integer, default=0)
    hash_ms: Mapped[float] = mapped_column(Float, default=0)
    tx_ms: Mapped[float] = mapped_column(Float, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))

    def manifest_dict(self) -> dict:
        return json.loads(self.manifest)


def make_session_factory(url: str):
    kwargs = {"connect_args": {"check_same_thread": False}} if url.startswith("sqlite") else {}
    engine = create_engine(url, **kwargs)
    Base.metadata.create_all(engine)
    return sessionmaker(engine, expire_on_commit=False)
