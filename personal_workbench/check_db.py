import os
import sqlite3


def main() -> None:
    db_path = os.path.join('data', 'workbench.db')
    print(f"数据库路径: {db_path}")

    if not os.path.exists(db_path):
        print("错误: 数据库文件不存在。请先启动应用以创建数据库表，或检查路径是否正确。")
        return

    conn = None
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        if not tables:
            print("提示: 数据库中没有找到任何表。")
        else:
            print("数据库中的表:")
            for (name,) in tables:
                print(f"- {name}")
    except Exception as exc:
        print(f"查询数据库时出错: {exc}")
    finally:
        if conn is not None:
            conn.close()


if __name__ == "__main__":
    main()


