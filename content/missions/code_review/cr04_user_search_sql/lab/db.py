def find_user(con, name: str):
    # BUG 1: SQL-инъекция через f-string!
    sql = f"SELECT name, role FROM users WHERE name = '{name}'"
    return con.execute(sql).fetchone()
