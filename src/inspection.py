"""Read-only inspection and deterministic terminal presentation."""

from contextlib import closing
from textwrap import wrap

from .database import DB_PATH, get_connection

TABLE_QUERIES = {
    "Outlet": "SELECT * FROM Outlet ORDER BY outletNumber;",
    "Vehicle": "SELECT * FROM Vehicle ORDER BY registrationNumber;",
    "Client": "SELECT * FROM Client ORDER BY clientNumber;",
    "HireAgreement": "SELECT * FROM HireAgreement ORDER BY hireNumber;",
    "Staff": "SELECT * FROM Staff ORDER BY staffNumber;",
}
COUNT_QUERIES = {
    name: f'SELECT COUNT(*) FROM "{name}";' for name in TABLE_QUERIES
}
SCHEMA_QUERY = """SELECT type, name, tbl_name, sql
FROM sqlite_schema
WHERE type IN ('table', 'trigger', 'index')
ORDER BY type, name;"""


def _cell(value):
    if value is None:
        return "NULL"
    # Keep whitespace and control characters visible without injecting terminal
    # control sequences or splitting the tabular presentation into extra lines.
    return "".join(c if c.isprintable() else repr(c)[1:-1] for c in str(value))


def display_query_results(columns, rows) -> None:
    """Print all results, including headers for empty results; never truncate."""
    columns = tuple(columns)
    rows = [tuple(_cell(value) for value in row) for row in rows]
    widths = [max([len(name)] + [len(row[i]) for row in rows])
              for i, name in enumerate(columns)]

    def line(values):
        return " | ".join(value.ljust(width) for value, width in zip(values, widths))

    print(line(columns))
    print("-+-".join("-" * width for width in widths))
    for row in rows:
        print(line(row))
    print(f"({len(rows)} row{'s' if len(rows) != 1 else ''})")


def _fetch(conn, sql, parameters=()):
    cursor = conn.execute(sql, parameters)
    return tuple(item[0] for item in cursor.description), cursor.fetchall()


def display_schema(db_path=DB_PATH, *, compact=False) -> None:
    """Show actual schema metadata; compact mode suits a screenshot."""
    with closing(get_connection(db_path, mode="ro")) as conn:
        _, objects = _fetch(conn, SCHEMA_QUERY)
        managed = set(TABLE_QUERIES)
        objects = [obj for obj in objects if obj[2] in managed]
        print(f"Tables: {sum(obj[0] == 'table' for obj in objects)}")
        print(f"Triggers: {sum(obj[0] == 'trigger' for obj in objects)}")
        print(f"Indexes: {sum(obj[0] == 'index' for obj in objects)}")
        if compact:
            print("\nAttributes: T=TEXT, I=INTEGER, R=REAL; !=NOT NULL; ?=nullable")
            print("PK=primary key; AK=alternate key; FK=foreign key")
            type_codes = {"TEXT": "T", "INTEGER": "I", "REAL": "R"}
            for name in TABLE_QUERIES:
                _, rows = _fetch(conn, "SELECT * FROM pragma_table_info(?);", (name,))
                _, fks = _fetch(conn, "SELECT * FROM pragma_foreign_key_list(?);", (name,))
                _, indexes = _fetch(conn, "SELECT * FROM pragma_index_list(?);", (name,))
                alternate = set()
                for index in indexes:
                    if index[2] and index[3] == "u":
                        _, members = _fetch(conn, "SELECT * FROM pragma_index_info(?);", (index[1],))
                        if len(members) == 1:
                            alternate.add(members[0][2])
                foreign = {row[3] for row in fks}
                attributes = []
                for _, column, kind, required, _, pk in rows:
                    flags = [label for label, present in (("PK", pk), ("AK", column in alternate),
                                                           ("FK", column in foreign)) if present]
                    suffix = "/" + "/".join(flags) if flags else ""
                    attributes.append(f"{column}:{type_codes.get(kind, kind)}{'!' if required else '?'}{suffix}")
                print(f"\n{name}:")
                print("\n".join(wrap(", ".join(attributes), width=106, initial_indent="  ",
                                     subsequent_indent="  ", break_long_words=False, break_on_hyphens=False)))
                for fk in fks:
                    print(f"  FK {fk[3]} -> {fk[2]}.{fk[4]} (UPDATE {fk[5]}, DELETE {fk[6]})")
            print("\nTriggers:")
            for kind, name, table, _ in objects:
                if kind == "trigger":
                    print(f"{name} ({table})")
            return

        print("\nSchema object definitions:")
        for kind, name, table, sql in objects:
            print(f"\n{kind.upper()}: {name} ({table})")
            print(sql if sql is not None else "Implicit index")
        for name in TABLE_QUERIES:
            print(f"\n{name}: attribute metadata")
            display_query_results(*_fetch(conn, "SELECT * FROM pragma_table_info(?);", (name,)))
            print("Foreign keys:")
            display_query_results(*_fetch(conn, "SELECT * FROM pragma_foreign_key_list(?);", (name,)))
            print("Indexes:")
            columns, indexes = _fetch(conn, "SELECT * FROM pragma_index_list(?);", (name,))
            display_query_results(columns, indexes)
            for index in indexes:
                print(f"Index attributes: {index[1]}")
                display_query_results(*_fetch(conn, "SELECT * FROM pragma_index_info(?);", (index[1],)))


def display_table_contents(db_path=DB_PATH, *, table=None, compact=False) -> None:
    """Execute the explicit contents queries for one or all managed relations."""
    names = tuple(TABLE_QUERIES) if table is None else (table,)
    with closing(get_connection(db_path, mode="ro")) as conn:
        for name in names:
            sql = TABLE_QUERIES[name]
            print(f"\n{name}\n{sql}")
            columns, rows = _fetch(conn, sql)
            if compact and not rows:
                print("\n".join(wrap(", ".join(columns), width=106,
                                     break_long_words=False, break_on_hyphens=False)))
                print("(0 rows)")
            else:
                display_query_results(columns, rows)


def display_tuple_counts(db_path=DB_PATH) -> None:
    """Display actual tuple counts for all five relations."""
    with closing(get_connection(db_path, mode="ro")) as conn:
        counts = [(name, conn.execute(sql).fetchone()[0])
                  for name, sql in COUNT_QUERIES.items()]
    display_query_results(("Relation", "Tuples"), counts)
    print(f"Total tuples: {sum(count for _, count in counts)}")
