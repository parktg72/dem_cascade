from __future__ import annotations
import pandas as pd
from dataclasses import dataclass, field

try:
    from hdbcli import dbapi
except ImportError:
    dbapi = None  # type: ignore


class HanaConnectionError(Exception):
    pass


@dataclass
class HanaClient:
    host: str
    port: int
    user: str
    password: str
    ssl_validate: bool = True
    _conn: object = field(default=None, repr=False)

    def connect(self) -> None:
        try:
            self._conn = dbapi.connect(
                address=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                encrypt=True,
                sslValidateCertificate=self.ssl_validate,
            )
        except Exception as exc:
            raise HanaConnectionError(str(exc)) from exc

    def disconnect(self) -> None:
        if self._conn:
            self._conn.close()
            self._conn = None

    def is_connected(self) -> bool:
        return self._conn is not None

    def query(self, sql: str, chunk_size: int | None = None) -> pd.DataFrame:
        if not self.is_connected():
            raise HanaConnectionError("Not connected")
        cursor = self._conn.cursor()
        cursor.execute(sql)
        cols = [d[0] for d in cursor.description]
        if chunk_size:
            rows = cursor.fetchmany(chunk_size)
        else:
            rows = cursor.fetchall()
        cursor.close()
        return pd.DataFrame(rows, columns=cols)

    def count(self, sql: str) -> int:
        df = self.query(f"SELECT COUNT(*) AS N FROM ({sql})")
        return int(df["N"].iloc[0])
