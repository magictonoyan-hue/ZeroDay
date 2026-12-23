def role_of(con, user: str):
    return con.execute(f"SELECT role FROM users WHERE name='{user}'").fetchone()
