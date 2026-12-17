"""Convert an IPUMS-I CSV(.gz) extract into per-year parquet parts (same schema as data/), adding GEO2_PK and DISTPK."""
import sys, duckdb, pathlib
src, out = sys.argv[1], pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
con = duckdb.connect(); con.execute("SET threads=2; SET memory_limit='3GB'")
ref = duckdb.connect().execute("DESCRIBE SELECT * FROM 'data/pak_census_1973_part1.parquet'").fetchall()
types = {c: t for c, t, *_ in ref}; types.update({"GEO2_PK": "INTEGER", "DISTPK": "SMALLINT"})
cols = con.execute(f"SELECT * FROM read_csv('{src}', header=true, sample_size=-1) LIMIT 0").description
sel = ", ".join(f'CAST("{c[0]}" AS {types.get(c[0], "INTEGER")}) AS "{c[0]}"' for c in cols)
con.execute(f"CREATE TABLE t AS SELECT {sel} FROM read_csv('{src}', header=true, all_varchar=true)")
for y, parts in [(1973, 1), (1981, 3), (1998, 3)]:
    n = con.execute(f"SELECT count(DISTINCT SERIAL) FROM t WHERE YEAR={y}").fetchone()[0]
    for p in range(parts):
        con.execute(f"""COPY (SELECT * FROM t WHERE YEAR={y} AND hash(SERIAL) % {parts} = {p} ORDER BY SERIAL, PERNUM)
                       TO '{out}/pak_census_{y}_part{p+1}.parquet' (FORMAT PARQUET, COMPRESSION ZSTD)""")
    print(y, n, "households")
