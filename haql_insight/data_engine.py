from __future__ import annotations

from pathlib import Path
from typing import Optional

import pyarrow as pa
import pyarrow.parquet as pq
import pyarrow.dataset as ds


class DataEngine:
    def load(self, path: str) -> pa.Table:
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(f"Path not found: {path}")
        if p.is_dir():
            return ds.dataset(str(p)).to_table()
        ext = p.suffix.lower()
        if ext == ".parquet":
            return pq.read_table(str(p))
        elif ext == ".csv":
            import pandas as pd
            return pa.Table.from_pandas(pd.read_csv(p))
        elif ext == ".json":
            import pandas as pd
            return pa.Table.from_pandas(pd.read_json(p))
        else:
            return pq.read_table(str(p))

    def query(self, sql: str) -> pa.Table:
        import duckdb
        con = duckdb.connect()
        result = con.execute(sql)
        return result.fetch_arrow_table()

    def save(self, table: pa.Table, path: str, compression: str = "zstd") -> str:
        pq.write_table(table, path, compression=compression)
        return path

    def from_pandas(self, df) -> pa.Table:
        return pa.Table.from_pandas(df)
