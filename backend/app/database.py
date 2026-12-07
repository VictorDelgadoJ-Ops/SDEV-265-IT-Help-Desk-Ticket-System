import psycopg


def connect_database(config):
    database_url = config.get("DATABASE_URL")
    if database_url:
        return psycopg.connect(database_url, connect_timeout=3)

    return psycopg.connect(
        host=config["DB_HOST"],
        port=config["DB_PORT"],
        dbname=config["DB_NAME"],
        user=config["DB_USER"],
        password=config["DB_PASSWORD"],
        connect_timeout=3,
    )
