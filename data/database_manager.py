# File: database_manager.py
import sqlite3
import logging
import os


def setup_database(db_name="db/it_jobs.db", source=None):
    """
    Thiết lập database với schema phù hợp theo source.

    Args:
        db_name: Đường dẫn đến database
        source: Tên nguồn ('vlance' sẽ dùng schema mở rộng cho freelance)
    """
    try:
        db_dir = os.path.dirname(db_name)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir)
            print(f"Đã tạo thư mục: {db_dir}")

        conn = sqlite3.connect(db_name)
        cursor = conn.cursor()

        # Kiểm tra xem bảng đã tồn tại chưa
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='jobs'"
        )
        table_exists = cursor.fetchone()

        if not table_exists:
            # Tạo bảng mới với schema đầy đủ
            if source and source.lower() == "vlance":
                # Schema tối giản cho VLance (freelance) - chỉ các cột quan trọng
                cursor.execute("""
                    CREATE TABLE jobs (
                        JobID TEXT PRIMARY KEY,
                        Title TEXT,
                        Link TEXT,
                        JobDescription TEXT,
                        JobType TEXT,
                        Location TEXT,
                        Skills TEXT,
                        BudgetText TEXT,
                        BidCount INTEGER,
                        DeadlineText TEXT,
                        ClientURL TEXT,
                        ScrapeDate TEXT,
                        Source TEXT
                    )
                """)
            else:
                # Schema chuẩn cho các trang tuyển dụng (mở rộng)
                cursor.execute("""
                    CREATE TABLE jobs (
                        JobID TEXT PRIMARY KEY,
                        Title TEXT,
                        Company TEXT,
                        CompanyImageURL TEXT,
                        Salary TEXT,
                        Location TEXT,
                        City TEXT,
                        Experience TEXT,
                        Description TEXT,
                        PostDate TEXT,
                        Tags TEXT,
                        ITRoleType TEXT,
                        MainProgrammingLanguages TEXT,
                        KeyTechnologies TEXT,
                        Link TEXT,
                        ScrapeDate TEXT,
                        Source TEXT
                    )
                """)
        else:
            # Bảng đã tồn tại, kiểm tra schema và migrate nếu cần
            cursor.execute("PRAGMA table_info(jobs)")
            existing_columns = [row[1] for row in cursor.fetchall()]
            
            if source and source.lower() == "vlance":
                # Lấy danh sách cột hiện tại
                cursor.execute("PRAGMA table_info(jobs)")
                existing_columns = [row[1] for row in cursor.fetchall()]
                
                # Các cột cần có cho VLance (schema tối giản)
                required_vlance_columns = {
                    "JobID": "TEXT PRIMARY KEY",
                    "Title": "TEXT",
                    "Link": "TEXT",
                    "JobDescription": "TEXT",
                    "JobType": "TEXT",
                    "Location": "TEXT",
                    "Skills": "TEXT",
                    "BudgetText": "TEXT",
                    "BidCount": "INTEGER",
                    "DeadlineText": "TEXT",
                    "ClientURL": "TEXT",
                    "ScrapeDate": "TEXT",
                    "Source": "TEXT"
                }
                
                # Thêm các cột còn thiếu (bỏ qua PRIMARY KEY)
                for col_name, col_type in required_vlance_columns.items():
                    if col_name not in existing_columns and "PRIMARY KEY" not in col_type:
                        try:
                            cursor.execute(
                                f"ALTER TABLE jobs ADD COLUMN {col_name} {col_type.replace(' PRIMARY KEY', '')}"
                            )
                        except sqlite3.OperationalError:
                            # Cột đã tồn tại, bỏ qua
                            pass
            else:
                # Migrate schema cho các trang tuyển dụng khác
                new_columns = {
                    "CompanyImageURL": "TEXT",
                    "City": "TEXT",
                    "Description": "TEXT",
                    "ITRoleType": "TEXT",
                    "MainProgrammingLanguages": "TEXT",
                    "KeyTechnologies": "TEXT"
                }
                
                for col_name, col_type in new_columns.items():
                    if col_name not in existing_columns:
                        try:
                            cursor.execute(f"ALTER TABLE jobs ADD COLUMN {col_name} {col_type}")
                        except sqlite3.OperationalError:
                            pass

        conn.commit()
        return conn, cursor
    except Exception as e:
        logging.error(f"Lỗi khi thiết lập database: {e}")
        return None, None


def save_job_to_db(cursor, job_data, source=None):
    """
    Lưu job vào database. Tự động điều chỉnh columns theo source.

    Args:
        cursor: Database cursor
        job_data: Dictionary chứa dữ liệu job
        source: Tên nguồn để xác định schema
    """
    # Kiểm tra xem có các cột mở rộng cho VLance không
    cursor.execute("PRAGMA table_info(jobs)")
    columns = [row[1] for row in cursor.fetchall()]

    # Xác định các cột cần insert theo source
    if source and source.lower() == "vlance":
        # Schema tối giản cho VLance - chỉ các cột quan trọng
        vlance_columns = [
            "JobID",
            "Title",
            "Link",
            "JobDescription",
            "JobType",
            "Location",
            "Skills",
            "BudgetText",
            "BidCount",
            "DeadlineText",
            "ClientURL",
            "ScrapeDate",
            "Source",
        ]
        available_columns = [col for col in vlance_columns if col in columns]
    else:
        # Schema chuẩn cho các trang tuyển dụng (mở rộng)
        base_columns = [
            "JobID",
            "Title",
            "Company",
            "CompanyImageURL",
            "Salary",
            "Location",
            "City",
            "Experience",
            "Description",
            "PostDate",
            "Tags",
            "ITRoleType",
            "MainProgrammingLanguages",
            "KeyTechnologies",
            "Link",
            "ScrapeDate",
            "Source",
        ]
        available_columns = [col for col in base_columns if col in columns]
    
    placeholders = ", ".join(["?" for _ in available_columns])
    column_names = ", ".join(available_columns)
    values = tuple(job_data.get(col, None) for col in available_columns)

    query = f"""
        INSERT OR IGNORE INTO jobs ({column_names})
        VALUES ({placeholders})
    """
    cursor.execute(query, values)
