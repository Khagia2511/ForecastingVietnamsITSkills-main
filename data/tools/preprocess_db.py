# File: preprocess_db.py
# Pipeline xử lý/preprocessing database sau khi cào từ nhiều nguồn
import sqlite3
import re
import os
import sys
import csv
import pandas as pd
import requests
from bs4 import BeautifulSoup

# ============================================================================
# CẤU HÌNH VÀ BẢN ĐỒ PHÂN LOẠI
# ============================================================================

# Bản đồ công nghệ để chuẩn hóa ProgrammingLanguages
TECHNOLOGY_MAP = {
    # JavaScript Frameworks/Libraries
    "Next.js": "Next.js",
    "Nuxt.js": "Nuxt.js",
    "React Native": "React Native",
    "ReactJS": "React.js",
    "React": "React.js",
    "AngularJS": "AngularJS",
    "Angular": "Angular",
    "VueJS": "Vue.js",
    "Vue": "Vue.js",
    "Node.js": "Node.js",
    "NodeJS": "Node.js",
    "Express.js": "Node.js",
    "NestJS": "NestJS",
    "jQuery": "jQuery",
    "Svelte": "Svelte",
    "Gatsby": "Gatsby",
    # Ngôn ngữ lập trình
    "Python": "Python",
    "JavaScript": "JavaScript",
    "TypeScript": "TypeScript",
    "Java": "Java",
    "Kotlin": "Kotlin",
    "PHP": "PHP",
    "Go": "Go",
    "Ruby": "Ruby",
    "Swift": "Swift",
    "Objective-C": "Objective-C",
    "SQL": "SQL",
    "Scala": "Scala",
    "Rust": "Rust",
    "Dart": "Dart",
    "C++": "C++",
    "C#": "C#",
    # .NET Platform
    ".NET Core": ".NET",
    "ASP.NET": ".NET",
    "Entity Framework": ".NET",
    ".NET": ".NET",
    "ASP.NET Core": ".NET",
    "Blazor": ".NET",
    # Java Platform & Frameworks
    "Spring Boot": "Spring Boot",
    "SpringBoot": "Spring Boot",  # ← THÊM: Biến thể viết liền
    "springboot": "Spring Boot",  # ← THÊM: lowercase
    "Spring": "Spring",
    "Spring Framework": "Spring",
    "Spring MVC": "Spring",
    "Spring Cloud": "Spring",
    "Hibernate": "Hibernate",
    "JPA": "JPA",  # ← THÊM
    "MyBatis": "MyBatis",  # ← THÊM
    "Struts": "Struts",  # ← THÊM
    "Maven": "Maven",  # ← THÊM
    "Gradle": "Gradle",  # ← THÊM
    # PHP Frameworks
    "Laravel": "Laravel",
    "Symfony": "Symfony",  # ← THÊM
    "CodeIgniter": "CodeIgniter",  # ← THÊM
    "Zend": "Zend",  # ← THÊM
    # Python Frameworks/Libraries
    "Django": "Django",
    "Flask": "Flask",
    "FastAPI": "FastAPI",
    "Pandas": "Pandas",
    "NumPy": "NumPy",
    "TensorFlow": "TensorFlow",  # ← THÊM
    "PyTorch": "PyTorch",  # ← THÊM
    "Scikit-learn": "Scikit-learn",  # ← THÊM
    # Mobile
    "Flutter": "Flutter",
    "Xamarin": "Xamarin",  # ← THÊM
    "Ionic": "Ionic",  # ← THÊM
    # Databases
    "MySQL": "MySQL",  # ← THÊM
    "PostgreSQL": "PostgreSQL",  # ← THÊM
    "MongoDB": "MongoDB",  # ← THÊM
    "Redis": "Redis",  # ← THÊM
    "Elasticsearch": "Elasticsearch",  # ← THÊM
    "Oracle": "Oracle",  # ← THÊM
    "SQL Server": "SQL Server",  # ← THÊM
    "Cassandra": "Cassandra",  # ← THÊM
    # DevOps & Cloud
    "Docker": "Docker",
    "Kubernetes": "Kubernetes",
    "AWS": "AWS",
    "Azure": "Azure",
    "Google Cloud": "GCP",
    "GCP": "GCP",
    "Terraform": "Terraform",
    "Ansible": "Ansible",
    "Jenkins": "Jenkins",
    "CI/CD": "CI/CD",
    "Git": "Git",
    "GitLab": "GitLab",  # ← THÊM
    "GitHub Actions": "GitHub Actions",  # ← THÊM
    "CircleCI": "CircleCI",  # ← THÊM
    # Message Queue & Cache
    "RabbitMQ": "RabbitMQ",  # ← THÊM
    "Kafka": "Kafka",  # ← THÊM
    "Apache Kafka": "Kafka",
    "ActiveMQ": "ActiveMQ",  # ← THÊM
    # Frontend Tools
    "Webpack": "Webpack",  # ← THÊM
    "Vite": "Vite",  # ← THÊM
    "Babel": "Babel",  # ← THÊM
    "ESLint": "ESLint",  # ← THÊM
    "Sass": "Sass",  # ← THÊM
    "Less": "Less",  # ← THÊM
    "Tailwind CSS": "Tailwind CSS",  # ← THÊM
    "Bootstrap": "Bootstrap",  # ← THÊM
    # Ngôn ngữ đánh dấu & CMS
    "HTML": "HTML",
    "CSS": "CSS",
    "WordPress": "WordPress",
    "Magento": "Magento",
    "Drupal": "Drupal",  # ← THÊM
    "Joomla": "Joomla",  # ← THÊM
    # Testing
    "Jest": "Jest",  # ← THÊM
    "Mocha": "Mocha",  # ← THÊM
    "JUnit": "JUnit",  # ← THÊM
    "Selenium": "Selenium",  # ← THÊM
    "Cypress": "Cypress",  # ← THÊM
    # Other
    "REST API": "REST API",  # ← THÊM
    "GraphQL": "GraphQL",  # ← THÊM
    "Microservices": "Microservices",  # ← THÊM
    "Serverless": "Serverless",  # ← THÊM
}

# Bản đồ phân loại SubCategory -> Category
SUBCATEGORY_TO_CATEGORY_MAP = {
    # Phát triển Phần mềm (Software Development)
    "Backend Developer": "Phát triển Phần mềm (Software Development)",
    "Back-end Engineer": "Phát triển Phần mềm (Software Development)",
    "Frontend Developer": "Phát triển Phần mềm (Software Development)",
    "Fullstack Developer": "Phát triển Phần mềm (Software Development)",
    "Mobile Developer": "Phát triển Phần mềm (Software Development)",
    "Software Engineer": "Phát triển Phần mềm (Software Development)",
    "AR/VR Developer": "Phát triển Phần mềm (Software Development)",
    "Blockchain Engineer": "Phát triển Phần mềm (Software Development)",
    "Embedded Engineer/Lập trình nhúng": "Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)",
    "Embedded Engineer": "Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)",
    "Embedded Firmware Engineer": "Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)",
    "Firmware Engineer": "Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)",
    "Firmware Developer": "Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)",
    "Kỹ sư lập trình nhúng": "Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)",
    "Embedded Linux Engineer": "Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)",
    "Embedded System Developer": "Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)",
    "Hardware Engineer": "Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)",
    "Kỹ sư phần cứng": "Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)",
    "Kỹ sư thiết kế phần cứng": "Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)",
    "ELV Engineer": "Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)",
    "Kỹ Sư Điện Nhẹ": "Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)",
    "Kỹ Sư Tự Động Hóa": "Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)",
    "PLC Programmer": "Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)",
    "SCADA Engineer": "Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)",
    "IT - Phần mềm": "Phát triển Phần mềm (Software Development)",
    "Lập trình viên": "Phát triển Phần mềm (Software Development)",
    "Software Developer": "Phát triển Phần mềm (Software Development)",
    "Software Engineer": "Phát triển Phần mềm (Software Development)",
    "Java Developer": "Phát triển Phần mềm (Software Development)",
    ".NET Developer": "Phát triển Phần mềm (Software Development)",
    "C# Developer": "Phát triển Phần mềm (Software Development)",
    "PHP Developer": "Phát triển Phần mềm (Software Development)",
    "Golang Developer": "Phát triển Phần mềm (Software Development)",
    "Python Developer": "Phát triển Phần mềm (Software Development)",
    "NodeJS Developer": "Phát triển Phần mềm (Software Development)",
    "SAP Developer": "Phát triển Phần mềm (Software Development)",
    "SAP ABAP Developer": "Phát triển Phần mềm (Software Development)",
    "SAP Consultant": "Phát triển Phần mềm (Software Development)",
    "SAP Engineer": "Phát triển Phần mềm (Software Development)",
    "ERP Engineer": "Phát triển Phần mềm (Software Development)",
    "ERP Developer": "Phát triển Phần mềm (Software Development)",
    "Odoo Developer": "Phát triển Phần mềm (Software Development)",
    "Salesforce Developer": "Phát triển Phần mềm (Software Development)",
    "Low-Code Developer": "Phát triển Phần mềm (Software Development)",
    "Platform Engineering": "Phát triển Phần mềm (Software Development)",
    "Software Tester (Automation & Manual)": "Phát triển Phần mềm (Software Development)",
    "Automation Tester": "Phát triển Phần mềm (Software Development)",
    "Manual Tester": "Phát triển Phần mềm (Software Development)",
    "QA Engineer": "Phát triển Phần mềm (Software Development)",
    "Process Quality Assurance (PQA)": "Phát triển Phần mềm (Software Development)",
    "Quản lý chất lượng (QA)": "Phát triển Phần mềm (Software Development)",
    # Quản lý Sản phẩm & Dự án (Product & Project Management)
    "Business Analyst (Phân tích nghiệp vụ)": "Quản lý Sản phẩm & Dự án (Product & Project Management)",
    "Product Owner/Product Manager": "Quản lý Sản phẩm & Dự án (Product & Project Management)",
    "Product Analyst/Research": "Quản lý Sản phẩm & Dự án (Product & Project Management)",
    "IT Project Manager": "Quản lý Sản phẩm & Dự án (Product & Project Management)",
    "Scrum Master": "Quản lý Sản phẩm & Dự án (Product & Project Management)",
    "Kỹ sư cầu nối BrSE": "Quản lý Sản phẩm & Dự án (Product & Project Management)",
    "IT Comtor": "Quản lý Sản phẩm & Dự án (Product & Project Management)",
    "Product Manager": "Quản lý Sản phẩm & Dự án (Product & Project Management)",
    "Product Owner": "Quản lý Sản phẩm & Dự án (Product & Project Management)",
    "Project Manager": "Quản lý Sản phẩm & Dự án (Product & Project Management)",
    "PMO": "Quản lý Sản phẩm & Dự án (Product & Project Management)",
    "Project Coordinator": "Quản lý Sản phẩm & Dự án (Product & Project Management)",
    "Business Analyst": "Quản lý Sản phẩm & Dự án (Product & Project Management)",
    "BA": "Quản lý Sản phẩm & Dự án (Product & Project Management)",
    "IT Business Analyst": "Quản lý Sản phẩm & Dự án (Product & Project Management)",
    "Phân tích nghiệp vụ": "Quản lý Sản phẩm & Dự án (Product & Project Management)",
    "Bridge Software Engineer (BrSE)": "Quản lý Sản phẩm & Dự án (Product & Project Management)",
    # Khoa học & Kỹ thuật Dữ liệu (Data Science & Engineering)
    "Data Analyst": "Khoa học & Kỹ thuật Dữ liệu (Data Science & Engineering)",
    "Data Engineer": "Khoa học & Kỹ thuật Dữ liệu (Data Science & Engineering)",
    "Data Scientist": "Khoa học & Kỹ thuật Dữ liệu (Data Science & Engineering)",
    "Business Intelligence": "Khoa học & Kỹ thuật Dữ liệu (Data Science & Engineering)",
    "AI Engineer": "Khoa học & Kỹ thuật Dữ liệu (Data Science & Engineering)",
    "AI Researcher": "Khoa học & Kỹ thuật Dữ liệu (Data Science & Engineering)",
    "Data Labeling (Gán nhãn dữ liệu)": "Khoa học & Kỹ thuật Dữ liệu (Data Science & Engineering)",
    "Phân tích dữ liệu": "Khoa học & Kỹ thuật Dữ liệu (Data Science & Engineering)",
    "Chuyên Gia Kỹ Thuật Dữ Liệu": "Khoa học & Kỹ thuật Dữ liệu (Data Science & Engineering)",
    "Chuyên Viên Khoa Học Dữ Liệu": "Khoa học & Kỹ thuật Dữ liệu (Data Science & Engineering)",
    "Chuyên Gia Khoa Học Dữ Liệu": "Khoa học & Kỹ thuật Dữ liệu (Data Science & Engineering)",
    "Chuyên Viên Kỹ Thuật Dữ Liệu": "Khoa học & Kỹ thuật Dữ liệu (Data Science & Engineering)",
    "Chuyên viên Phân tích Dữ liệu": "Khoa học & Kỹ thuật Dữ liệu (Data Science & Engineering)",
    "Machine Learning Engineer": "Khoa học & Kỹ thuật Dữ liệu (Data Science & Engineering)",
    "ML Engineer": "Khoa học & Kỹ thuật Dữ liệu (Data Science & Engineering)",
    "AI Expert": "Khoa học & Kỹ thuật Dữ liệu (Data Science & Engineering)",
    "AI Lead": "Khoa học & Kỹ thuật Dữ liệu (Data Science & Engineering)",
    "AI Prompt Engineer": "Khoa học & Kỹ thuật Dữ liệu (Data Science & Engineering)",
    "MLOps": "Khoa học & Kỹ thuật Dữ liệu (Data Science & Engineering)",
    "Data Architect": "Khoa học & Kỹ thuật Dữ liệu (Data Science & Engineering)",
    "Data Governance": "Khoa học & Kỹ thuật Dữ liệu (Data Science & Engineering)",
    "Power BI Analyst": "Khoa học & Kỹ thuật Dữ liệu (Data Science & Engineering)",
    # Vận hành & Hạ tầng IT (IT Operations & Infrastructure)
    "DevOps Engineer": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "System Engineer": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "System Administrator": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "Network Engineer": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "Cloud Engineer": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "Database Administrator (DBA)": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "IT Helpdesk/IT support": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "IT - Phần cứng và máy tính": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "Kỹ thuật IT": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "Tích hợp hệ thống": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "Điện toán đám mây (Cloud)": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "CloudOps Engineer": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "SysOps Engineer": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "Site Reliability Engineer (SRE)": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "Infrastructure Engineer": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "IT Infrastructure Manager": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "Application Management (AM)": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "Chuyên viên Quản trị ứng dụng": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "Application Operations": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "Vận hành ứng dụng": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "NOC Engineer": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "IT Staff": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "IT Executive": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "IT Support": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "IT Helpdesk": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    "Technical Support": "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
    # An ninh mạng (Cybersecurity)
    "An ninh mạng": "An ninh mạng (Cybersecurity)",
    "Chuyên viên Cyber Security": "An ninh mạng (Cybersecurity)",
    "Chuyên viên IT Security": "An ninh mạng (Cybersecurity)",
    "Bảo mật ứng dụng và phát triển": "An ninh mạng (Cybersecurity)",
    "Chiến lược và phân tích bảo mật": "An ninh mạng (Cybersecurity)",
    "Kiểm thử và đánh giá bảo mật": "An ninh mạng (Cybersecurity)",
    "Mã hóa và bảo mật dữ liệu": "An ninh mạng (Cybersecurity)",
    "Phòng chống lừa đảo và an ninh mạng": "An ninh mạng (Cybersecurity)",
    "Quản trị và vận hành bảo mật": "An ninh mạng (Cybersecurity)",
    "Tuân thủ và kiểm toán bảo mật": "An ninh mạng (Cybersecurity)",
    "DevSecOps": "An ninh mạng (Cybersecurity)",
    "DevSecOps Engineer": "An ninh mạng (Cybersecurity)",
    "Information Security": "An ninh mạng (Cybersecurity)",
    "IT Security": "An ninh mạng (Cybersecurity)",
    "Pentester": "An ninh mạng (Cybersecurity)",
    "Pentest Engineer": "An ninh mạng (Cybersecurity)",
    "Security Engineer": "An ninh mạng (Cybersecurity)",
    "Security Architect": "An ninh mạng (Cybersecurity)",
    "SOC Engineer": "An ninh mạng (Cybersecurity)",
    "Security Operations": "An ninh mạng (Cybersecurity)",
    "Chuyên viên An ninh thông tin": "An ninh mạng (Cybersecurity)",
    "Chuyên viên Bảo mật": "An ninh mạng (Cybersecurity)",
    "Kỹ sư An Toàn Thông Tin": "An ninh mạng (Cybersecurity)",
    "Blue Team Engineer": "An ninh mạng (Cybersecurity)",
    "Security Awareness Coordinator": "An ninh mạng (Cybersecurity)",
    "Penetration Testing Engineer": "An ninh mạng (Cybersecurity)",
    # Thiết kế & Trải nghiệm người dùng (Design & User Experience)
    "UI/UX Design": "Thiết kế & Trải nghiệm người dùng (Design & User Experience)",
    "Thiết kế đồ họa (Graphic Design)": "Thiết kế & Trải nghiệm người dùng (Design & User Experience)",
    "3D Modeler": "Thiết kế & Trải nghiệm người dùng (Design & User Experience)",
    "Animation Design": "Thiết kế & Trải nghiệm người dùng (Design & User Experience)",
    "Concept Artist": "Thiết kế & Trải nghiệm người dùng (Design & User Experience)",
    "Digital Front-end Designer": "Thiết kế & Trải nghiệm người dùng (Design & User Experience)",
    "Illustration": "Thiết kế & Trải nghiệm người dùng (Design & User Experience)",
    "Interaction Designer": "Thiết kế & Trải nghiệm người dùng (Design & User Experience)",
    "UI Designer": "Thiết kế & Trải nghiệm người dùng (Design & User Experience)",
    "UX Designer": "Thiết kế & Trải nghiệm người dùng (Design & User Experience)",
    "UX Writer": "Thiết kế & Trải nghiệm người dùng (Design & User Experience)",
    "UX Content Writer": "Thiết kế & Trải nghiệm người dùng (Design & User Experience)",
    "Product Designer": "Thiết kế & Trải nghiệm người dùng (Design & User Experience)",
    "Senior Designer": "Thiết kế & Trải nghiệm người dùng (Design & User Experience)",
    "Graphic Designer": "Thiết kế & Trải nghiệm người dùng (Design & User Experience)",
    "Motion Designer": "Thiết kế & Trải nghiệm người dùng (Design & User Experience)",
    # Phát triển Game (Game Development)
    "Game Developer": "Phát triển Game (Game Development)",
    "Game Design": "Phát triển Game (Game Development)",
    "Game Tester": "Phát triển Game (Game Development)",
    "Vị trí Game Development khác": "Phát triển Game (Game Development)",
    # Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)
    "Kỹ sư phần cứng": "Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)",
    "Kỹ sư robot": "Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)",
    "Kỹ sư lập trình PLC/SCADA": "Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)",
    "Kỹ sư IoT (IoT Engineer)": "Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)",
    "Kỹ sư điện tử viễn thông": "Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)",
    "Sửa chữa/Bảo trì điện tử/viễn thông": "Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)",
    "Kỹ sư lập trình máy": "Phần cứng & Hệ thống nhúng (Hardware & Embedded Systems)",
    # Kiến trúc & Lãnh đạo Kỹ thuật (Architecture & Technical Leadership)
    "Software Architect": "Kiến trúc & Lãnh đạo Kỹ thuật (Architecture & Technical Leadership)",
    "Solution Architect": "Kiến trúc & Lãnh đạo Kỹ thuật (Architecture & Technical Leadership)",
    "System Architect": "Kiến trúc & Lãnh đạo Kỹ thuật (Architecture & Technical Leadership)",
    "Technical Leader": "Kiến trúc & Lãnh đạo Kỹ thuật (Architecture & Technical Leadership)",
    "Technical Manager": "Kiến trúc & Lãnh đạo Kỹ thuật (Architecture & Technical Leadership)",
    "Head of Engineering": "Kiến trúc & Lãnh đạo Kỹ thuật (Architecture & Technical Leadership)",
    "Chief Technology Officer (CTO)": "Kiến trúc & Lãnh đạo Kỹ thuật (Architecture & Technical Leadership)",
    "Chief Information Officer (CIO)": "Kiến trúc & Lãnh đạo Kỹ thuật (Architecture & Technical Leadership)",
    "Enterprise Architect": "Kiến trúc & Lãnh đạo Kỹ thuật (Architecture & Technical Leadership)",
    "Data Architect": "Kiến trúc & Lãnh đạo Kỹ thuật (Architecture & Technical Leadership)",
    "Technical Lead": "Kiến trúc & Lãnh đạo Kỹ thuật (Architecture & Technical Leadership)",
    "Tech Lead": "Kiến trúc & Lãnh đạo Kỹ thuật (Architecture & Technical Leadership)",
    "IT Manager": "Kiến trúc & Lãnh đạo Kỹ thuật (Architecture & Technical Leadership)",
    "IT Director": "Kiến trúc & Lãnh đạo Kỹ thuật (Architecture & Technical Leadership)",
    "Head of IT": "Kiến trúc & Lãnh đạo Kỹ thuật (Architecture & Technical Leadership)",
    "Head of Data": "Kiến trúc & Lãnh đạo Kỹ thuật (Architecture & Technical Leadership)",
    "Head of Engineering": "Kiến trúc & Lãnh đạo Kỹ thuật (Architecture & Technical Leadership)",
    "Giám Đốc Công Nghệ (CTO)": "Kiến trúc & Lãnh đạo Kỹ thuật (Architecture & Technical Leadership)",
    "Giám Đốc Công Nghệ Thông Tin": "Kiến trúc & Lãnh đạo Kỹ thuật (Architecture & Technical Leadership)",
    # Tư vấn & Kinh doanh IT (IT Consulting & Sales)
    "IT Consultant": "Tư vấn & Kinh doanh IT (IT Consulting & Sales)",
    "Tư vấn CNTT/IT consultant": "Tư vấn & Kinh doanh IT (IT Consulting & Sales)",
    "Bán hàng kỹ thuật IT": "Tư vấn & Kinh doanh IT (IT Consulting & Sales)",
    "Kinh doanh Domain/Hosting/Server": "Tư vấn & Kinh doanh IT (IT Consulting & Sales)",
    "Kinh doanh phần mềm": "Tư vấn & Kinh doanh IT (IT Consulting & Sales)",
    "Sales IT Phần mềm khác": "Tư vấn & Kinh doanh IT (IT Consulting & Sales)",
    # Các ngành nghề liên quan (gộp lại thành một category duy nhất)
    # Chỉ giữ những ngành có liên quan đến IT/CNTT
    "Giáo viên Tin học": "Ngành nghề liên quan",
    "Giáo viên STEAM/STEM": "Ngành nghề liên quan",
    # Các ngành nghề không liên quan IT -> chuyển về "Khác"
    "Chăm sóc khách hàng": "Khác",
    "Call Center/Trực tổng đài": "Khác",
    "Direct Sales": "Khác",
    "Online Sales": "Khác",
    "Telesales": "Khác",
    "B2B": "Khác",
    "B2C": "Khác",
    "B2G": "Khác",
    "Sales Manager/Trưởng phòng kinh doanh": "Khác",
    "Digital Marketing": "Khác",
    "Content Marketing": "Khác",
    "Content Creator": "Khác",
    "Social Media": "Khác",
    "Product Marketing": "Khác",
    "Marketing / Quảng cáo": "Khác",
    "Marketing Manager": "Khác",
    "Nhân sự": "Khác",
    "Tuyển dụng": "Khác",
    "Đối tác nhân sự (HRBP)": "Khác",
    "Biên phiên dịch tiếng Anh": "Khác",
    "Biên phiên dịch tiếng Nhật": "Khác",
    "Giáo dục / Đào tạo": "Khác",
    "Thương mại điện tử": "Khác",
    "Vận hành sàn thương mại điện tử": "Khác",
}

# ============================================================================
# PHÂN TÍCH TITLE ĐỂ LẤY CATEGORY/SUBCATEGORY (CHO CAREERVIET)
# ============================================================================


def extract_category_from_title(title):
    """
    Phân tích Title để tìm Category và SubCategory dựa trên các từ khóa từ CareerViet.
    Trả về tuple (category, subcategory)
    """
    if not title:
        return ("Khác", "N/A")

    title_lower = title.lower()

    # Tạo reverse mapping: từ khóa -> (subcategory, category)
    # Sắp xếp theo độ dài (dài trước) để match chính xác hơn
    keyword_patterns = []

    for subcat, category in SUBCATEGORY_TO_CATEGORY_MAP.items():
        keywords = []
        subcat_lower = subcat.lower()

        # Thêm subcategory chính (toàn bộ hoặc một phần)
        keywords.append(subcat_lower)

        # Tách subcategory thành các từ riêng lẻ
        subcat_words = (
            subcat_lower.replace("/", " ").replace("(", " ").replace(")", " ").split()
        )
        for word in subcat_words:
            if len(word) > 3:  # Bỏ qua từ ngắn
                keywords.append(word)

        # Thêm các từ khóa phổ biến từ subcategory
        if (
            "backend" in subcat_lower
            or "back-end" in subcat_lower
            or "back end" in subcat_lower
        ):
            keywords.extend(
                [
                    "backend",
                    "back-end",
                    "back end",
                    "server",
                    "api developer",
                    "api engineer",
                ]
            )
        elif (
            "frontend" in subcat_lower
            or "front-end" in subcat_lower
            or "front end" in subcat_lower
        ):
            keywords.extend(
                [
                    "frontend",
                    "front-end",
                    "front end",
                    "ui developer",
                    "web developer",
                    "react",
                    "vue",
                    "angular",
                ]
            )
        elif (
            "fullstack" in subcat_lower
            or "full stack" in subcat_lower
            or "full-stack" in subcat_lower
        ):
            keywords.extend(
                ["fullstack", "full stack", "full-stack", "full stack developer"]
            )
        elif "mobile" in subcat_lower:
            keywords.extend(
                [
                    "mobile",
                    "ios",
                    "android",
                    "react native",
                    "flutter",
                    "mobile developer",
                    "mobile app",
                ]
            )
        elif "devops" in subcat_lower or "devsecops" in subcat_lower:
            keywords.extend(
                [
                    "devops",
                    "dev ops",
                    "devsecops",
                    "dev secops",
                    "ci/cd",
                    "kubernetes",
                    "docker",
                    "cloudops",
                    "sysops",
                    "sre",
                ]
            )
        elif "data" in subcat_lower:
            keywords.extend(
                [
                    "data analyst",
                    "data engineer",
                    "data scientist",
                    "data architect",
                    "bi",
                    "business intelligence",
                    "bi analyst",
                    "power bi",
                    "data governance",
                    "data management",
                    "data labeling",
                    "mlops",
                ]
            )
        elif (
            "ai" in subcat_lower
            or "machine learning" in subcat_lower
            or "ml" in subcat_lower
        ):
            keywords.extend(
                [
                    "ai engineer",
                    "ai expert",
                    "ai lead",
                    "ai developer",
                    "ai/",
                    "ai ",
                    "machine learning",
                    "ml engineer",
                    "mlops",
                    "ai prompt engineer",
                    "computer vision",
                    "nlp",
                    "llm",
                    "genai",
                ]
            )
        elif (
            "qa" in subcat_lower
            or "tester" in subcat_lower
            or "testing" in subcat_lower
            or "qc" in subcat_lower
        ):
            keywords.extend(
                [
                    "qa",
                    "qc",
                    "tester",
                    "testing",
                    "test engineer",
                    "test lead",
                    "qa engineer",
                    "quality assurance",
                    "kiểm thử",
                    "quality control",
                ]
            )
        elif (
            "design" in subcat_lower or "ui/ux" in subcat_lower or "ux" in subcat_lower
        ):
            keywords.extend(
                [
                    "ui/ux",
                    "ui ux",
                    "ui designer",
                    "ux designer",
                    "designer",
                    "design",
                    "product designer",
                    "graphic designer",
                    "motion designer",
                    "ux writer",
                ]
            )
        elif (
            "security" in subcat_lower
            or "bảo mật" in subcat_lower
            or "an ninh" in subcat_lower
            or "pentest" in subcat_lower
            or "cyber" in subcat_lower
            or "soc" in subcat_lower
        ):
            keywords.extend(
                [
                    "security",
                    "cyber security",
                    "cybersecurity",
                    "bảo mật",
                    "an ninh",
                    "pentest",
                    "pentester",
                    "penetration",
                    "it security",
                    "information security",
                    "soc",
                    "security operations",
                    "blue team",
                    "security engineer",
                    "security architect",
                    "devsecops",
                    "security monitoring",
                ]
            )
        elif (
            "project manager" in subcat_lower
            or "pm" in subcat_lower
            or "pm=" in subcat_lower
        ):
            keywords.extend(
                [
                    "project manager",
                    "pm",
                    "pmo",
                    "project coordinator",
                    "quản lý dự án",
                    "quan ly du an",
                ]
            )
        elif "business analyst" in subcat_lower or "ba" in subcat_lower:
            keywords.extend(
                [
                    "business analyst",
                    "ba",
                    "it business analyst",
                    "phân tích nghiệp vụ",
                    "phan tich nghiep vu",
                    "business analysis",
                ]
            )
        elif "product owner" in subcat_lower or "product manager" in subcat_lower:
            keywords.extend(["product owner", "product manager", "po", "pm"])
        elif "scrum" in subcat_lower:
            keywords.extend(["scrum master", "scrum", "agile"])
        elif "architect" in subcat_lower:
            keywords.extend(
                [
                    "solution architect",
                    "system architect",
                    "data architect",
                    "enterprise architect",
                    "security architect",
                    "software architect",
                    "architect",
                ]
            )
        elif (
            "embedded" in subcat_lower
            or "firmware" in subcat_lower
            or "nhúng" in subcat_lower
        ):
            keywords.extend(
                [
                    "embedded",
                    "firmware",
                    "nhúng",
                    "embedded engineer",
                    "firmware engineer",
                    "embedded system",
                ]
            )
        elif "network" in subcat_lower or "mạng" in subcat_lower:
            keywords.extend(
                [
                    "network engineer",
                    "network administrator",
                    "network",
                    "mạng",
                    "ky su mang",
                ]
            )
        elif (
            "database" in subcat_lower
            or "dba" in subcat_lower
            or "cơ sở dữ liệu" in subcat_lower
        ):
            keywords.extend(
                [
                    "database administrator",
                    "dba",
                    "database engineer",
                    "cơ sở dữ liệu",
                    "quan tri co so du lieu",
                ]
            )
        elif (
            "helpdesk" in subcat_lower
            or "it support" in subcat_lower
            or "technical support" in subcat_lower
        ):
            keywords.extend(
                [
                    "helpdesk",
                    "it helpdesk",
                    "it support",
                    "technical support",
                    "it staff",
                    "it executive",
                    "noc",
                ]
            )
        elif "erp" in subcat_lower or "sap" in subcat_lower:
            keywords.extend(
                [
                    "erp",
                    "sap",
                    "sap abap",
                    "sap consultant",
                    "erp engineer",
                    "erp developer",
                    "odoo",
                ]
            )
        elif "java" in subcat_lower and "developer" in subcat_lower:
            keywords.extend(["java developer", "java engineer", "lập trình java"])
        elif ".net" in subcat_lower or "c#" in subcat_lower:
            keywords.extend([".net developer", ".net", "c# developer", "asp.net"])
        elif "python" in subcat_lower:
            keywords.extend(["python developer", "python engineer"])
        elif "golang" in subcat_lower or "go developer" in subcat_lower:
            keywords.extend(["golang", "go developer", "go engineer"])
        elif "php" in subcat_lower:
            keywords.extend(["php developer", "php engineer"])
        elif (
            "nodejs" in subcat_lower
            or "node.js" in subcat_lower
            or "node js" in subcat_lower
        ):
            keywords.extend(["nodejs", "node.js", "node js", "nodejs developer"])
        elif "flutter" in subcat_lower:
            keywords.extend(["flutter", "flutter developer"])
        elif "react" in subcat_lower:
            keywords.extend(["react", "reactjs", "react.js", "react developer"])
        elif "angular" in subcat_lower:
            keywords.extend(["angular", "angularjs", "angular developer"])

        for keyword in keywords:
            if keyword and len(keyword) > 2:
                keyword_patterns.append((keyword, subcat, category))

    # Sắp xếp theo độ dài keyword (dài trước) để match chính xác hơn
    keyword_patterns.sort(key=lambda x: len(x[0]), reverse=True)

    # Tìm match - ưu tiên match dài nhất
    for keyword, subcat, category in keyword_patterns:
        # Kiểm tra keyword có trong title (word boundary)
        if keyword in title_lower:
            # Kiểm tra thêm để tránh false positive (vd: "data" trong "database")
            if len(keyword) > 5 or keyword in [
                "qa",
                "ba",
                "pm",
                "ui",
                "ux",
                "ai",
                "ml",
                "bi",
                "dba",
                "sre",
                "soc",
            ]:
                # Cho phép match ngắn nếu là từ viết tắt hoặc keyword đặc biệt
                return (category, subcat)
            else:
                # Với keyword dài, kiểm tra word boundary
                pattern = r"\b" + re.escape(keyword) + r"\b"
                if re.search(pattern, title_lower):
                    return (category, subcat)

    # Fallback: tìm các từ khóa chung (ít chính xác hơn)
    if any(
        kw in title_lower
        for kw in ["developer", "lập trình", "programmer", "coder", "nhân viên coder"]
    ):
        return ("Phát triển Phần mềm (Software Development)", "Software Engineer")
    elif any(
        kw in title_lower
        for kw in ["tester", "qa", "testing", "kiểm thử", "qc", "quality"]
    ):
        return (
            "Phát triển Phần mềm (Software Development)",
            "Software Tester (Automation & Manual)",
        )
    elif any(kw in title_lower for kw in ["designer", "thiết kế", "design"]):
        return (
            "Thiết kế & Trải nghiệm người dùng (Design & User Experience)",
            "UI/UX Design",
        )
    elif any(
        kw in title_lower
        for kw in [
            "it",
            "công nghệ thông tin",
            "cntt",
            "chuyên viên it",
            "nhân viên it",
        ]
    ):
        # IT generic - phân loại thêm dựa trên context
        if any(
            kw in title_lower for kw in ["helpdesk", "support", "staff", "executive"]
        ):
            return (
                "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
                "IT Helpdesk",
            )
        elif any(
            kw in title_lower
            for kw in ["manager", "director", "head", "giám đốc", "trưởng"]
        ):
            return (
                "Kiến trúc & Lãnh đạo Kỹ thuật (Architecture & Technical Leadership)",
                "IT Manager",
            )
        else:
            return (
                "Vận hành & Hạ tầng IT (IT Operations & Infrastructure)",
                "IT Staff",
            )

    return ("Khác", "N/A")


def extract_category_from_title_and_tags_vietnamworks(title, tags):
    """
    Phân tích Title và Tags để tìm Category và SubCategory cho VietnamWorks.
    Ưu tiên Title trước, nếu không rõ thì bổ sung bằng Tags.
    Trả về tuple (category, subcategory)
    """
    if not title:
        return ("Khác", "N/A")

    title_lower = title.lower()
    tags_lower = tags.lower() if tags else ""

    # Bước 1: Thử phân tích từ Title (ưu tiên)
    category, subcategory = extract_category_from_title(title)

    # Nếu đã match được từ Title, trả về kết quả
    if category != "Khác" and subcategory != "N/A":
        return (category, subcategory)

    # Bước 2: Nếu Title không match được, phân tích từ Tags
    if tags and tags_lower:
        # Tạo mapping từ Tags -> SubCategory
        # Một số Tags có thể map trực tiếp
        tags_list = [tag.strip().lower() for tag in tags.split(",")]

        # Mapping các Tags phổ biến của VietnamWorks sang SubCategory
        tag_to_subcategory = {
            # Backend
            "back-end programming": "Backend Developer",
            "backend": "Backend Developer",
            "api development": "Backend Developer",
            # Frontend
            "front end": "Frontend Developer",
            "frontend": "Frontend Developer",
            "lập trình frontend": "Frontend Developer",
            # Fullstack
            "full stack development": "Fullstack Developer",
            "fullstack": "Fullstack Developer",
            # Mobile
            "mobile apps": "Mobile Developer",
            "mobile": "Mobile Developer",
            # Data
            "data engineer": "Data Engineer",
            "data analyst": "Data Analyst",
            "data scientist": "Data Scientist",
            "data analytics": "Data Analyst",
            "business intelligence": "Business Intelligence",
            "big data": "Data Engineer",
            "data architecture": "Data Architect",
            # AI/ML
            "ai": "AI Engineer",
            "machine learning": "Machine Learning Engineer",
            "ml engineer": "Machine Learning Engineer",
            "computer vision": "AI Engineer",
            "nlp": "AI Engineer",
            # DevOps
            "devops": "DevOps Engineer",
            "devsecops": "DevSecOps Engineer",
            "ci/cd methodologies": "DevOps Engineer",
            "kubernetes": "DevOps Engineer",
            "docker": "DevOps Engineer",
            "sre": "Site Reliability Engineer (SRE)",
            "mlops": "MLOps",
            # Security
            "information security": "Security Engineer",
            "it security": "IT Security",
            "cyber security": "Security Engineer",
            "an toàn thông tin": "Security Engineer",
            "an ninh bảo mật": "Security Engineer",
            "penetration testing": "Pentest Engineer",
            # QA/Testing
            "automation testing": "Automation Tester",
            "software testing": "Software Tester (Automation & Manual)",
            "kiểm thử": "Software Tester (Automation & Manual)",
            "quality control": "QA Engineer",
            "test automation tools": "Automation Tester",
            # Business Analyst
            "business analysis": "Business Analyst",
            "business analyst": "Business Analyst",
            "it business analyst": "IT Business Analyst",
            "phân tích nghiệp vụ": "Business Analyst",
            # Project Manager
            "project management": "Project Manager",
            "quản lý dự án": "IT Project Manager",
            "pmo": "PMO",
            # Product
            "product management": "Product Manager",
            "product owner": "Product Owner",
            "scrum master": "Scrum Master",
            "agile": "Scrum Master",
            # Network
            "network": "Network Engineer",
            "network protocols": "Network Engineer",
            "quản trị mạng": "Network Engineer",
            # System Admin
            "quản trị hệ thống": "System Administrator",
            "system administration": "System Administrator",
            "it support": "IT Support",
            "it helpdesk": "IT Helpdesk",
            # Database
            "database software": "Database Administrator (DBA)",
            "database technology": "Database Administrator (DBA)",
            "dba": "Database Administrator (DBA)",
            "quản trị cơ sở dữ liệu": "Database Administrator (DBA)",
            # SAP/ERP
            "sap": "SAP Consultant",
            "sap s/4hana": "SAP Consultant",
            "erp": "ERP Engineer",
            "manage erp software": "ERP Engineer",
            # Java
            "java": "Java Developer",
            "java developer": "Java Developer",
            "spring framework": "Java Developer",
            "spring boot": "Java Developer",
            # .NET
            ".net": ".NET Developer",
            "asp.net": ".NET Developer",
            "c#": ".NET Developer",
            # Python
            "python": "Python Developer",
            "python programming": "Python Developer",
            # NodeJS
            "nodejs": "NodeJS Developer",
            "node.js": "NodeJS Developer",
            # PHP
            "php": "PHP Developer",
            # React
            "react": "Frontend Developer",
            "reactjs": "Frontend Developer",
            # Vue
            "vue.js": "Frontend Developer",
            "vuejs": "Frontend Developer",
            # Angular
            "angular": "Frontend Developer",
            "angularjs": "Frontend Developer",
            # Architect
            "solution architect": "Solution Architect",
            "system architect": "System Architect",
            "enterprise architect": "Enterprise Architect",
            "kiến trúc hệ thống": "Software Architect",
        }

        # Tìm tag nào match với mapping
        for tag in tags_list:
            # Kiểm tra exact match
            if tag in tag_to_subcategory:
                subcat = tag_to_subcategory[tag]
                category = SUBCATEGORY_TO_CATEGORY_MAP.get(subcat, "Khác")
                return (category, subcat)

            # Kiểm tra partial match (tag chứa keyword)
            for keyword, subcat in tag_to_subcategory.items():
                if keyword in tag or tag in keyword:
                    category = SUBCATEGORY_TO_CATEGORY_MAP.get(subcat, "Khác")
                    return (category, subcat)

    # Bước 3: Fallback - dùng lại logic từ Title nếu Tags không giúp được gì
    return extract_category_from_title(title)


# ============================================================================
# CÁC HÀM TIỆN ÍCH
# ============================================================================


def extract_languages_from_title(title, tech_map):
    """
    Trích xuất và chuẩn hóa danh sách các công nghệ từ một chuỗi tiêu đề.
    Ưu tiên match các công nghệ có tên dài hơn để tránh match substring (vd: "Spring Boot" thay vì "Spring").
    """
    if not title:
        return []

    # Sắp xếp các entries theo độ dài search_term (dài trước) để ưu tiên match chính xác hơn
    sorted_entries = sorted(tech_map.items(), key=lambda x: len(x[0]), reverse=True)

    found_languages = set()
    matched_ranges = []  # Lưu các vị trí đã match để tránh overlap

    for search_term, canonical_name in sorted_entries:
        pattern = r"\b" + re.escape(search_term) + r"\b"
        matches = re.finditer(pattern, title, re.IGNORECASE)

        for match in matches:
            start, end = match.span()

            # Kiểm tra xem match này có overlap với các match trước không
            overlaps = False
            for prev_start, prev_end in matched_ranges:
                # Nếu match mới overlap hoặc nằm trong match cũ, bỏ qua
                if not (end <= prev_start or start >= prev_end):
                    overlaps = True
                    break

            if not overlaps:
            found_languages.add(canonical_name)
                matched_ranges.append((start, end))

    # Xử lý các trường hợp đặc biệt: loại bỏ canonical_name là substring của canonical_name khác
    # Chỉ áp dụng khi cả 2 đều được tìm thấy từ cùng một vùng text (overlap)
    # Ví dụ: nếu có "Spring Boot" thì loại bỏ "Spring" (chỉ khi chúng overlap)

    # Tạo mapping từ canonical_name -> các search_term đã match
    canonical_to_matches = {}
    for search_term, canonical_name in sorted_entries:
        if canonical_name in found_languages:
            if canonical_name not in canonical_to_matches:
                canonical_to_matches[canonical_name] = []
            canonical_to_matches[canonical_name].append(search_term)

    # Loại bỏ các canonical_name là substring của canonical_name khác
    # Chỉ khi canonical_name ngắn hơn là substring của canonical_name dài hơn
    final_languages = set()
    sorted_canonicals = sorted(found_languages, key=len, reverse=True)

    for lang in sorted_canonicals:
        should_keep = True
        # Chỉ so sánh với các canonical dài hơn
        for longer_lang in sorted_canonicals:
            if len(longer_lang) > len(lang) and lang in longer_lang:
                # Kiểm tra xem lang có phải là từ độc lập trong longer_lang không
                # Ví dụ: "Spring" trong "Spring Boot" -> loại bỏ "Spring"
                if re.search(
                    r"\b" + re.escape(lang) + r"\b", longer_lang, re.IGNORECASE
                ):
                    should_keep = False
                    break
        if should_keep:
            final_languages.add(lang)

    return sorted(list(final_languages))


def create_category_lookup_map_from_csv(csv_path, logger_func=print):
    """
    Đọc file CSV và tạo một bản đồ tra cứu (dictionary) từ SubCategory sang Category.
    """
    if not os.path.exists(csv_path):
        logger_func(f"LỖI: Không tìm thấy file mapping '{csv_path}'.")
        return None

    logger_func(f"Đang đọc file mapping từ '{csv_path}'...")
    try:
        df = pd.read_csv(csv_path)
        category_map = pd.Series(df.Category.values, index=df.SubCategory).to_dict()
        logger_func(f"Đã tạo bản đồ tra cứu với {len(category_map)} mục.")
        return category_map
    except Exception as e:
        logger_func(f"LỖI khi đọc CSV: {e}")
        return None


def scrape_job_categories_from_topcv(url, logger_func=print):
    """
    Cào dữ liệu danh mục nghề cha và con từ một URL của TopCV.
    Trả về list các dict với 'Category' và 'SubCategory'.
    """
    logger_func(f"Đang gửi yêu cầu đến: {url}")

    all_categories_data = []
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        parent_category_blocks = soup.find_all(
            "div", class_="filter-category_lists-item"
        )

        if not parent_category_blocks:
            logger_func("Không tìm thấy khối danh mục nào.")
            return []

        logger_func(
            f"Tìm thấy {len(parent_category_blocks)} danh mục cha. Bắt đầu trích xuất..."
        )

        for block in parent_category_blocks:
            parent_name_tag = block.find("span", class_="name")
            parent_name = (
                parent_name_tag.get_text(strip=True)
                if parent_name_tag
                else "Không xác định"
            )

            children_container = block.find("div", class_="category-children")
            if children_container:
                child_items = children_container.find_all(
                    "div", class_="category-children_item"
                )

                if not child_items:
                    all_categories_data.append(
                        {"Category": parent_name, "SubCategory": parent_name}
                    )
                else:
                    for item in child_items:
                        child_name_tag = item.find("span")
                        child_name = (
                            child_name_tag.get_text(strip=True)
                            if child_name_tag
                            else "Không xác định"
                        )
                        all_categories_data.append(
                            {"Category": parent_name, "SubCategory": child_name}
                        )

        return all_categories_data

    except requests.exceptions.RequestException as e:
        logger_func(f"LỖI khi gửi yêu cầu đến URL: {e}")
        return []
    except Exception as e:
        logger_func(f"Đã có lỗi không xác định xảy ra: {e}")
        return []


def get_unique_subcategories_from_csv(csv_file_path, logger_func=print):
    """
    Đọc file CSV và trả về một danh sách các giá trị duy nhất từ cột 'SubCategory'.
    """
    if not os.path.exists(csv_file_path):
        logger_func(f"LỖI: Không tìm thấy file '{csv_file_path}'.")
        return None

    try:
        logger_func(f"Đang đọc dữ liệu từ file '{csv_file_path}'...")
        df = pd.read_csv(csv_file_path)

        if "SubCategory" not in df.columns:
            logger_func("LỖI: File CSV không có cột 'SubCategory'.")
            return None

        unique_subcategories = df["SubCategory"].unique()
        sorted_subcategories = sorted(list(unique_subcategories))
        return sorted_subcategories

    except Exception as e:
        logger_func(f"Đã có lỗi xảy ra khi xử lý file: {e}")
        return None


def extract_unique_subcategories_from_db(db_path, logger_func=print):
    """
    Đọc tất cả các giá trị trong cột 'SubCategory' từ database,
    tách chúng ra và trả về một danh sách các tag độc nhất đã được sắp xếp.
    """
    if not os.path.exists(db_path):
        logger_func(f"LỖI: Không tìm thấy file database tại '{db_path}'.")
        return None

    conn = None
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        logger_func(f"Đã kết nối tới database '{db_path}'.")

        cursor.execute("SELECT SubCategory FROM jobs")
        all_rows = cursor.fetchall()

        if not all_rows:
            logger_func("Không có dữ liệu trong cột 'SubCategory' để xử lý.")
            return []

        logger_func(f"Đang xử lý {len(all_rows)} dòng dữ liệu...")

        unique_tags = set()
        for row in all_rows:
            subcategory_string = row[0]
            if subcategory_string and subcategory_string != "N/A":
                tags = subcategory_string.split(",")
                for tag in tags:
                    cleaned_tag = tag.strip()
                    if cleaned_tag:
                        unique_tags.add(cleaned_tag)

        sorted_unique_tags = sorted(list(unique_tags))
        return sorted_unique_tags

    except Exception as e:
        logger_func(f"Đã có lỗi xảy ra: {e}")
        return None
    finally:
        if conn:
            conn.close()


def list_tables(db_file):
    """
    Trả về một danh sách các tên bảng có trong file cơ sở dữ liệu SQLite.
    """
    tables = []
    try:
        conn = sqlite3.connect(db_file)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [table[0] for table in cursor.fetchall()]
    except sqlite3.Error as e:
        print(f"Lỗi SQLite khi liệt kê bảng: {e}", file=sys.stderr)
    finally:
        if "conn" in locals() and conn:
            conn.close()
    return tables


def convert_table_to_csv(db_file, table_name, output_folder=".", logger_func=print):
    """
    Chuyển đổi một bảng từ tệp cơ sở dữ liệu SQLite sang tệp CSV.
    """
    csv_file = os.path.join(output_folder, f"{table_name}.csv")

    try:
        conn = sqlite3.connect(db_file)
        cursor = conn.cursor()

        cursor.execute(f"SELECT * FROM {table_name}")
        rows = cursor.fetchall()
        headers = [description[0] for description in cursor.description]

        with open(csv_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows(rows)

        logger_func(f"  - Đã chuyển đổi thành công bảng '{table_name}' -> '{csv_file}'")

    except sqlite3.Error as e:
        logger_func(f"Lỗi SQLite khi chuyển đổi bảng '{table_name}': {e}")
    except IOError as e:
        logger_func(f"Lỗi I/O khi ghi file '{csv_file}': {e}")
    finally:
        if "conn" in locals() and conn:
            conn.close()


# ============================================================================
# CÁC BƯỚC PREPROCESSING CHÍNH
# ============================================================================


def step_1_enrich_data(source_db_path, target_db_path, logger_func=print):
    """
    Bước 1: Enrich data - Trích xuất ProgrammingLanguages từ Title.
    Input: DB có cột Tags
    Output: DB có thêm cột ProgrammingLanguages
    """
    if not os.path.exists(source_db_path):
        logger_func(f"LỖI: Không tìm thấy file database nguồn tại '{source_db_path}'.")
        return False

    if os.path.exists(target_db_path):
        os.remove(target_db_path)
        logger_func(f"Đã xóa file database đích cũ: '{target_db_path}'")

    source_conn = None
    target_conn = None
    try:
        source_conn = sqlite3.connect(source_db_path)
        source_conn.row_factory = sqlite3.Row
        source_cursor = source_conn.cursor()

        target_conn = sqlite3.connect(target_db_path)
        target_cursor = target_conn.cursor()

        logger_func(f"[Bước 1] Đang tạo database enriched tại '{target_db_path}'...")
        target_cursor.execute("""
            CREATE TABLE jobs (
                JobID TEXT PRIMARY KEY, Title TEXT, Company TEXT, Salary TEXT,
                Location TEXT, Experience TEXT, PostDate TEXT, Tags TEXT,
                ProgrammingLanguages TEXT,
                Link TEXT, ScrapeDate TEXT, Source TEXT
            )
        """)

        source_cursor.execute("SELECT * FROM jobs")
        all_jobs = source_cursor.fetchall()

        if not all_jobs:
            logger_func("Database nguồn không có dữ liệu để xử lý.")
            return False

        logger_func(
            f"[Bước 1] Đọc được {len(all_jobs)} công việc. Đang trích xuất ProgrammingLanguages..."
        )

        for job in all_jobs:
            job_data = dict(job)
            languages = extract_languages_from_title(
                job_data.get("Title"), TECHNOLOGY_MAP
            )
            languages_string = ", ".join(sorted(languages)) if languages else None
            job_data["ProgrammingLanguages"] = languages_string

            data_to_insert = (
                job_data.get("JobID"),
                job_data.get("Title"),
                job_data.get("Company"),
                job_data.get("Salary"),
                job_data.get("Location"),
                job_data.get("Experience"),
                job_data.get("PostDate"),
                job_data.get("Tags"),
                job_data.get("ProgrammingLanguages"),
                job_data.get("Link"),
                job_data.get("ScrapeDate"),
                job_data.get("Source"),
            )

            target_cursor.execute(
                """
                INSERT INTO jobs (
                    JobID, Title, Company, Salary, Location, Experience, PostDate, 
                    Tags, ProgrammingLanguages, Link, ScrapeDate, Source
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                data_to_insert,
            )

        target_conn.commit()
        logger_func(f"[Bước 1] [OK] Hoàn tất! Đã xử lý {len(all_jobs)} công việc.")
        return True

    except Exception as e:
        logger_func(f"[Bước 1] [ERROR] Đã có lỗi xảy ra: {e}")
        return False
    finally:
        if source_conn:
            source_conn.close()
        if target_conn:
            target_conn.close()


def step_2_update_categories(
    source_db_path, target_db_path, category_csv_path=None, logger_func=print
):
    """
    Bước 2: Update categories - Đổi Tags thành SubCategory, thêm Category từ CSV mapping hoặc None.
    Input: DB có Tags, ProgrammingLanguages
    Output: DB có Category, SubCategory (từ Tags), ProgrammingLanguages
    """
    if not os.path.exists(source_db_path):
        logger_func(f"LỖI: Không tìm thấy file database nguồn tại '{source_db_path}'.")
        return False

    # Tạo category map từ CSV nếu có
    category_map = {}
    if category_csv_path and os.path.exists(category_csv_path):
        category_map = create_category_lookup_map_from_csv(
            category_csv_path, logger_func
        )
        if category_map is None:
            category_map = {}
    else:
        logger_func("[Bước 2] Không có file CSV mapping, Category sẽ là None.")

    if os.path.exists(target_db_path):
        os.remove(target_db_path)
        logger_func(f"Đã xóa file database đích cũ: '{target_db_path}'")

    source_conn = None
    target_conn = None
    try:
        source_conn = sqlite3.connect(source_db_path)
        source_conn.row_factory = sqlite3.Row
        source_cursor = source_conn.cursor()

        target_conn = sqlite3.connect(target_db_path)
        target_cursor = target_conn.cursor()

        logger_func(
            f"[Bước 2] Đang tạo database với categories tại '{target_db_path}'..."
        )
        target_cursor.execute("""
            CREATE TABLE jobs (
                JobID TEXT PRIMARY KEY, Title TEXT, Company TEXT, Salary TEXT,
                Location TEXT, Experience TEXT, PostDate TEXT, 
                Category TEXT,
                SubCategory TEXT,
                ProgrammingLanguages TEXT,
                Link TEXT, ScrapeDate TEXT, Source TEXT
            )
        """)

        source_cursor.execute("SELECT * FROM jobs")
        all_jobs = source_cursor.fetchall()

        if not all_jobs:
            logger_func("Database nguồn không có dữ liệu để xử lý.")
            return False

        logger_func(
            f"[Bước 2] Đọc được {len(all_jobs)} công việc. Đang cập nhật categories..."
        )

        for job in all_jobs:
            job_data = dict(job)
            subcategory_string = job_data.get("Tags", "N/A")

            parent_category = None
            if subcategory_string and subcategory_string != "N/A" and category_map:
                primary_subcategory = subcategory_string.split(",")[0].strip()
                parent_category = category_map.get(primary_subcategory, "Khác")

            data_to_insert = (
                job_data.get("JobID"),
                job_data.get("Title"),
                job_data.get("Company"),
                job_data.get("Salary"),
                job_data.get("Location"),
                job_data.get("Experience"),
                job_data.get("PostDate"),
                parent_category,
                subcategory_string,
                job_data.get("ProgrammingLanguages"),
                job_data.get("Link"),
                job_data.get("ScrapeDate"),
                job_data.get("Source"),
            )

            target_cursor.execute(
                """
                INSERT INTO jobs (
                    JobID, Title, Company, Salary, Location, Experience, PostDate, 
                    Category, SubCategory, ProgrammingLanguages, 
                    Link, ScrapeDate, Source
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                data_to_insert,
            )

        target_conn.commit()
        logger_func(f"[Bước 2] [OK] Hoàn tất! Đã xử lý {len(all_jobs)} công việc.")
        return True

    except Exception as e:
        logger_func(f"[Bước 2] [ERROR] Đã có lỗi xảy ra: {e}")
        return False
    finally:
        if source_conn:
            source_conn.close()
        if target_conn:
            target_conn.close()


def step_3_categorize_jobs(source_db_path, target_db_path, logger_func=print):
    """
    Bước 3: Categorize jobs - Cập nhật Category dựa trên SUBCATEGORY_TO_CATEGORY_MAP.
    Input: DB có Category, SubCategory, ProgrammingLanguages
    Output: DB với Category đã được cập nhật theo mapping
    """
    if not os.path.exists(source_db_path):
        logger_func(f"LỖI: Không tìm thấy file database nguồn tại '{source_db_path}'.")
        return False

    if os.path.exists(target_db_path):
        os.remove(target_db_path)
        logger_func(f"Đã xóa file database đích cũ: '{target_db_path}'")

    source_conn = None
    target_conn = None
    try:
        source_conn = sqlite3.connect(source_db_path)
        source_conn.row_factory = sqlite3.Row
        source_cursor = source_conn.cursor()

        target_conn = sqlite3.connect(target_db_path)
        target_cursor = target_conn.cursor()

        logger_func(
            f"[Bước 3] Đang tạo database đã phân loại tại '{target_db_path}'..."
        )
        target_cursor.execute("""
            CREATE TABLE jobs (
                JobID TEXT PRIMARY KEY, Title TEXT, Company TEXT, Salary TEXT,
                Location TEXT, Experience TEXT, PostDate TEXT, 
                Category TEXT,
                SubCategory TEXT,
                ProgrammingLanguages TEXT,
                Link TEXT, ScrapeDate TEXT, Source TEXT
            )
        """)

        source_cursor.execute("SELECT * FROM jobs")
        all_jobs = source_cursor.fetchall()

        if not all_jobs:
            logger_func("Database nguồn không có dữ liệu để xử lý.")
            return False

        logger_func(f"[Bước 3] Đọc được {len(all_jobs)} công việc. Đang phân loại...")

        for job in all_jobs:
            job_data = dict(job)
            subcategory_string = job_data.get("SubCategory")
            parent_category = "Khác"  # Giá trị mặc định

            if subcategory_string and subcategory_string != "N/A":
                primary_subcategory = subcategory_string.split(",")[0].strip()
                parent_category = SUBCATEGORY_TO_CATEGORY_MAP.get(
                    primary_subcategory, "Khác"
                )

            job_data["Category"] = parent_category

            data_to_insert = (
                job_data.get("JobID"),
                job_data.get("Title"),
                job_data.get("Company"),
                job_data.get("Salary"),
                job_data.get("Location"),
                job_data.get("Experience"),
                job_data.get("PostDate"),
                job_data.get("Category"),
                job_data.get("SubCategory"),
                job_data.get("ProgrammingLanguages"),
                job_data.get("Link"),
                job_data.get("ScrapeDate"),
                job_data.get("Source"),
            )

            target_cursor.execute(
                """
                INSERT INTO jobs (
                    JobID, Title, Company, Salary, Location, Experience, PostDate, 
                    Category, SubCategory, ProgrammingLanguages, 
                    Link, ScrapeDate, Source
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                data_to_insert,
            )

        target_conn.commit()
        logger_func(f"[Bước 3] [OK] Hoàn tất! Đã xử lý {len(all_jobs)} công việc.")
        return True

    except Exception as e:
        logger_func(f"[Bước 3] [ERROR] Đã có lỗi xảy ra: {e}")
        return False
    finally:
        if source_conn:
            source_conn.close()
        if target_conn:
            target_conn.close()


# ============================================================================
# PIPELINE CHÍNH - XỬ LÝ TẤT CẢ TRONG MỘT LẦN, CHỈ TẠO FILE _final.db
# ============================================================================


def preprocess_database_all_in_one(
    raw_db_path,
    output_db_path,
    category_csv_path=None,
    export_csv=False,
    csv_output_dir=None,
    logger_func=print,
):
    """
    Pipeline xử lý database: thực hiện 3 bước trong một lần, chỉ tạo file _final.db duy nhất.

    Args:
        raw_db_path: Đường dẫn đến database thô sau khi cào (có Tags)
        output_db_path: Đường dẫn đến database đầu ra (sẽ được đổi thành *_final.db)
        category_csv_path: (Optional) Đường dẫn đến file CSV mapping categories
        export_csv: (Optional) Có xuất CSV không (default: False)
        csv_output_dir: (Optional) Thư mục xuất CSV
        logger_func: Hàm logging (default: print)

    Returns:
        bool: True nếu thành công, False nếu có lỗi
    """
    if not os.path.exists(raw_db_path):
        logger_func(f"LỖI: Không tìm thấy file database nguồn tại '{raw_db_path}'.")
        return False

    # Đảm bảo tên file kết quả là *_final.db
    if not output_db_path.endswith("_final.db"):
        base_name = os.path.splitext(output_db_path)[0]
        if base_name.endswith("_processed"):
            base_name = base_name[:-10]
        elif base_name.endswith("_categorized"):
            base_name = base_name[:-13]
        output_db_path = base_name + "_final.db"

    if os.path.exists(output_db_path):
        os.remove(output_db_path)
        logger_func(f"Đã xóa file database đích cũ: '{output_db_path}'")

    logger_func("=" * 70)
    logger_func("BẮT ĐẦU QUÁ TRÌNH PREPROCESSING DATABASE")
    logger_func("=" * 70)

    source_conn = None
    target_conn = None

    try:
        # Tạo category map từ CSV nếu có
        category_map = {}
        if category_csv_path and os.path.exists(category_csv_path):
            category_map = create_category_lookup_map_from_csv(
                category_csv_path, logger_func
            )
            if category_map is None:
                category_map = {}
        else:
            logger_func(
                "[INFO] Không có file CSV mapping, sẽ dùng SUBCATEGORY_TO_CATEGORY_MAP."
            )

        # Đọc database nguồn
        source_conn = sqlite3.connect(raw_db_path)
        source_conn.row_factory = sqlite3.Row
        source_cursor = source_conn.cursor()

        source_cursor.execute("SELECT * FROM jobs")
        all_jobs = source_cursor.fetchall()

        if not all_jobs:
            logger_func("Database nguồn không có dữ liệu để xử lý.")
        return False

        logger_func(f"[INFO] Đọc được {len(all_jobs)} công việc từ database nguồn.")

        # Tạo database đích
        target_conn = sqlite3.connect(output_db_path)
        target_cursor = target_conn.cursor()

        logger_func(f"[INFO] Đang tạo database kết quả tại '{output_db_path}'...")
        target_cursor.execute("""
            CREATE TABLE jobs (
                JobID TEXT PRIMARY KEY, Title TEXT, Company TEXT, Salary TEXT,
                Location TEXT, Experience TEXT, PostDate TEXT,
                Category TEXT,
                SubCategory TEXT,
                ProgrammingLanguages TEXT,
                Link TEXT, ScrapeDate TEXT, Source TEXT
            )
        """)

        # Xử lý từng job: Bước 1 + 2 + 3 trong một lần
        logger_func("[Bước 1] Đang trích xuất ProgrammingLanguages từ Title...")
        logger_func("[Bước 2] Đang đổi Tags → SubCategory...")
        logger_func("[Bước 3] Đang phân loại Category...")

        for idx, job in enumerate(all_jobs, 1):
            job_data = dict(job)

            # Bước 1: Trích xuất ProgrammingLanguages từ Title
            languages = extract_languages_from_title(
                job_data.get("Title"), TECHNOLOGY_MAP
            )
            languages_string = ", ".join(sorted(languages)) if languages else None

            # Bước 2: Tags → SubCategory
            subcategory_string = job_data.get("Tags", "N/A")

            # Bước 3: SubCategory → Category (ưu tiên CSV, sau đó dùng SUBCATEGORY_TO_CATEGORY_MAP)
            parent_category = "Khác"
            if subcategory_string and subcategory_string != "N/A":
                primary_subcategory = subcategory_string.split(",")[0].strip()

                # Ưu tiên dùng CSV mapping nếu có
                if category_map and primary_subcategory in category_map:
                    parent_category = category_map.get(primary_subcategory, "Khác")
                # Nếu không có CSV, dùng SUBCATEGORY_TO_CATEGORY_MAP
                else:
                    parent_category = SUBCATEGORY_TO_CATEGORY_MAP.get(
                        primary_subcategory, "Khác"
                    )

            # Insert vào database đích
            target_cursor.execute(
                """
                INSERT INTO jobs (
                    JobID, Title, Company, Salary, Location, Experience, PostDate,
                    Category, SubCategory, ProgrammingLanguages,
                    Link, ScrapeDate, Source
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    job_data.get("JobID"),
                    job_data.get("Title"),
                    job_data.get("Company"),
                    job_data.get("Salary"),
                    job_data.get("Location"),
                    job_data.get("Experience"),
                    job_data.get("PostDate"),
                    parent_category,
                    subcategory_string,
                    languages_string,
                    job_data.get("Link"),
                    job_data.get("ScrapeDate"),
                    job_data.get("Source"),
                ),
            )

            if idx % 100 == 0:
                logger_func(f"Đã xử lý {idx}/{len(all_jobs)} công việc...")

        target_conn.commit()
        logger_func(f"[OK] Đã xử lý {len(all_jobs)} công việc.")

    # Export CSV nếu được yêu cầu
    if export_csv:
        if csv_output_dir is None:
            csv_output_dir = (
                os.path.dirname(output_db_path)
                if os.path.dirname(output_db_path)
                else "."
            )

        if not os.path.exists(csv_output_dir):
            os.makedirs(csv_output_dir)
            logger_func(f"Đã tạo thư mục '{csv_output_dir}' để chứa các file CSV.")

        logger_func(
            f"[Export CSV] Đang xuất database sang CSV trong '{csv_output_dir}'..."
        )
        tables_in_db = list_tables(output_db_path)
        if tables_in_db:
            for table in tables_in_db:
                    convert_table_to_csv(
                        output_db_path, table, csv_output_dir, logger_func
                    )
            logger_func("[Export CSV] [OK] Hoàn tất xuất CSV!")
        else:
            logger_func("[Export CSV] [ERROR] Không tìm thấy bảng nào để xuất.")

    logger_func("=" * 70)
    logger_func("[OK] HOÀN TẤT QUÁ TRÌNH PREPROCESSING!")
    logger_func(f"File kết quả: '{output_db_path}'")
    logger_func("=" * 70)
    return True

    except Exception as e:
        logger_func(f"[ERROR] Đã có lỗi xảy ra: {e}", exc_info=True)
        return False
    finally:
        if source_conn:
            source_conn.close()
        if target_conn:
            target_conn.close()


def preprocess_database_pipeline(
    raw_db_path,
    output_db_path,
    category_csv_path=None,
    export_csv=False,
    csv_output_dir=None,
    logger_func=print,
):
    """
    Wrapper function - Gọi hàm preprocess_database_all_in_one.
    Pipeline chính để xử lý database sau khi cào.
    Chỉ tạo file *_final.db duy nhất, không tạo file trung gian.
    """
    return preprocess_database_all_in_one(
        raw_db_path,
        output_db_path,
        category_csv_path,
        export_csv,
        csv_output_dir,
        logger_func,
    )


# ============================================================================
# XỬ LÝ NHIỀU DATABASE TỪ NHIỀU NGUỒN
# ============================================================================


def preprocess_multiple_databases(
    db_paths_list,
    output_base_dir=None,
    category_csv_path=None,
    export_csv=False,
    csv_output_dir=None,
    logger_func=print,
):
    """
    Xử lý nhiều database từ nhiều nguồn (ví dụ: 3 nguồn TopCV, CareerViet, VietnamWorks).

    Args:
        db_paths_list: List các tuple (input_db_path, output_db_name)
                       hoặc list các input_db_path (output sẽ tự động tạo tên)
        output_base_dir: Thư mục chứa các database đã xử lý (default: cùng thư mục với input đầu tiên)
        category_csv_path: (Optional) Đường dẫn đến file CSV mapping categories
        export_csv: (Optional) Có xuất CSV không
        csv_output_dir: (Optional) Thư mục xuất CSV
        logger_func: Hàm logging

    Returns:
        dict: Kết quả với key là tên database, value là True/False
    """
    logger_func("=" * 70)
    logger_func("BẮT ĐẦU XỬ LÝ NHIỀU DATABASE TỪ NHIỀU NGUỒN")
    logger_func("=" * 70)

    results = {}

    # Xác định output_base_dir nếu chưa có
    if output_base_dir is None and db_paths_list:
        first_input = db_paths_list[0]
        if isinstance(first_input, tuple):
            first_input = first_input[0]
        output_base_dir = (
            os.path.dirname(first_input) if os.path.dirname(first_input) else "."
        )

    # Tạo thư mục output nếu chưa có
    if output_base_dir and not os.path.exists(output_base_dir):
        os.makedirs(output_base_dir)
        logger_func(f"Đã tạo thư mục output: {output_base_dir}")

    for idx, db_item in enumerate(db_paths_list, 1):
        # Xử lý cả tuple và string
        if isinstance(db_item, tuple):
            input_path, output_name = db_item
        else:
            input_path = db_item
            # Tạo tên output từ input
            base_name = os.path.splitext(os.path.basename(input_path))[0]
            output_name = f"{base_name}_final.db"

        # Tạo đường dẫn output đầy đủ
        if output_base_dir:
            output_path = os.path.join(output_base_dir, output_name)
        else:
            output_path = os.path.join(os.path.dirname(input_path), output_name)

        logger_func(
            f"\n[{idx}/{len(db_paths_list)}] Xử lý: {os.path.basename(input_path)}"
        )
        logger_func(f"  → Output: {output_path}")

        success = preprocess_database_pipeline(
            raw_db_path=input_path,
            output_db_path=output_path,
            category_csv_path=category_csv_path,
            export_csv=export_csv,
            csv_output_dir=csv_output_dir,
            logger_func=logger_func,
        )

        results[output_name] = success

        if success:
            logger_func(f"  [OK] Hoàn tất: {output_name}")
        else:
            logger_func(f"  [ERROR] Lỗi: {output_name}")

    logger_func("\n" + "=" * 70)
    logger_func("TÓM TẮT KẾT QUẢ")
    logger_func("=" * 70)
    for db_name, success in results.items():
        status = "[OK] Thành công" if success else "[ERROR] Thất bại"
        logger_func(f"  {status}: {db_name}")
    logger_func("=" * 70)

    return results


# ============================================================================
# GHÉP DATABASE
# ============================================================================


def find_db_files(root_dir):
    """Quét qua tất cả các thư mục con của root_dir để tìm các file database."""
    db_files = []
    for subdir, _, files in os.walk(root_dir):
        for file in files:
            if file.endswith((".db", ".sqlite", ".sqlite3")):
                full_path = os.path.join(subdir, file)
                db_files.append(full_path)
    return db_files


def merge_databases(source_db_list, dest_db_path, logger_func=print):
    """Hàm chính để ghép các database."""
    if os.path.exists(dest_db_path):
        logger_func(f"File đích '{dest_db_path}' đã tồn tại. Sẽ xóa và tạo lại.")
        os.remove(dest_db_path)

    dest_conn = sqlite3.connect(dest_db_path)
    dest_cursor = dest_conn.cursor()
    total_rows_migrated = 0

    for db_path in source_db_list:
        try:
            logger_func(f"Đang xử lý file: {db_path}")
            source_conn = sqlite3.connect(db_path)
            source_cursor = source_conn.cursor()

            source_cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = source_cursor.fetchall()

            for table_tuple in tables:
                table_name = table_tuple[0]
                if table_name.startswith("sqlite_"):
                    continue

                logger_func(f"Đang xử lý bảng: '{table_name}'")
                source_cursor.execute(
                    f"SELECT sql FROM sqlite_master WHERE type='table' AND name='{table_name}'"
                )
                create_sql = source_cursor.fetchone()[0]
                create_sql_if_not_exists = create_sql.replace(
                    "CREATE TABLE", "CREATE TABLE IF NOT EXISTS"
                )
                dest_cursor.execute(create_sql_if_not_exists)

                source_cursor.execute(f"SELECT * FROM '{table_name}'")
                rows = source_cursor.fetchall()

                if not rows:
                    logger_func(f"Bảng '{table_name}' không có dữ liệu. Bỏ qua.")
                    continue

                num_columns = len(rows[0])
                placeholders = ",".join(["?"] * num_columns)
                insert_sql = (
                    f"INSERT OR IGNORE INTO '{table_name}' VALUES ({placeholders})"
                )

                dest_cursor.executemany(insert_sql, rows)
                total_rows_migrated += dest_cursor.rowcount
                logger_func(
                    f"Đã chèn {dest_cursor.rowcount} dòng mới từ bảng '{table_name}'."
                )

            source_conn.close()
        except Exception as e:
            logger_func(f"Gặp lỗi khi xử lý file '{db_path}': {e}")

    dest_conn.commit()
    dest_conn.close()
    logger_func(f"HOÀN TẤT! Đã di chuyển {total_rows_migrated} dòng dữ liệu.")
    logger_func(f"Database đã được ghép vào file: {dest_db_path}")
    return True


def merge_databases_interactive():
    """Menu tương tác để ghép database"""
    print("\n" + "-" * 70)
    print("GHÉP NHIỀU DATABASE THÀNH MỘT")
    print("-" * 70)

    root_dir = get_directory_path(
        "Nhap thu muc chua cac database (hoac Enter de nhap tung file): ",
        create_if_not_exists=False,
    )

    source_files = []

    if root_dir and os.path.exists(root_dir):
        logger_func = print
        logger_func(f"Bắt đầu quét file database trong thư mục: {root_dir}")
        source_files = find_db_files(root_dir)
        logger_func(f"Tìm thấy {len(source_files)} file database.")
    else:
        print("\nNhập các đường dẫn database (nhấn Enter khi xong):")
        idx = 1
        while True:
            db_path = (
                input(f"  Database {idx} (Enter để kết thúc): ").strip().strip("\"'")
            )
            if not db_path:
                break
            if not os.path.exists(db_path):
                print(f"    [!] File không tồn tại: {db_path}")
                continue
            source_files.append(db_path)
            print(f"    [OK] Đã thêm: {db_path}")
            idx += 1

    if not source_files:
        print("[!] Không tìm thấy file database nào!")
        return False

    dest_file = (
        input("Nhap duong dan file database ket qua (Enter de dung 'merged_db.db'): ")
        .strip()
        .strip("\"'")
    )

    if not dest_file:
        if root_dir:
            dest_file = os.path.join(root_dir, "merged_db.db")
        else:
            dest_file = (
                os.path.join(os.path.dirname(source_files[0]), "merged_db.db")
                if os.path.dirname(source_files[0])
                else "merged_db.db"
            )
        print(f"  → Sẽ lưu tại: {dest_file}")

    normalized_dest_file = os.path.abspath(dest_file)
    normalized_source_files = [os.path.abspath(p) for p in source_files]

    if normalized_dest_file in normalized_source_files:
        source_files.pop(normalized_source_files.index(normalized_dest_file))
        print("Đã loại bỏ file đích ra khỏi danh sách các file nguồn cần ghép.")

    if not source_files:
        print("[!] Không còn file database nào để ghép!")
        return False

    print("\n" + "=" * 70)
    print("BẮT ĐẦU GHÉP DATABASE")
    print("=" * 70)
    success = merge_databases(source_files, dest_file)

    if success:
        print(f"\n[OK] Hoàn tất! File kết quả: {dest_file}")
    return success


# ============================================================================
# MENU TƯƠNG TÁC
# ============================================================================


def show_main_menu():
    """Hiển thị menu chính"""
    print("\n" + "=" * 70)
    print("PREPROCESSING DATABASE - MENU CHÍNH")
    print("=" * 70)
    print("1. Xử lý database TopCV")
    print("2. Xử lý database CareerViet")
    print("3. Xử lý database VietnamWorks")
    print("4. Ghép nhiều database thành một")
    print("5. Chuyển đổi database sang CSV")
    print("0. Thoát")
    print("=" * 70)


def get_user_choice(prompt, valid_choices):
    """Lấy lựa chọn từ người dùng"""
    while True:
        try:
            choice = input(f"\n{prompt}").strip()
            if choice in valid_choices:
                return choice
            else:
                print(
                    f"[!] Lựa chọn không hợp lệ. Vui lòng chọn một trong: {', '.join(valid_choices)}"
                )
        except KeyboardInterrupt:
            print("\n\nĐã hủy bởi người dùng.")
            sys.exit(0)


def get_file_path(prompt, must_exist=True):
    """Lấy đường dẫn file từ người dùng"""
    while True:
        path = input(f"{prompt}").strip().strip("\"'")
        if not path:
            print("[!] Đường dẫn không được để trống!")
            continue
        if must_exist and not os.path.exists(path):
            print(f"[!] File không tồn tại: {path}")
            retry = input("  Bạn có muốn thử lại? (y/n): ").strip().lower()
            if retry != "y":
                return None
        else:
            return path


def get_directory_path(prompt, create_if_not_exists=False):
    """Lấy đường dẫn thư mục từ người dùng"""
    while True:
        path = input(f"{prompt}").strip().strip("\"'")
        if not path:
            print("[!] Đường dẫn không được để trống!")
            continue
        if not os.path.exists(path):
            if create_if_not_exists:
                try:
                    os.makedirs(path)
                    print(f"[OK] Đã tạo thư mục: {path}")
                    return path
                except Exception as e:
                    print(f"[!] Không thể tạo thư mục: {e}")
                    retry = input("  Bạn có muốn thử lại? (y/n): ").strip().lower()
                    if retry != "y":
                        return None
            else:
                print(f"[!] Thư mục không tồn tại: {path}")
                retry = input("  Bạn có muốn tạo thư mục này? (y/n): ").strip().lower()
                if retry == "y":
                    try:
                        os.makedirs(path)
                        print(f"[OK] Đã tạo thư mục: {path}")
                        return path
                    except Exception as e:
                        print(f"[!] Không thể tạo thư mục: {e}")
                        continue
                else:
                    continue
        elif not os.path.isdir(path):
            print(f"[!] Đường dẫn không phải là thư mục: {path}")
            continue
        else:
            return path


def find_db_file_in_directory(source_name, db_base_dir="data/db"):
    """
    Tự động tìm file database trong thư mục data/db/{source_name}/

    Args:
        source_name: Tên nguồn (topcv, careerviet, vietnamworks)
        db_base_dir: Thư mục gốc chứa database (default: "data/db")

    Returns:
        str: Đường dẫn đến file database tìm được, hoặc None nếu không tìm thấy
    """
    # Tạo đường dẫn thư mục
    source_dir = os.path.join(db_base_dir, source_name.lower())

    if not os.path.exists(source_dir):
        return None

    # Tìm tất cả file .db trong thư mục
    db_files = []
    for file in os.listdir(source_dir):
        if file.endswith((".db", ".sqlite", ".sqlite3")):
            db_files.append(os.path.join(source_dir, file))

    if not db_files:
        return None

    # Ưu tiên file không phải _final.db
    non_final_files = [f for f in db_files if not f.endswith("_final.db")]
    if non_final_files:
        # Sắp xếp theo thời gian modify (mới nhất trước)
        non_final_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
        return non_final_files[0]

    # Nếu chỉ có _final.db, trả về file mới nhất
    db_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
    return db_files[0]


def process_single_database():
    """Xử lý một database đơn lẻ"""
    print("\n" + "-" * 70)
    print("XỬ LÝ MỘT DATABASE ĐƠN LẺ")
    print("-" * 70)

    # Input database
    input_db = get_file_path("Nhap duong dan database input (co cot Tags): ")
    if not input_db:
        return False

    # Output database
    output_db = (
        input("Nhap duong dan database output (de trong se tu tao ten): ")
        .strip()
        .strip("\"'")
    )
    if not output_db:
        base_name = os.path.splitext(os.path.basename(input_db))[0]
        output_dir = os.path.dirname(input_db) if os.path.dirname(input_db) else "."
        output_db = os.path.join(output_dir, f"{base_name}_final.db")
        print(f"  → Sẽ lưu tại: {output_db}")

    # Category CSV mapping
    use_csv = get_user_choice(
        "Co su dung file CSV mapping categories? (y/n): ", ["y", "n", "Y", "N"]
    )
    category_csv = None
    if use_csv.lower() == "y":
        category_csv = get_file_path(
            "Nhap duong dan file CSV mapping (Enter de bo qua): ", must_exist=False
        )
        if not category_csv:
            category_csv = None

    # Export CSV
    export_csv = get_user_choice(
        "Co xuat database sang CSV khong? (y/n): ", ["y", "n", "Y", "N"]
    )
    csv_dir = None
    if export_csv.lower() == "y":
        csv_dir = (
            input("Nhap thu muc xuat CSV (Enter de dung cung thu muc output): ")
            .strip()
            .strip("\"'")
        )
        if not csv_dir:
            csv_dir = os.path.dirname(output_db) if os.path.dirname(output_db) else "."

    # Chạy pipeline
    print("\n" + "=" * 70)
    success = preprocess_database_pipeline(
        raw_db_path=input_db,
        output_db_path=output_db,
        category_csv_path=category_csv,
        export_csv=(export_csv.lower() == "y"),
        csv_output_dir=csv_dir,
    )

    return success


def process_multiple_databases():
    """Xử lý nhiều database từ nhiều nguồn"""
    print("\n" + "-" * 70)
    print("XỬ LÝ NHIỀU DATABASE TỪ NHIỀU NGUỒN")
    print("-" * 70)

    # Nhập danh sách databases
    db_list = []
    print("\nNhập các đường dẫn database (nhấn Enter khi xong):")
    idx = 1
    while True:
        db_path = input(f"  Database {idx} (Enter để kết thúc): ").strip().strip("\"'")
        if not db_path:
            break
        if not os.path.exists(db_path):
            print(f"    [!] File không tồn tại: {db_path}")
            continue
        db_list.append(db_path)
        print(f"    [OK] Đã thêm: {db_path}")
        idx += 1

    if not db_list:
        print("[!] Chưa có database nào được thêm!")
        return False

    print(f"\n[OK] Đã thêm {len(db_list)} database(s)")

    # Output directory
    output_dir = (
        input(
            "Nhap thu muc luu database da xu ly (Enter de dung cung thu muc voi database dau tien): "
        )
        .strip()
        .strip("\"'")
    )
    if not output_dir:
        output_dir = os.path.dirname(db_list[0]) if os.path.dirname(db_list[0]) else "."

    # Category CSV mapping
    use_csv = get_user_choice(
        "Co su dung file CSV mapping categories? (y/n): ", ["y", "n", "Y", "N"]
    )
    category_csv = None
    if use_csv.lower() == "y":
        category_csv = get_file_path(
            "Nhap duong dan file CSV mapping (Enter de bo qua): ", must_exist=False
        )
        if not category_csv:
            category_csv = None

    # Export CSV
    export_csv = get_user_choice(
        "Co xuat database sang CSV khong? (y/n): ", ["y", "n", "Y", "N"]
    )
    csv_dir = None
    if export_csv.lower() == "y":
        csv_dir = (
            input("Nhap thu muc xuat CSV (Enter de dung cung thu muc output): ")
            .strip()
            .strip("\"'")
        )
        if not csv_dir:
            csv_dir = output_dir

    # Chạy pipeline
    print("\n" + "=" * 70)
    results = preprocess_multiple_databases(
        db_paths_list=db_list,
        output_base_dir=output_dir,
        category_csv_path=category_csv,
        export_csv=(export_csv.lower() == "y"),
        csv_output_dir=csv_dir,
    )

    return all(results.values())


def scrape_categories_from_topcv():
    """Scrape categories từ TopCV"""
    print("\n" + "-" * 70)
    print("SCRAPE CATEGORIES TỪ TOPCV")
    print("-" * 70)

    url = input("Nhap URL TopCV (Enter de dung mac dinh): ").strip()
    if not url:
        url = "https://www.topcv.vn/tim-viec-lam-cong-nghe-thong-tin-cr257"

    output_file = input(
        "Nhap ten file CSV output (Enter de dung 'topcv_job_categories.csv'): "
    ).strip()
    if not output_file:
        output_file = "topcv_job_categories.csv"

    print(f"\nĐang scrape từ: {url}")
    categories_data = scrape_job_categories_from_topcv(url)

    if categories_data:
        df = pd.DataFrame(categories_data)
        df.to_csv(output_file, index=False, encoding="utf-8-sig")
        print(f"\n[OK] Hoàn tất! Đã cào được {len(df)} danh mục con.")
        print(f"[OK] File đã được lưu: {output_file}")
        return True
    else:
        print("\n[ERROR] Không cào được dữ liệu nào.")
        return False


def show_unique_subcategories_from_db():
    """Hiển thị danh sách SubCategory duy nhất từ database"""
    print("\n" + "-" * 70)
    print("XEM DANH SÁCH SUBCATEGORY DUY NHẤT TỪ DATABASE")
    print("-" * 70)

    db_path = get_file_path("Nhap duong dan database: ")
    if not db_path:
        return False

    subcategories = extract_unique_subcategories_from_db(db_path)

    if subcategories:
        print(f"\n[OK] Tìm thấy {len(subcategories)} SubCategory độc nhất:")
        print("-" * 70)
        for subcat in subcategories:
            print(f"  - {subcat}")
        print("-" * 70)

        save = get_user_choice(
            "\nCo luu vao file .txt khong? (y/n): ", ["y", "n", "Y", "N"]
        )
        if save.lower() == "y":
            txt_file = input(
                "Nhap ten file .txt (Enter de dung 'unique_subcategories_from_db.txt'): "
            ).strip()
            if not txt_file:
                txt_file = "unique_subcategories_from_db.txt"
            try:
                with open(txt_file, "w", encoding="utf-8") as f:
                    for subcat in subcategories:
                        f.write(subcat + "\n")
                print(f"[OK] Đã lưu vào: {txt_file}")
            except Exception as e:
                print(f"[ERROR] Lỗi khi lưu file: {e}")
        return True
    else:
        print("\n[ERROR] Không tìm thấy SubCategory nào.")
        return False


def show_unique_subcategories_from_csv():
    """Hiển thị danh sách SubCategory duy nhất từ CSV"""
    print("\n" + "-" * 70)
    print("XEM DANH SÁCH SUBCATEGORY DUY NHẤT TỪ CSV")
    print("-" * 70)

    csv_path = get_file_path("Nhap duong dan file CSV: ")
    if not csv_path:
        return False

    subcategories = get_unique_subcategories_from_csv(csv_path)

    if subcategories:
        print(f"\n[OK] Tìm thấy {len(subcategories)} SubCategory độc nhất:")
        print("-" * 70)
        for subcat in subcategories:
            print(f"  - {subcat}")
        print("-" * 70)

        save = get_user_choice(
            "\nCo luu vao file .txt khong? (y/n): ", ["y", "n", "Y", "N"]
        )
        if save.lower() == "y":
            txt_file = input(
                "Nhap ten file .txt (Enter de dung 'unique_subcategories.txt'): "
            ).strip()
            if not txt_file:
                txt_file = "unique_subcategories.txt"
            try:
                with open(txt_file, "w", encoding="utf-8") as f:
                    for subcat in subcategories:
                        f.write(subcat + "\n")
                print(f"[OK] Đã lưu vào: {txt_file}")
            except Exception as e:
                print(f"[ERROR] Lỗi khi lưu file: {e}")
        return True
    else:
        print("\n[ERROR] Không tìm thấy SubCategory nào.")
        return False


def preprocess_careerviet_db(
    raw_db_path,
    output_db_path,
    export_csv=False,
    csv_output_dir=None,
    logger_func=print,
):
    """
    Xử lý database CareerViet: Lấy Category và SubCategory từ Title (vì Tags là thông tin phúc lợi).
    """
    if not os.path.exists(raw_db_path):
        logger_func(f"LỖI: Không tìm thấy file database tại '{raw_db_path}'.")
        return False

    # Đảm bảo tên file kết quả là *_final.db
    if not output_db_path.endswith("_final.db"):
        base_name = os.path.splitext(output_db_path)[0]
        if base_name.endswith("_processed") or base_name.endswith("_categorized"):
            base_name = os.path.splitext(base_name)[0]
        output_db_path = base_name + "_final.db"

    if os.path.exists(output_db_path):
        os.remove(output_db_path)
        logger_func(f"Đã xóa file database đích cũ: '{output_db_path}'")

    logger_func("=" * 70)
    logger_func("XỬ LÝ DATABASE CAREERVIET")
    logger_func("=" * 70)
    logger_func("[INFO] CareerViet: Category và SubCategory sẽ được lấy từ Title")

    source_conn = None
    target_conn = None

    try:
        source_conn = sqlite3.connect(raw_db_path)
        source_conn.row_factory = sqlite3.Row
        source_cursor = source_conn.cursor()

        source_cursor.execute("SELECT * FROM jobs")
        all_jobs = source_cursor.fetchall()

        if not all_jobs:
            logger_func("Database nguồn không có dữ liệu để xử lý.")
            return False

        logger_func(f"[INFO] Đọc được {len(all_jobs)} công việc từ database nguồn.")

        target_conn = sqlite3.connect(output_db_path)
        target_cursor = target_conn.cursor()

        logger_func(f"[INFO] Đang tạo database kết quả tại '{output_db_path}'...")
        target_cursor.execute("""
            CREATE TABLE jobs (
                JobID TEXT PRIMARY KEY, Title TEXT, Company TEXT, Salary TEXT,
                Location TEXT, Experience TEXT, PostDate TEXT,
                Category TEXT,
                SubCategory TEXT,
                ProgrammingLanguages TEXT,
                Link TEXT, ScrapeDate TEXT, Source TEXT
            )
        """)

        logger_func("[Bước 1] Đang trích xuất ProgrammingLanguages từ Title...")
        logger_func("[Bước 2] Đang phân tích Title để lấy Category và SubCategory...")

        for idx, job in enumerate(all_jobs, 1):
            job_data = dict(job)

            # Bước 1: Trích xuất ProgrammingLanguages từ Title
            languages = extract_languages_from_title(
                job_data.get("Title"), TECHNOLOGY_MAP
            )
            languages_string = ", ".join(sorted(languages)) if languages else None

            # Bước 2: Lấy Category và SubCategory từ Title
            category, subcategory = extract_category_from_title(job_data.get("Title"))

            # Insert vào database đích
            target_cursor.execute(
                """
                INSERT INTO jobs (
                    JobID, Title, Company, Salary, Location, Experience, PostDate,
                    Category, SubCategory, ProgrammingLanguages,
                    Link, ScrapeDate, Source
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    job_data.get("JobID"),
                    job_data.get("Title"),
                    job_data.get("Company"),
                    job_data.get("Salary"),
                    job_data.get("Location"),
                    job_data.get("Experience"),
                    job_data.get("PostDate"),
                    category,
                    subcategory,
                    languages_string,
                    job_data.get("Link"),
                    job_data.get("ScrapeDate"),
                    job_data.get("Source"),
                ),
            )

            if idx % 50 == 0:
                logger_func(f"Đã xử lý {idx}/{len(all_jobs)} công việc...")

        target_conn.commit()
        logger_func(f"[OK] Đã xử lý {len(all_jobs)} công việc.")

        # Export CSV nếu được yêu cầu
        if export_csv:
            if csv_output_dir is None:
                csv_output_dir = (
                    os.path.dirname(output_db_path)
                    if os.path.dirname(output_db_path)
                    else "."
                )

            if not os.path.exists(csv_output_dir):
                os.makedirs(csv_output_dir)
                logger_func(f"Đã tạo thư mục '{csv_output_dir}' để chứa các file CSV.")

            logger_func(
                f"[Export CSV] Đang xuất database sang CSV trong '{csv_output_dir}'..."
            )
            tables_in_db = list_tables(output_db_path)
            if tables_in_db:
                for table in tables_in_db:
                    convert_table_to_csv(
                        output_db_path, table, csv_output_dir, logger_func
                    )
                logger_func("[Export CSV] [OK] Hoàn tất xuất CSV!")
            else:
                logger_func("[Export CSV] [ERROR] Không tìm thấy bảng nào để xuất.")

        logger_func("=" * 70)
        logger_func("[OK] HOÀN TẤT XỬ LÝ DATABASE CAREERVIET!")
        logger_func(f"File kết quả: '{output_db_path}'")
        logger_func("=" * 70)
        return True

    except Exception as e:
        logger_func(f"[ERROR] Đã có lỗi xảy ra: {e}")
        import traceback

        logger_func(traceback.format_exc())
        return False
    finally:
        if source_conn:
            source_conn.close()
        if target_conn:
            target_conn.close()


def extract_titles_to_temp_file(
    db_path, output_file="careerviet_titles.txt", logger_func=print
):
    """
    Trích xuất tất cả Title từ database và lưu vào file temp để phân tích.
    File này sẽ được gửi để phân tích và tạo mapping Title → Category/SubCategory.
    """
    if not os.path.exists(db_path):
        logger_func(f"LỖI: Không tìm thấy file database tại '{db_path}'.")
        return False

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Lấy tất cả Title (có thể trùng)
        cursor.execute("SELECT Title FROM jobs WHERE Title IS NOT NULL AND Title != ''")
        all_titles = [row[0] for row in cursor.fetchall()]

        # Lấy Title unique
        cursor.execute(
            "SELECT DISTINCT Title FROM jobs WHERE Title IS NOT NULL AND Title != ''"
        )
        unique_titles = [row[0] for row in cursor.fetchall()]

        conn.close()

        # Ghi vào file với header
        with open(output_file, "w", encoding="utf-8") as f:
            f.write("# DANH SÁCH TITLE TỪ DATABASE CAREERVIET\n")
            f.write(f"# Tổng số: {len(all_titles)} title (có thể trùng)\n")
            f.write(f"# Unique: {len(unique_titles)} title\n")
            f.write(
                "# File này dùng để phân tích và tạo mapping Title → Category/SubCategory\n"
            )
            f.write("# Mỗi dòng là một Title\n")
            f.write("#\n" + "=" * 70 + "\n\n")

            for title in unique_titles:
                f.write(f"{title}\n")

        logger_func("=" * 70)
        logger_func("TRÍCH XUẤT TITLE THÀNH CÔNG")
        logger_func("=" * 70)
        logger_func(f"Database: {db_path}")
        logger_func(f"Tổng số title: {len(all_titles)}")
        logger_func(f"Title unique: {len(unique_titles)}")
        logger_func(f"File output: {output_file}")
        logger_func("=" * 70)
        logger_func("\n[OK] Bạn có thể gửi file này để phân tích và tạo mapping.")
        return True
    except Exception as e:
        logger_func(f"[ERROR] Lỗi khi trích xuất titles: {e}")
        import traceback

        logger_func(traceback.format_exc())
        return False


def extract_subcategory_from_topcv_tags(tags_string):
    """
    Trích xuất SubCategory từ Tags của TopCV.
    Tag đầu tiên thường là SubCategory, các tag sau là thông tin bổ sung (ngành nghề, phúc lợi, v.v.)
    """
    if not tags_string or tags_string == "N/A":
        return None

    # Lấy tag đầu tiên (thường là SubCategory)
    tags_list = [tag.strip() for tag in tags_string.split(",")]
    if tags_list:
        primary_tag = tags_list[0]
        # Kiểm tra xem primary_tag có trong SUBCATEGORY_TO_CATEGORY_MAP không
        if primary_tag in SUBCATEGORY_TO_CATEGORY_MAP:
            return primary_tag

    return None


def extract_category_from_topcv_title_and_tags(title, tags_string):
    """
    Phân tích Title và Tags để tìm Category và SubCategory cho TopCV.
    Ưu tiên lấy SubCategory từ tag đầu tiên của Tags, nếu không có thì phân tích Title.
    Trả về tuple (category, subcategory)
    """
    # Bước 1: Thử lấy SubCategory từ tag đầu tiên của Tags
    subcategory = extract_subcategory_from_topcv_tags(tags_string)
    if subcategory:
        category = SUBCATEGORY_TO_CATEGORY_MAP.get(subcategory, "Khác")
        return (category, subcategory)

    # Bước 2: Nếu Tags không có SubCategory hợp lệ, phân tích Title
    if title:
        category, subcategory = extract_category_from_title(title)
        if category != "Khác" and subcategory != "N/A":
            return (category, subcategory)

    # Bước 3: Fallback
    return ("Khác", "N/A")


def preprocess_topcv_db(
    raw_db_path,
    output_db_path,
    export_csv=False,
    csv_output_dir=None,
    logger_func=print,
):
    """
    Xử lý database TopCV: Lấy SubCategory từ tag đầu tiên của Tags (ưu tiên),
    nếu không có thì bổ sung từ Title. Trích xuất ProgrammingLanguages từ Title + Tags.
    Sử dụng SUBCATEGORY_TO_CATEGORY_MAP có sẵn trong file.
    """
    if not os.path.exists(raw_db_path):
        logger_func(f"LỖI: Không tìm thấy file database tại '{raw_db_path}'.")
        return False

    # Đảm bảo tên file kết quả là *_final.db
    if not output_db_path.endswith("_final.db"):
        base_name = os.path.splitext(output_db_path)[0]
        if base_name.endswith("_processed") or base_name.endswith("_categorized"):
            base_name = os.path.splitext(base_name)[0]
        output_db_path = base_name + "_final.db"

    if os.path.exists(output_db_path):
        os.remove(output_db_path)
        logger_func(f"Đã xóa file database đích cũ: '{output_db_path}'")

    logger_func("=" * 70)
    logger_func("XỬ LÝ DATABASE TOPCV")
    logger_func("=" * 70)
    logger_func(
        "[INFO] TopCV: SubCategory từ tag đầu tiên của Tags (ưu tiên), nếu không có thì từ Title"
    )
    logger_func("[INFO] Sử dụng SUBCATEGORY_TO_CATEGORY_MAP có sẵn trong file")

    source_conn = None
    target_conn = None

    try:
        source_conn = sqlite3.connect(raw_db_path)
        source_conn.row_factory = sqlite3.Row
        source_cursor = source_conn.cursor()

        source_cursor.execute("SELECT * FROM jobs")
        all_jobs = source_cursor.fetchall()

        if not all_jobs:
            logger_func("Database nguồn không có dữ liệu để xử lý.")
            return False

        logger_func(f"[INFO] Đọc được {len(all_jobs)} công việc từ database nguồn.")

        target_conn = sqlite3.connect(output_db_path)
        target_cursor = target_conn.cursor()

        logger_func(f"[INFO] Đang tạo database kết quả tại '{output_db_path}'...")
        target_cursor.execute("""
            CREATE TABLE jobs (
                JobID TEXT PRIMARY KEY, Title TEXT, Company TEXT, Salary TEXT,
                Location TEXT, Experience TEXT, PostDate TEXT,
                Category TEXT,
                SubCategory TEXT,
                ProgrammingLanguages TEXT,
                Link TEXT, ScrapeDate TEXT, Source TEXT
            )
        """)

        logger_func("[Bước 1] Đang trích xuất ProgrammingLanguages từ Title và Tags...")
        logger_func(
            "[Bước 2] Đang phân tích Tags (ưu tiên) và Title để lấy Category và SubCategory..."
        )

        for idx, job in enumerate(all_jobs, 1):
            job_data = dict(job)

            # Bước 1: Trích xuất ProgrammingLanguages từ Title và Tags (kết hợp)
            title_text = job_data.get("Title", "")
            tags_text = job_data.get("Tags", "")

            # Kết hợp Title + Tags để trích xuất công nghệ
            combined_text = f"{title_text} {tags_text}" if tags_text else title_text
            languages = extract_languages_from_title(combined_text, TECHNOLOGY_MAP)
            languages_string = ", ".join(sorted(languages)) if languages else None

            # Bước 2: Lấy Category và SubCategory từ Tags (ưu tiên) hoặc Title
            category, subcategory = extract_category_from_topcv_title_and_tags(
                title_text, tags_text
            )

            # Insert vào database đích
            target_cursor.execute(
                """
                INSERT INTO jobs (
                    JobID, Title, Company, Salary, Location, Experience, PostDate,
                    Category, SubCategory, ProgrammingLanguages,
                    Link, ScrapeDate, Source
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    job_data.get("JobID"),
                    job_data.get("Title"),
                    job_data.get("Company"),
                    job_data.get("Salary"),
                    job_data.get("Location"),
                    job_data.get("Experience"),
                    job_data.get("PostDate"),
                    category,
                    subcategory,
                    languages_string,
                    job_data.get("Link"),
                    job_data.get("ScrapeDate"),
                    job_data.get("Source"),
                ),
            )

            if idx % 100 == 0:
                logger_func(f"Đã xử lý {idx}/{len(all_jobs)} công việc...")

        target_conn.commit()
        logger_func(f"[OK] Đã xử lý {len(all_jobs)} công việc.")

        # Export CSV nếu được yêu cầu
        if export_csv:
            if csv_output_dir is None:
                csv_output_dir = (
                    os.path.dirname(output_db_path)
                    if os.path.dirname(output_db_path)
                    else "."
                )

            if not os.path.exists(csv_output_dir):
                os.makedirs(csv_output_dir)
                logger_func(f"Đã tạo thư mục '{csv_output_dir}' để chứa các file CSV.")

            logger_func(
                f"[Export CSV] Đang xuất database sang CSV trong '{csv_output_dir}'..."
            )
            tables_in_db = list_tables(output_db_path)
            if tables_in_db:
                for table in tables_in_db:
                    convert_table_to_csv(
                        output_db_path, table, csv_output_dir, logger_func
                    )
                logger_func("[Export CSV] [OK] Hoàn tất xuất CSV!")
            else:
                logger_func("[Export CSV] [ERROR] Không tìm thấy bảng nào để xuất.")

        logger_func("=" * 70)
        logger_func("[OK] HOÀN TẤT XỬ LÝ DATABASE TOPCV!")
        logger_func(f"File kết quả: '{output_db_path}'")
        logger_func("=" * 70)
        return True

    except Exception as e:
        logger_func(f"[ERROR] Đã có lỗi xảy ra: {e}")
        import traceback

        logger_func(traceback.format_exc())
        return False
    finally:
        if source_conn:
            source_conn.close()
        if target_conn:
            target_conn.close()


def process_topcv_db():
    """Xử lý database TopCV"""
    print("\n" + "-" * 70)
    print("XỬ LÝ DATABASE TOPCV")
    print("-" * 70)
    print(
        "[INFO] TopCV: SubCategory từ tag đầu tiên của Tags (ưu tiên), nếu không có thì từ Title"
    )
    print("[INFO] Sử dụng SUBCATEGORY_TO_CATEGORY_MAP có sẵn trong file")

    # Tự động tìm file database trong data/db/topcv/
    input_db = find_db_file_in_directory("topcv")

    if input_db:
        print(f"[OK] Tự động tìm thấy database: {input_db}")
    else:
        print("[!] Không tìm thấy database trong data/db/topcv/")
        input_db = get_file_path(
            "Nhap duong dan database TopCV (hoac Enter de bo qua): "
        )
        if not input_db:
            return False

    # Tự động tạo tên output trong cùng thư mục
    base_name = os.path.splitext(os.path.basename(input_db))[0]
    if base_name.endswith("_final"):
        base_name = base_name[:-6]  # Loại bỏ _final nếu có
    output_dir = os.path.dirname(input_db) if os.path.dirname(input_db) else "."
    output_db = os.path.join(output_dir, f"{base_name}_final.db")
    print(f"  → File output: {output_db}")

    success = preprocess_topcv_db(
        raw_db_path=input_db,
        output_db_path=output_db,
        export_csv=False,
        csv_output_dir=None,
    )

    return success


def process_careerviet_db_menu():
    """Xử lý database CareerViet"""
    print("\n" + "-" * 70)
    print("XỬ LÝ DATABASE CAREERVIET")
    print("-" * 70)
    print("[INFO] CareerViet: Category và SubCategory sẽ được lấy từ Title")

    # Tự động tìm file database trong data/db/careerviet/
    input_db = find_db_file_in_directory("careerviet")

    if input_db:
        print(f"[OK] Tự động tìm thấy database: {input_db}")
    else:
        print("[!] Không tìm thấy database trong data/db/careerviet/")
        input_db = get_file_path(
            "Nhap duong dan database CareerViet (hoac Enter de bo qua): "
        )
        if not input_db:
            return False

    # Tự động tạo tên output trong cùng thư mục
    base_name = os.path.splitext(os.path.basename(input_db))[0]
    if base_name.endswith("_final"):
        base_name = base_name[:-6]  # Loại bỏ _final nếu có
    output_dir = os.path.dirname(input_db) if os.path.dirname(input_db) else "."
    output_db = os.path.join(output_dir, f"{base_name}_final.db")
    print(f"  → File output: {output_db}")

    success = preprocess_careerviet_db(
        raw_db_path=input_db,
        output_db_path=output_db,
        export_csv=False,
        csv_output_dir=None,
    )

    return success


def preprocess_vietnamworks_db(
    raw_db_path,
    output_db_path,
    export_csv=False,
    csv_output_dir=None,
    logger_func=print,
):
    """
    Xử lý database VietnamWorks: Lấy Category và SubCategory từ Title và Tags (kết hợp cả hai).
    """
    if not os.path.exists(raw_db_path):
        logger_func(f"LỖI: Không tìm thấy file database tại '{raw_db_path}'.")
        return False

    # Đảm bảo tên file kết quả là *_final.db
    if not output_db_path.endswith("_final.db"):
        base_name = os.path.splitext(output_db_path)[0]
        if base_name.endswith("_processed") or base_name.endswith("_categorized"):
            base_name = os.path.splitext(base_name)[0]
        output_db_path = base_name + "_final.db"

    if os.path.exists(output_db_path):
        os.remove(output_db_path)
        logger_func(f"Đã xóa file database đích cũ: '{output_db_path}'")

    logger_func("=" * 70)
    logger_func("XỬ LÝ DATABASE VIETNAMWORKS")
    logger_func("=" * 70)
    logger_func(
        "[INFO] VietnamWorks: Category và SubCategory sẽ được lấy từ Title và Tags (kết hợp)"
    )

    source_conn = None
    target_conn = None

    try:
        source_conn = sqlite3.connect(raw_db_path)
        source_conn.row_factory = sqlite3.Row
        source_cursor = source_conn.cursor()

        source_cursor.execute("SELECT * FROM jobs")
        all_jobs = source_cursor.fetchall()

        if not all_jobs:
            logger_func("Database nguồn không có dữ liệu để xử lý.")
            return False

        logger_func(f"[INFO] Đọc được {len(all_jobs)} công việc từ database nguồn.")

        target_conn = sqlite3.connect(output_db_path)
        target_cursor = target_conn.cursor()

        logger_func(f"[INFO] Đang tạo database kết quả tại '{output_db_path}'...")
        target_cursor.execute("""
            CREATE TABLE jobs (
                JobID TEXT PRIMARY KEY, Title TEXT, Company TEXT, Salary TEXT,
                Location TEXT, Experience TEXT, PostDate TEXT,
                Category TEXT,
                SubCategory TEXT,
                ProgrammingLanguages TEXT,
                Link TEXT, ScrapeDate TEXT, Source TEXT
            )
        """)

        logger_func("[Bước 1] Đang trích xuất ProgrammingLanguages từ Title và Tags...")
        logger_func(
            "[Bước 2] Đang phân tích Title và Tags để lấy Category và SubCategory..."
        )

        for idx, job in enumerate(all_jobs, 1):
            job_data = dict(job)

            # Bước 1: Trích xuất ProgrammingLanguages từ Title (có thể bổ sung từ Tags nếu cần)
            title_text = job_data.get("Title", "")
            tags_text = job_data.get("Tags", "")

            # Kết hợp Title + Tags để trích xuất công nghệ
            combined_text = f"{title_text} {tags_text}" if tags_text else title_text
            languages = extract_languages_from_title(combined_text, TECHNOLOGY_MAP)
            languages_string = ", ".join(sorted(languages)) if languages else None

            # Bước 2: Lấy Category và SubCategory từ Title và Tags (kết hợp)
            category, subcategory = extract_category_from_title_and_tags_vietnamworks(
                title_text, tags_text
            )

            # Insert vào database đích
            target_cursor.execute(
                """
                INSERT INTO jobs (
                    JobID, Title, Company, Salary, Location, Experience, PostDate,
                    Category, SubCategory, ProgrammingLanguages,
                    Link, ScrapeDate, Source
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    job_data.get("JobID"),
                    job_data.get("Title"),
                    job_data.get("Company"),
                    job_data.get("Salary"),
                    job_data.get("Location"),
                    job_data.get("Experience"),
                    job_data.get("PostDate"),
                    category,
                    subcategory,
                    languages_string,
                    job_data.get("Link"),
                    job_data.get("ScrapeDate"),
                    job_data.get("Source"),
                ),
            )

            if idx % 50 == 0:
                logger_func(f"Đã xử lý {idx}/{len(all_jobs)} công việc...")

        target_conn.commit()
        logger_func(f"[OK] Đã xử lý {len(all_jobs)} công việc.")

        # Export CSV nếu được yêu cầu
        if export_csv:
            if csv_output_dir is None:
                csv_output_dir = (
                    os.path.dirname(output_db_path)
                    if os.path.dirname(output_db_path)
                    else "."
                )

            if not os.path.exists(csv_output_dir):
                os.makedirs(csv_output_dir)
                logger_func(f"Đã tạo thư mục '{csv_output_dir}' để chứa các file CSV.")

            logger_func(
                f"[Export CSV] Đang xuất database sang CSV trong '{csv_output_dir}'..."
            )
            tables_in_db = list_tables(output_db_path)
            if tables_in_db:
                for table in tables_in_db:
                    convert_table_to_csv(
                        output_db_path, table, csv_output_dir, logger_func
                    )
                logger_func("[Export CSV] [OK] Hoàn tất xuất CSV!")
            else:
                logger_func("[Export CSV] [ERROR] Không tìm thấy bảng nào để xuất.")

        logger_func("=" * 70)
        logger_func("[OK] HOÀN TẤT XỬ LÝ DATABASE VIETNAMWORKS!")
        logger_func(f"File kết quả: '{output_db_path}'")
        logger_func("=" * 70)
        return True

    except Exception as e:
        logger_func(f"[ERROR] Đã có lỗi xảy ra: {e}")
        import traceback

        logger_func(traceback.format_exc())
        return False
    finally:
        if source_conn:
            source_conn.close()
        if target_conn:
            target_conn.close()


def process_vietnamworks_db():
    """Xử lý database VietnamWorks"""
    print("\n" + "-" * 70)
    print("XỬ LÝ DATABASE VIETNAMWORKS")
    print("-" * 70)
    print(
        "[INFO] VietnamWorks: Category và SubCategory sẽ được lấy từ Title và Tags (kết hợp)"
    )

    # Tự động tìm file database trong data/db/vietnamworks/
    input_db = find_db_file_in_directory("vietnamworks")

    if input_db:
        print(f"[OK] Tự động tìm thấy database: {input_db}")
    else:
        print("[!] Không tìm thấy database trong data/db/vietnamworks/")
        input_db = get_file_path(
            "Nhap duong dan database VietnamWorks (hoac Enter de bo qua): "
        )
        if not input_db:
            return False

    # Tự động tạo tên output trong cùng thư mục
    base_name = os.path.splitext(os.path.basename(input_db))[0]
    if base_name.endswith("_final"):
        base_name = base_name[:-6]  # Loại bỏ _final nếu có
    output_dir = os.path.dirname(input_db) if os.path.dirname(input_db) else "."
    output_db = os.path.join(output_dir, f"{base_name}_final.db")
    print(f"  → File output: {output_db}")

    success = preprocess_vietnamworks_db(
        raw_db_path=input_db,
        output_db_path=output_db,
        export_csv=False,
        csv_output_dir=None,
    )

    return success


def convert_db_to_csv():
    """Chuyển đổi database sang CSV"""
    print("\n" + "-" * 70)
    print("CHUYỂN ĐỔI DATABASE SANG CSV")
    print("-" * 70)

    db_path = get_file_path("Nhap duong dan database: ")
    if not db_path:
        return False

    output_dir = (
        input("Nhap thu muc xuat CSV (Enter de dung cung thu muc voi database): ")
        .strip()
        .strip("\"'")
    )
    if not output_dir:
        output_dir = os.path.dirname(db_path) if os.path.dirname(db_path) else "."

    tables_in_db = list_tables(db_path)
    if not tables_in_db:
        print(f"[ERROR] Không tìm thấy bảng nào trong database '{db_path}'.")
        return False

    print(
        f"\n[OK] Tìm thấy {len(tables_in_db)} bảng trong database. Bắt đầu chuyển đổi:"
    )
    for table in tables_in_db:
        convert_table_to_csv(db_path, table, output_dir)

    print("\n[OK] Hoàn tất quá trình chuyển đổi!")
    return True


# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("PREPROCESSING DATABASE - XỬ LÝ DATABASE SAU KHI CÀO")
    print("=" * 70)

    while True:
        show_main_menu()
        choice = get_user_choice(
            "Chon mot tuy chon (0-5): ", ["0", "1", "2", "3", "4", "5"]
        )

        if choice == "0":
            print("\nTam biet!")
            sys.exit(0)
        elif choice == "1":
            try:
                process_topcv_db()
            except KeyboardInterrupt:
                print("\n\n[!] Đã hủy bởi người dùng.")
            except Exception as e:
                print(f"\n[ERROR] Đã có lỗi xảy ra: {e}")
        elif choice == "2":
            try:
                process_careerviet_db_menu()
            except KeyboardInterrupt:
                print("\n\n[!] Đã hủy bởi người dùng.")
            except Exception as e:
                print(f"\n[ERROR] Đã có lỗi xảy ra: {e}")
        elif choice == "3":
            try:
                process_vietnamworks_db()
            except KeyboardInterrupt:
                print("\n\n[!] Đã hủy bởi người dùng.")
            except Exception as e:
                print(f"\n[ERROR] Đã có lỗi xảy ra: {e}")
        elif choice == "4":
            try:
                merge_databases_interactive()
            except KeyboardInterrupt:
                print("\n\n[!] Đã hủy bởi người dùng.")
            except Exception as e:
                print(f"\n[ERROR] Đã có lỗi xảy ra: {e}")
        elif choice == "5":
            try:
                convert_db_to_csv()
            except KeyboardInterrupt:
                print("\n\n[!] Đã hủy bởi người dùng.")
            except Exception as e:
                print(f"\n[ERROR] Đã có lỗi xảy ra: {e}")

        # Hỏi có muốn tiếp tục không
        continue_choice = (
            input("\n Nhấn Enter để quay lại menu chính, hoặc 'q' để thoát: ")
            .strip()
            .lower()
        )
        if continue_choice == "q":
            print("\nTam biet!")
            sys.exit(0)
