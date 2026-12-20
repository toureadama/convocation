
import mysql.connector
import os
from mysql.connector import pooling

# MySQL configuration - Environment variables
DB_HOST = os.getenv('DB_HOST')
DB_PORT = os.getenv('DB_PORT', '3306')
DB_USER = os.getenv('DB_USER')
DB_PASSWORD = os.getenv('DB_PASSWORD')
DB_NAME = os.getenv('DB_NAME', 'douanesci_convocation')

# Validate required environment variables
if not all([DB_HOST, DB_USER, DB_PASSWORD]):
    raise RuntimeError(
        "Missing required environment variables: "
        "DB_HOST, DB_USER, DB_PASSWORD"
    )

# Oracle MySQL HeatWave TLS certificate
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SSL_CA = os.path.join(BASE_DIR, 'mysql-heatwave-ca.pem')

if not os.path.isfile(SSL_CA):
    raise RuntimeError(
        f"MySQL TLS certificate not found: {SSL_CA}"
    )

# Common connection configuration
CONFIG = {
    'host': DB_HOST,
    'port': int(DB_PORT),
    'user': DB_USER,
    'password': DB_PASSWORD,
    'database': DB_NAME,
    'autocommit': False,
    'use_unicode': True,
    'charset': 'utf8mb4',
    'collation': 'utf8mb4_unicode_ci',

    # TLS verification
    'ssl_ca': SSL_CA,
    'ssl_verify_cert': True,
    'ssl_verify_identity': False,
}

# Connection pool (lazy initialized)
CONNECTION_POOL = None
POOL_INITIALIZED = False


def _init_pool():
    """Initialize connection pool on first use."""
    global CONNECTION_POOL, POOL_INITIALIZED

    if POOL_INITIALIZED:
        return

    try:
        CONNECTION_POOL = pooling.MySQLConnectionPool(
            pool_name="douanes_pool",
            pool_size=5,
            pool_reset_session=True,
            **CONFIG
        )
        POOL_INITIALIZED = True

    except Exception as e:
        print(f"[WARNING] Failed to create connection pool: {e}")
        print("[INFO] Falling back to single connections.")
        CONNECTION_POOL = None
        POOL_INITIALIZED = True


def get_db_connection():
    """Get a database connection from the pool or fallback."""
    _init_pool()

    try:
        if CONNECTION_POOL:
            return CONNECTION_POOL.get_connection()

        return mysql.connector.connect(**CONFIG)

    except Exception as e:
        print(f"MySQL Error: {e}")
        return None


def close_connection(conn):
    """Close a connection or return it to the pool."""
    if conn and conn.is_connected():
        conn.close()


def get_db_cursor():
    """Get a connection and dictionary cursor."""
    conn = get_db_connection()

    if not conn:
        return None, None

    cursor = conn.cursor(dictionary=True)
    return conn, cursor
