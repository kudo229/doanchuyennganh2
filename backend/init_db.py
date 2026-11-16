import os
import pymysql
from dotenv import load_dotenv

load_dotenv()

DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_NAME = os.getenv("DB_NAME", "meeting_ai")

def init_database():
    print(f"[*] Đang kết nối tới MySQL Server tại {DB_HOST}:{DB_PORT} với user '{DB_USER}'...")
    try:
        conn = pymysql.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            port=DB_PORT,
            charset="utf8mb4"
        )
    except Exception as e:
        print(f"[X] Lỗi kết nối MySQL: {e}")
        return False

    try:
        with conn.cursor() as cursor:
            # 1. Tạo Database với utf8mb4
            print("[*] Đang tạo database meeting_ai (utf8mb4)...")
            cursor.execute(
                "CREATE DATABASE IF NOT EXISTS `meeting_ai` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
            )
            cursor.execute("USE `meeting_ai`;")
            
            # 2. Đọc và thực thi file schema.sql
            sql_path = os.path.join(os.path.dirname(__file__), "schema.sql")
            with open(sql_path, "r", encoding="utf-8") as f:
                content = f.read()
                
            statements = [s.strip() for s in content.split(";") if s.strip()]
            for stmt in statements:
                cursor.execute(stmt)
                
            conn.commit()
            
            # 3. Kiểm tra danh sách bảng đã tạo
            cursor.execute("SHOW TABLES;")
            tables = [row[0] for row in cursor.fetchall()]
            print(f"[✓] Đã tạo thành công Database '{DB_NAME}'!")
            print(f"[✓] Danh sách các bảng hiện có: {tables}")
            return True
    finally:
        conn.close()

if __name__ == "__main__":
    init_database()

