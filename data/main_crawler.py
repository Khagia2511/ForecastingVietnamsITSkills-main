# File: main.py
import subprocess
import sys
import os  # Thêm thư viện os


def show_main_menu():
    """Hiển thị menu chính và trả về lựa chọn của người dùng."""
    print("\n" + "=" * 40)
    print("CHƯƠNG TRÌNH CÀO DỮ LIỆU VIỆC LÀM IT")
    print("=" * 40)
    print("1. Cào dữ liệu từ TopCV")
    print("2. Cào dữ liệu từ CareerViet")
    print("3. Cào dữ liệu từ VietnamWorks")
    print("4. Cào dữ liệu từ VLance")
    print("5. Thoát")
    print("-" * 40)
    return input("Vui lòng chọn một trang web để cào: ")


# --- CẬP NHẬT: Thêm logic đường dẫn thư mục 'crawler' ---
def run_crawler(script_name):
    """Thực thi một file crawler nằm trong thư mục 'crawler'."""

    # Xác định đường dẫn tuyệt đối của thư mục chứa main_crawler.py
    script_dir = os.path.dirname(os.path.abspath(__file__))
    crawler_folder = os.path.join(script_dir, "crawler")
    script_path = os.path.join(crawler_folder, script_name)

    print(f"\n>>> Đang chạy file: {script_path}...")
    try:
        # Kiểm tra xem file có tồn tại không trước khi chạy
        if not os.path.exists(script_path):
            print(
                f"LỖI: Không tìm thấy file '{script_path}'. Vui lòng kiểm tra lại cấu trúc thư mục."
            )
            return

        # Sử dụng sys.executable để đảm bảo dùng đúng trình thông dịch Python đang chạy main.py
        subprocess.run([sys.executable, script_path], check=True)

    except subprocess.CalledProcessError as e:
        print(f"LỖI: File '{script_path}' đã chạy và kết thúc với lỗi: {e}")
    except Exception as e:
        print(f"Đã có lỗi không xác định xảy ra: {e}")

    print("<<< Đã quay trở lại menu chính.")


if __name__ == "__main__":
    while True:
        choice = show_main_menu()

        if choice == "1":
            run_crawler("topcv_crawler.py")
        elif choice == "2":
            run_crawler("careerviet_crawler.py")
        elif choice == "3":
            run_crawler("vietnamworks_crawler.py")
        elif choice == "4":
            run_crawler("vlance_crawler.py")
        elif choice == "5":
            print("Tam biet!")
            break
        else:
            print("Lựa chọn không hợp lệ. Vui lòng chọn lại.")
