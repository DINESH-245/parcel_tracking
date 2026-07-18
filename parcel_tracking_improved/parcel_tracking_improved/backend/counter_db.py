import sqlite3

DB_NAME = "parcel_counter.db"


def init_db():

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS parcel_counts (
        office TEXT PRIMARY KEY,
        subdist TEXT,
        district TEXT,
        state TEXT,
        count INTEGER
    )
    """)

    conn.commit()
    conn.close()


def update_counter(office, subdist, district, state):

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("SELECT count FROM parcel_counts WHERE office=?", (office,))
    row = cursor.fetchone()

    if row:
        new_count = row[0] + 1

        cursor.execute(
            "UPDATE parcel_counts SET count=? WHERE office=?",
            (new_count, office)
        )

    else:

        cursor.execute(
            "INSERT INTO parcel_counts VALUES (?,?,?,?,?)",
            (office, subdist, district, state, 1)
        )

    conn.commit()
    conn.close()


def get_counts():

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("SELECT office, subdist, district, state, count FROM parcel_counts")

    data = cursor.fetchall()

    conn.close()

    result = []

    for row in data:
        result.append({
            "office": row[0],
            "subdist": row[1],
            "district": row[2],
            "state": row[3],
            "count": row[4]
        })

    return result