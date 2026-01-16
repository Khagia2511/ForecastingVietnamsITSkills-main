# Vietnam IT Job Skills Forecasting

Dự án thu thập và phân tích dữ liệu việc làm IT từ các trang web việc làm hàng đầu Việt Nam.

## Cấu trúc dự án

```plaintext
.
├── data/                       # Thư mục chính chứa code và dữ liệu
│   ├── main_crawler.py        # Script chính để chạy crawler
│   ├── database_manager.py    # Quản lý database
│   ├── crawler/               # Các crawler cho từng website
│   │   ├── topcv_crawler.py
│   │   ├── careerviet_crawler.py
│   │   ├── vietnamworks_crawler.py
│   │   └── vlance_crawler.py
│   ├── db/                    # Databases
│   │   ├── topcv/
│   │   ├── careerviet/
│   │   ├── vietnamworks/
│   │   └── vlance/
│   └── tools/                 # Tiện ích preprocessing
│       └── preprocess_db.py
├── source/                     # Source files (nếu có)
├── requirements.txt           # Python dependencies
└── README.md
```

## Cài đặt

1. Clone repository:

```bash
git clone <repository-url>
cd ForecastingVietnamsITSkills
```

2. Tạo virtual environment:

```bash
python -m venv venv
venv\Scripts\activate  # Windows
```

3. Cài đặt dependencies:

```bash
pip install -r requirements.txt
```

## Sử dụng

Chạy script chính:

```bash
python data/main_crawler.py
```

Menu sẽ hiển thị các lựa chọn:
- 1. Cào dữ liệu từ TopCV
- 2. Cào dữ liệu từ CareerViet
- 3. Cào dữ liệu từ VietnamWorks
- 4. Cào dữ liệu từ VLance
- 5. Thoát

Preprocessing:

```bash
python data/tools/preprocess_db.py
```

## Ghi chú

- VLance dừng ở trang 2827
- Dữ liệu được lưu trong thư mục `data/db/`
- Logs được lưu trong `data/`
