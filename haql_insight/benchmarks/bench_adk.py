from __future__ import annotations

import time
import asyncio


class BenchmarkADK:
    async def run_all(self, quick: bool = False):
        results = []
        results.append(await self._bench("data_load", self._bench_data_load))
        results.append(await self._bench("query", self._bench_query))
        results.append(await self._bench("analyze", self._bench_analyze))
        return results

    async def _bench(self, name: str, fn, *args):
        start = time.monotonic()
        try:
            if asyncio.iscoroutinefunction(fn):
                await fn(*args)
            else:
                fn(*args)
            elapsed = time.monotonic() - start
            return f"{name}: {elapsed:.3f}s"
        except Exception as e:
            return f"{name}: error - {e}"

    async def _bench_data_load(self):
        from haql_insight.data_engine import DataEngine
        de = DataEngine()
        import pyarrow as pa
        table = pa.table({"x": [1, 2, 3], "y": [4, 5, 6]})
        import tempfile, os
        fd, path = tempfile.mkstemp(suffix=".parquet")
        os.close(fd)
        try:
            de.save(table, path)
            de.load(path)
        finally:
            os.unlink(path)

    async def _bench_query(self):
        import duckdb
        con = duckdb.connect()
        con.execute("SELECT 1").fetchall()

    async def _bench_analyze(self):
        import numpy as np
        data = np.random.randn(10000)
        np.mean(data)
        np.std(data)
