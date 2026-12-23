def transfer(con, src: str, dst: str, amount: int) -> bool:
    # BUG: нет проверки amount <= 0, нет проверки баланса и транзакции
    con.execute("UPDATE accounts SET balance = balance - ? WHERE name = ?", (amount, src))
    con.execute("UPDATE accounts SET balance = balance + ? WHERE name = ?", (amount, dst))
    return True
