"""Chat history in MySQL. Leave MYSQL_HOST unset to turn history off."""
import json, os
import pymysql

def run(sql, args=()):
    name = os.getenv("MYSQL_DATABASE", "data_detective")
    if not name.replace("_", "").isalnum():
        raise ValueError("MYSQL_DATABASE can only use letters, numbers and _")
    con = pymysql.connect(host=os.environ["MYSQL_HOST"], user=os.environ["MYSQL_USER"],
                          password=os.environ["MYSQL_PASSWORD"], port=int(os.getenv("MYSQL_PORT", "3306")),
                          charset="utf8mb4", autocommit=True, connect_timeout=5)
    try:
        with con.cursor() as cur:
            cur.execute(f"CREATE DATABASE IF NOT EXISTS {name}")
            cur.execute(f"USE {name}")
            cur.execute("CREATE TABLE IF NOT EXISTS chats (id INT AUTO_INCREMENT PRIMARY KEY, "
                        "asked_at BIGINT NOT NULL, data LONGTEXT NOT NULL)")
            cur.execute(sql, args)
            return cur.fetchall()
    finally:
        con.close()

def save(item):
    run("INSERT INTO chats (asked_at, data) VALUES (%s, %s)", (item["time"], json.dumps(item, default=str)))

def latest():
    return [json.loads(row[0]) for row in run("SELECT data FROM chats ORDER BY id DESC LIMIT 50")]

def clear():
    run("DELETE FROM chats")
