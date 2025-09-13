import customtkinter as ctk # ใช้ customtkinter แทน tkinter
from PIL import Image, ImageTk # ใช้ PIL สำหรับจัดการรูปภาพ
import os # ใช้ os สำหรับจัดการไฟล์และเส้นทาง
import sqlite3
from tkinter import messagebox,filedialog # ใช้ messagebox สำหรับแสดงกล่องข้อความ
from tkinter import StringVar # ใช้ StringVar สำหรับเก็บค่าตัวแปรที่เปลี่ยนแปลงได้
import tkinter as tk # ใช้ tkinter สำหรับสร้าง GUI
from tkinter import ttk # ใช้ ttk สำหรับสร้าง widget
import datetime
from tkinter import IntVar # ใช้ IntVar สำหรับเก็บค่าตัวแปรที่เป็นจำนวนเต็ม
import io # ใช้ io สำหรับจัดการข้อมูลไบต์
from reportlab.pdfbase import pdfmetrics # ใช้ reportlab สำหรับสร้าง PDF
from reportlab.lib.pagesizes import A4 # ใช้ A4 สำหรับกำหนดขนาดหน้ากระดาษ
from reportlab.pdfbase.ttfonts import TTFont # ใช้ TTFont สำหรับลงทะเบียนฟอนต์ TrueType
from reportlab.pdfgen import canvas # ใช้ canvas สำหรับวาดบน PDF

# ตั้งค่าธีมและการแสดงผล
ctk.set_appearance_mode("light") # โหมดแสง
ctk.set_default_color_theme("blue") # ธีมสีฟ้า

# สร้างหน้าต่างหลักเพียงตัวเดียว
app = ctk.CTk() 
app.geometry("1000x1000")
app.title("Good Night Apartment")

# สร้างหรือเชื่อมต่อกับฐานข้อมูล SQLite
conn = sqlite3.connect("goodnight191.db")
cursor = conn.cursor()

####Database####

# สร้างตารางสำหรับเก็บข้อมูลผู้ใช้
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL,
    password TEXT NOT NULL
)
""")
conn.commit()

## สร้างตารางสำหรับเก็บข้อมูลห้องพัก
cursor.execute("""
CREATE TABLE IF NOT EXISTS rooms (
    room_id INTEGER PRIMARY KEY AUTOINCREMENT,
    room_number TEXT UNIQUE NOT NULL,
    floor INTEGER NOT NULL,
    room_type TEXT NOT NULL,
    status TEXT DEFAULT "ว่าง",
    booker_name TEXT,
    surname TEXT,
    nickname TEXT,
    phone TEXT,
    monthly_rate INTEGER, 
    price INTEGER,        
    slip_image BLOB
)
""")
conn.commit()

# transaction_id เป็น PRIMARY KEY เพื่อให้เก็บหลายรายการในเดือนเดียวได้
cursor.execute("""
CREATE TABLE IF NOT EXISTS my_room (
    transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    room_number TEXT NOT NULL,
    booker_name TEXT,
    surname TEXT,
    nickname TEXT,
    phone TEXT,
    price INTEGER,
    rent INTEGER,
    insurance_fee INTEGER,
    user_photo BLOB,
    review TEXT,
    year INTEGER NOT NULL,
    month INTEGER NOT NULL,
    room_type TEXT,
    rent_current_month REAL,
    water_units REAL,
    water_cost REAL,
    electricity_units REAL,
    electricity_cost REAL,
    total_cost REAL,
    slip_month BLOB,
    created_at TIMESTAMP
)
""")
conn.commit()


#เก็บประวัติของผู้ที่ถูกลบในตาราง
cursor.execute("""
CREATE TABLE IF NOT EXISTS deleted_customer (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    nickname TEXT,
    phone_number TEXT,
    room TEXT,
    price INTEGER,
    review TEXT,
    deleted_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")
conn.commit()

# กำหนดฟอนต์
header_font = ctk.CTkFont(family="FC Minimal Regular", size=30, weight="bold")
subheader_font = ctk.CTkFont(family="FC Minimal Regular", size=20)

#แปลงค่าที่รับเข้ามา (value) ให้เป็นชนิดข้อมูล float อย่างปลอดภัย 
def safe_float(value):
    try:
        return float(value) 
    except (TypeError, ValueError): # ถ้าแปลงไม่ได้ให้คืนค่า 0.0
        return 0.0

def login_user():
    """ฟังก์ชันเข้าสู่ระบบ"""
    username = name_entry.get()
    password = password_entry.get()
    
    # ตรวจสอบจากฐานข้อมูล
    cursor.execute("SELECT * FROM users WHERE username = ? AND password = ?", (username, password))
    result = cursor.fetchone()

    if result:
        global current_user_id
        current_user_id = result[0]
        messagebox.showinfo("เข้าสู่ระบบสำเร็จ", "ยินดีต้อนรับ " + username)
        show_afterlogin_main_frame()
    elif username == "admin" and password == "001":
        messagebox.showinfo("เข้าสู่ระบบสำเร็จ", "สวัสดีคุณ " + username)
        show_admin_frame()
    else:
        messagebox.showerror("ข้อผิดพลาด", "ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง")
        return
      
def open_login_frame():
    """ฟังก์ชันเปิดหน้าเข้าสู่ระบบ"""
    hide_all_frames()
    login_frame.pack(fill="both", expand=True)
    header_frame.pack_forget

def open_register_frame():
    """ฟังก์ชันเปิดหน้าลงทะเบียน"""
    hide_all_frames()
    register_frame.pack(pady=20, padx=20, fill="both", expand=True)

def register_user():
    """ฟังก์ชันสมัครสมาชิก"""
    username = first_name_entry.get()
    password = password_register_entry.get()
    confirm_password = confirm_password_entry.get()

    # ตรวจสอบความยาวของชื่อผู้ใช้
    if len(username) < 5:
        messagebox.showerror("ข้อผิดพลาด", "ชื่อผู้ใช้ต้องมีตัวอักษรอย่างน้อย 5 ตัว")
        return

    # ตรวจสอบความยาวของรหัสผ่าน และตรวจสอบว่าประกอบด้วยตัวอักษรและตัวเลข
    if len(password) < 8 or not any(char.isdigit() for char in password) or not any(char.isalpha() for char in password):
        messagebox.showerror("ข้อผิดพลาด", "รหัสผ่านต้องมีความยาวอย่างน้อย 8 ตัว และต้องมีตัวอักษรและตัวเลข")
        return

    # ตรวจสอบว่ารหัสผ่านและการยืนยันรหัสผ่านตรงกันหรือไม่
    if password != confirm_password:
        messagebox.showerror("ข้อผิดพลาด", "รหัสผ่านไม่ตรงกัน")
        return

    # หากผ่านการตรวจสอบทั้งหมด ให้บันทึกข้อมูลลงฐานข้อมูล
    cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
    conn.commit()
    messagebox.showinfo("สำเร็จ", "ลงทะเบียนสำเร็จแล้ว")
    open_login_frame()

def show_main_frame():
    """ฟังก์ชันสำหรับแสดงเฟรมหน้าหลักก่อนล็อกอินสำเร็จ"""
    hide_all_frames()
    header_frame.pack(fill='x', pady=10)
    main_frame.pack(fill="both", expand=True)
    footer_frame.pack(fill='x', pady=10)
    login_button.pack(side="right", padx=10)
    header_after_frame.pack_forget
    
def show_afterlogin_main_frame():
    """ฟังก์ชันสำหรับแสดงเฟรมหน้าหลักหลังล็อคอิน"""
    hide_all_frames()
    header_after_frame.pack(fill='x', pady=10)
    main_after_frame.pack(fill="both", expand=True)
    footer_frame.pack(fill='x', pady=10)

def logout_user():
    """ฟังก์ชันออกจากระบบ"""
    hide_all_frames()
    header_frame.pack(fill='x', pady=10)
    login_button.pack(side="right", padx=20)
    main_frame.pack(fill="both", expand=True)
    footer_frame.pack(fill='x', pady=10)
    # ซ่อนปุ่ม "ห้องพักของฉัน" และ "ออกจากระบบ"
    my_room_button.pack_forget()
    logout_button.pack_forget()

def show_about_frame():
    """ฟังก์ชันabout""" 
    hide_all_frames()  # ซ่อนหน้าอื่นๆ about
    header_after_frame.pack(fill='x', pady=10)
    about_frame.pack(fill="both", expand=True)  # แสดงหน้าผู้จัดทำ

def show_about_after_frame():
    """ฟังก์ชันaboutหลังเข้าระบบ""" 
    hide_all_frames()  # ซ่อนหน้าอื่นๆ
    header_after_frame.pack(fill='x', pady=10)
    about_after_frame.pack(fill="both", expand=True)

# สร้าง Header ก่อนเข้าระบบ
header_frame = ctk.CTkFrame(app, fg_color="#F0F0F0", corner_radius=0)
header_frame.pack(fill='x', pady=10)

header_label = ctk.CTkLabel(header_frame, text="Good Night Apartment", font=header_font)
header_label.pack(side="left", padx=20)
# ปุ่มใน Header
about_frame = ctk.CTkButton(header_frame, text="about", font=ctk.CTkFont(family="FC Minimal Regular", size=30), fg_color="#AAC5D6", text_color="black",command=show_about_frame)
about_frame.pack(side="right", padx=20)

login_button = ctk.CTkButton(header_frame, text="สมัครสมาชิก / เข้าสู่ระบบ", font=ctk.CTkFont(family="FC Minimal Regular", size=30), fg_color="#AAC5D6", text_color="black", command=open_login_frame)
login_button.pack(side="right", padx=20)

logout_button = ctk.CTkButton(header_frame, text="ออกจากระบบ", font=ctk.CTkFont(family="FC Minimal Regular", size=30), fg_color="#AAC5D6", text_color="black", command=logout_user)


# กำหนดฟอนต์ หน้าหลักเข้าระบบ
header_after_font = ctk.CTkFont(family="FC Minimal Regular", size=30, weight="bold")
subheader_after_font = ctk.CTkFont(family="FC Minimal Regular", size=20)

# สร้าง Header หลังเข้าระบบ User
header_after_frame = ctk.CTkFrame(app, fg_color="#F0F0F0", corner_radius=0, height=10)
header_after_frame.pack(fill='x', pady=5)

header_after_label = ctk.CTkLabel(header_after_frame, text=" welcome to Good Night Apartment", font=header_after_font)
header_after_label.pack(side="left", padx=10)
# # ปุ่มใน Header
about_after_frame = ctk.CTkButton(header_after_frame, text="about", font=ctk.CTkFont(family="FC Minimal Regular", size=30), fg_color="#AAC5D6", text_color="black",command=show_about_after_frame)
about_after_frame.pack(side="right", padx=20)

logout_after_button = ctk.CTkButton(header_after_frame, text="ออกจากระบบ", font=ctk.CTkFont(family="FC Minimal Regular", size=30), fg_color="#AAC5D6", text_color="black", command=logout_user)
logout_after_button.pack(side="right", padx=10)


# หน้าแรกก่อนเข้าระบบ
main_frame = ctk.CTkFrame(app,fg_color="#1c3470")
main_frame.pack(fill="both", expand=True)


background_img = Image.open(r"D:\Python\\pic//bg2-7.png")
background_img = background_img.resize((2000, 1000), Image.LANCZOS)
background = ImageTk.PhotoImage(background_img)

background_label = ctk.CTkLabel(main_frame, image=background, text="")
background_label.place(x=0, y=0, relwidth=1, relheight=1)

btn_type_room = ctk.CTkButton(main_frame, text="Type ห้อง", font=("FC Minimal Regular", 40), fg_color="#041643", text_color="white",corner_radius = 50,width=500 , height=100)
btn_type_room.pack(pady=(100, 50))

btn_insurance = ctk.CTkButton(main_frame, text="ประกันหอ", font=("FC Minimal Regular", 40), fg_color="#041643", text_color="white",corner_radius = 50,width=500, height=100)
btn_insurance.pack(pady=50)

btn_reserve = ctk.CTkButton(main_frame, text="เช็คห้องว่าง/จองห้องพัก", font=("FC Minimal Regular",40 ), fg_color="#041643", text_color="white",corner_radius = 50,width=500,height=100)
btn_reserve.pack(pady=50)

# Footer (หน้าแรก)
footer_frame = ctk.CTkFrame(app,fg_color="#f0f0f0")
footer_frame.pack(fill='x', pady=10)

footer_label = ctk.CTkLabel(footer_frame, text="Good Night Apartment สามารถติดต่อได้ที่เบอร์ 088-5757186", font=ctk.CTkFont(family="FC Minimal Regular", size=24),fg_color="#f0f0f0")
footer_label.pack()

# สร้าง Frame สำหรับก่อนเข้าสู่ระบบ
login_frame = ctk.CTkFrame(app,fg_color="#1c3470")
login_frame.pack(fill="both", expand=True)

background_img = Image.open(r"D:\Python\\pic//bg2-7.png")
background_img = background_img.resize((2000, 1000), Image.LANCZOS)
background = ImageTk.PhotoImage(background_img)

background_label = ctk.CTkLabel(login_frame, image=background, text="")
background_label.place(x=0, y=0, relwidth=1, relheight=1)

# # สร้าง Frame Header หน้า login 
header_login_frame = ctk.CTkFrame(app)

# วางข้อความ "เข้าสู่ระบบ"
app_label = ctk.CTkLabel(login_frame, text="เข้าสู่ระบบ", font=("FC Minimal Regular", 50), text_color="white")
app_label.pack(pady=15)

name_entry = ctk.CTkEntry(login_frame, placeholder_text="ชื่อผู้ใช้",font=("FC Minimal Regular", 35), fg_color="white", text_color="black",width=300)
name_entry.pack(pady=20)

password_entry = ctk.CTkEntry(login_frame, placeholder_text="รหัสผ่าน", show="*",font=("FC Minimal Regular", 35), fg_color="white", text_color="black",width=300)
password_entry.pack(pady=25)

login_button_frame = ctk.CTkButton(login_frame, text="ยืนยัน", command=login_user,font=("FC Minimal Regular", 35), fg_color="white", text_color="black",width=300)
login_button_frame.pack(pady=30)

register_button_frame = ctk.CTkButton(login_frame, text="ลงทะเบียนบัญชีใหม่", command=open_register_frame,font=("FC Minimal Regular", 35), fg_color="white", text_color="black",width=300)
register_button_frame.pack(pady=35)


# ปุ่มย้อนกลับไปยังหน้าแรก
btn_back = ctk.CTkButton(login_frame, text="ย้อนกลับ", compound="left",fg_color = "white",font=("FC Minimal Regular", 36), text_color="black" , command=logout_user ,corner_radius = 0,width=300)
btn_back.pack(side="bottom", pady=20)


# สร้าง Frame สำหรับการสมัครสมาชิก
register_frame = ctk.CTkFrame(app,fg_color="#1c3470")
register_label = ctk.CTkLabel(register_frame, text="ลงทะเบียนบัญชีใหม่", font=("FC Minimal Regular", 50),text_color="white")
register_label.pack(pady=15)

first_name_entry = ctk.CTkEntry(register_frame, placeholder_text="ชื่อผู้ใช้",font=("FC Minimal Regular", 35), fg_color="white", text_color="black",width=300)
first_name_entry.pack(pady=20)

password_register_entry = ctk.CTkEntry(register_frame, placeholder_text="รหัสผ่าน", show="*",font=("FC Minimal Regular", 35), fg_color="white", text_color="black",width=300)
password_register_entry.pack(pady=20)

confirm_password_entry = ctk.CTkEntry(register_frame, placeholder_text="ยืนยันรหัสผ่าน", show="*",font=("FC Minimal Regular", 35), fg_color="white", text_color="black",width=300)
confirm_password_entry.pack(pady=20)

register_submit_button = ctk.CTkButton(register_frame, text="ลงทะเบียน", command=register_user,font=("FC Minimal Regular", 35), fg_color="white", text_color="black",width=300)
register_submit_button.pack(pady=20)

back_button = ctk.CTkButton(register_frame, text="กลับสู่หน้าเข้าสู่ระบบ", command=open_login_frame, fg_color="white",font=("FC Minimal Regular", 35), text_color="black",width=300)
back_button.pack(pady=20)

# สร้าง Fream หลังผู้ใช้เข้าสู่ระบบ
main_after_frame = ctk.CTkFrame(app,fg_color="#1c3470", width=1800, height=1080)
main_after_frame.pack(fill="both", expand=True)
header_after_frame.pack(fill='x', pady=10)

background_after_img = Image.open(r"D:\Python\\pic//bg2-7.png")
background_after_img = background_after_img.resize((2000, 1000), Image.LANCZOS)
background_after = ImageTk.PhotoImage(background_after_img)

background_after_label = ctk.CTkLabel(main_after_frame, image=background_after, text="")
background_after_label.place(x=0, y=0, relwidth=1, relheight=1)

def open_type_room_selection():
    """ฟังก์ชันเปิดหน้าเลือกประเภทห้องพัก"""
    hide_all_frames()
    header_after_frame.pack(fill='x', pady=10)
    type_selection_frame.pack(fill="both", expand=True)
btn_type_after_room = ctk.CTkButton(main_after_frame, text="Type ห้อง", font=("FC Minimal Regular", 36), fg_color="#041643", text_color="white", command=open_type_room_selection,corner_radius = 50,width=500 , height=100)
# ปุ่มสำหรับเลือกประเภทห้องพักหลังจากเข้าสู่ระบบ
btn_type_after_room.pack(pady=(100, 50))

def show_insurance_frame():
    """ฟังก์ชันเปิดหน้าแสดงรายละเอียดประกันหอ"""
    hide_all_frames()  # ซ่อนหน้าอื่นๆ
    header_after_frame.pack(fill='x', pady=10)
    insurance_frame.pack(fill="both", expand=True)  # แสดงหน้าประกันหอ

btn_insurance_after = ctk.CTkButton(main_after_frame, text="ประกันหอ", font=("FC Minimal Regular", 36), fg_color="#041643", text_color="white" , command=show_insurance_frame,corner_radius = 50,width=500 , height=100)
btn_insurance_after.pack(pady=50)

def open_floor_room_selection():
    """ฟังก์ชันเปิดหน้าเลือกชั้นห้องพัก"""
    hide_all_frames()
    header_after_frame.pack(fill='x', pady=10)
    floor_selection_frame.pack(fill="both", expand=True)

btn_reserve_after = ctk.CTkButton(main_after_frame, text="เช็คห้องว่าง/จองห้องพัก", font=("FC Minimal Regular",36 ), fg_color="#041643", text_color="white", command=open_floor_room_selection,corner_radius = 50,width=500 , height=100)
btn_reserve_after.pack(pady=50)

def open_type_a_details():
    """ฟังก์ชันเปิดหน้ารายละเอียด Type A"""
    hide_all_frames()
    header_after_frame.pack(fill='x', pady=10)
    type_a_frame.pack(fill="both", expand=True)

def open_type_b_details():
    """รายละเอียด Type B"""
    hide_all_frames()
    header_after_frame.pack(fill='x', pady=10)
    type_b_frame.pack(fill="both", expand=True)

# ฟังก์ชันเปิดรายละเอียดชั้นที่เลือก
def open_floor_details(floor):
    hide_all_frames()
    header_after_frame.pack(fill='x', pady=10)
    selected_floor.set(f"ชั้น {floor}")
    header_after_frame.pack(fill='x', pady=10)
    if floor == 2:
        refresh_rooms(floor_a_frame, floor)
        room_type.set("Type A เตียงเล็ก (3.5 ฟุต)")
        floor_a_frame.pack(fill="both", expand=True)
    elif floor == 3:
        refresh_rooms(floor_b_frame, floor)
        room_type.set("Type A เตียงใหญ่ (5 ฟุต)")
        floor_b_frame.pack(fill="both", expand=True)
    elif floor == 4:
        refresh_rooms(floor_c_frame, floor)
        room_type.set("Type B เตียงเล็ก (3.5 ฟุต)")
        floor_c_frame.pack(fill="both", expand=True)
    elif floor == 5:
        refresh_rooms(floor_d_frame, floor)
        room_type.set("Type B เตียงใหญ่ (5 ฟุต)")
        floor_d_frame.pack(fill="both", expand=True)

def back_to_type_selection():
    """ฟังก์ชันกลับไปยังหน้าเลือก Type ห้อง"""
    hide_all_frames()
    header_after_frame.pack(fill='x', pady=10)
    type_selection_frame.pack(fill="both", expand=True)

# สร้าง Frame เลือก Type ห้อง
type_selection_frame = ctk.CTkFrame(app,fg_color="#1c3470")

room_a_img = Image.open(r"D:\Python\\pic//typeA.jpg")
room_a_img = room_a_img.resize((400, 300), Image.LANCZOS)
room_a_photo = ImageTk.PhotoImage(room_a_img)
label_text = "Type A\n \n(1 ห้องนอน)"
font_style = ("FC Minimal Regular", 25)
label_room_a = ctk.CTkButton(type_selection_frame, text=label_text, image=room_a_photo, font=font_style, fg_color="#AAC5D6", text_color="black", command=open_type_a_details)
label_room_a.pack(side="top", padx=20, pady=60)

room_b_img = Image.open(r"D:\Python\\pic//typeB.jpg")
room_b_img = room_b_img.resize((400, 300), Image.LANCZOS)
room_b_photo = ImageTk.PhotoImage(room_b_img)
label_text_B = "Type B\n \n(2 ห้องนอน)"
label_room_b = ctk.CTkButton(type_selection_frame, text=label_text_B, image=room_b_photo, font=font_style, fg_color="#AAC5D6", text_color="black", command=open_type_b_details)
label_room_b.pack(side="top", padx=20, pady=20)

# ปุ่มย้อนกลับไปยังหน้าแรก
btn_back = ctk.CTkButton(type_selection_frame, text="ย้อนกลับ", command=show_afterlogin_main_frame, font=("FC Minimal Regular", 20), fg_color="black", text_color="white",corner_radius = 10,width=150 , height=35)
btn_back.pack(side="bottom", pady=10, expand=True)

# สร้าง Frame Type ห้อง Type A
type_a_frame = ctk.CTkFrame(app,fg_color="#1c3470")

header_label_type_a = ctk.CTkLabel(type_a_frame, text="Type A", font=header_font , text_color="white")
header_label_type_a.pack(side="top", padx=20, pady=10)

content_frame = ctk.CTkFrame(type_a_frame, fg_color="#E0E0E0", corner_radius=10)
content_frame.pack(padx=20, pady=10, fill="both", expand=True)

# แสดงรูปภาพห้องพัก 2 ห้อง
room_a1_img = Image.open(r"D:\Python\\pic//typeA.jpg")
room_a1_img = room_a1_img.resize((600, 600), Image.LANCZOS)
room_a1_photo = ImageTk.PhotoImage(room_a1_img)

room_a1_label = ctk.CTkLabel(content_frame, text="เตียงเดี่ยวเล็ก\nราคาต่อเดือน 6,500 บาท", image=room_a1_photo, compound="top", font=ctk.CTkFont(family="FC Minimal Regular", size=24))
room_a1_label.image = room_a1_photo
room_a1_label.grid(row=0, column=0, padx=20, pady=20)

room_a2_img = Image.open("D:\Python\\pic//typeA_2.jpg")
room_a2_img = room_a2_img.resize((600, 600), Image.LANCZOS)
room_a2_photo = ImageTk.PhotoImage(room_a2_img)

room_a2_label = ctk.CTkLabel(content_frame, text="เตียงเดี่ยวใหญ่\nราคาต่อเดือน 7,000 บาท", image=room_a2_photo, compound="top", font=ctk.CTkFont(family="FC Minimal Regular", size=24))
room_a2_label.image = room_a2_photo
room_a2_label.grid(row=0, column=1, padx=20, pady=20)

# กล่องข้อความแสดงสิ่งอำนวยความสะดวกในห้อง
facility_frame = ctk.CTkFrame(content_frame, fg_color="#FFFFFF", corner_radius=20, width=250, height=500)
facility_frame.grid(row=0, column=2, padx=20, pady=20, sticky="n")
facility_frame.pack_propagate(False)

facility_label = ctk.CTkLabel(facility_frame, text="สิ่งอำนวยความสะดวก", font=ctk.CTkFont(family="FC Minimal Regular", size=24, weight="bold"))
facility_label.pack(pady=(10, 5))

facility_text = """
ห้องนอนแยก 1 ห้อง\n
- เตียงขนาด 3.5 / 5 ฟุต\n
- แอร์ 2 ตัว\n
- 1 ตู้เสื้อผ้า 1 โต๊ะเครื่องแป้ง\n
- โซฟา\n
- เครื่องทำน้ำอุ่น\n
- ตู้เย็น
"""
facility_content = ctk.CTkLabel(facility_frame, text=facility_text, font=ctk.CTkFont(family="FC Minimal Regular", size=20), justify="left")
facility_content.pack(padx=10, pady=5)
# ปุ่มย้อนกลับไปยังหน้าเลือก Type ห้อง
btn_back = ctk.CTkButton(type_a_frame, text="ย้อนกลับ", command=back_to_type_selection, font=("FC Minimal Regular", 20), fg_color="black", text_color="white",corner_radius = 10,width=150 , height=35)
btn_back.pack(side="bottom", pady=20)
# Frame Type B
type_b_frame = ctk.CTkFrame(app,fg_color="#1c3470")

header_label_type_b = ctk.CTkLabel(type_b_frame, text="Type B", font=header_font, text_color="white")
header_label_type_b.pack(side="top", padx=20, pady=10)

content_frame = ctk.CTkFrame(type_b_frame, fg_color="#E0E0E0", corner_radius=10)
content_frame.pack(padx=20, pady=10, fill="both", expand=True)

room_b2_img = Image.open("D:\Python\\pic//typeB_2.jpg")
room_b2_img = room_b2_img.resize((600, 600), Image.LANCZOS)
room_b2_photo = ImageTk.PhotoImage(room_b2_img)

room_b2_label = ctk.CTkLabel(content_frame, text="เตียงเดี่ยวขนาดเล็ก\nราคาต่อเดือน 9,000 บาท", image=room_b2_photo, compound="top", font=ctk.CTkFont(family="FC Minimal Regular", size=24))
room_b2_label.image = room_b2_photo
room_b2_label.grid(row=0, column=0, padx=20, pady=20)

room_b1_img = Image.open("D:\Python\\pic//typeB_1.jpg")
room_b1_img = room_b1_img.resize((600, 600), Image.LANCZOS)
room_b1_photo = ImageTk.PhotoImage(room_b1_img)

room_b1_label = ctk.CTkLabel(content_frame, text="เตียงเดี่ยวขนาดใหญ่\nราคาต่อเดือน 10,000 บาท", image=room_b1_photo, compound="top", font=ctk.CTkFont(family="FC Minimal Regular", size=24))
room_b1_label.image = room_b1_photo
room_b1_label.grid( row=0, column=1, padx=20, pady=20)

# กล่องข้อความแสดงสิ่งอำนวยความสะดวกในห้อง
facility_frame = ctk.CTkFrame(content_frame, fg_color="#FFFFFF", corner_radius=20, width=250, height=500)
facility_frame.grid(row=0, column=2, padx=20, pady=20, sticky="n")
facility_frame.pack_propagate(False)

facility_label = ctk.CTkLabel(facility_frame, text="สิ่งอำนวยความสะดวก", font=ctk.CTkFont(family="FC Minimal Regular", size=24, weight="bold"))
facility_label.pack(pady=(10, 5))

facility_text = """
ห้องนอกแยก 2 ห้อง\n
- เตียงขนาด 3.5 / 5 ฟุต\n
- แอร์ 3 ตัว\n
- 2 ตู้เสื้อผ้า 2 โต๊ะเครื่องแป้ง\n
- โซฟา\n
- เครื่องทำน้ำอุ่น\n
- ตู้เย็น\n
- ครัว
"""
facility_content = ctk.CTkLabel(facility_frame, text=facility_text, font=ctk.CTkFont(family="FC Minimal Regular", size=20), justify="left")
facility_content.pack(padx=10, pady=5)

# ปุ่มย้อนกลับไปยังหน้าเลือก Type ห้อง
btn_back = ctk.CTkButton(type_b_frame, text="ย้อนกลับ", font=("FC Minimal Regular", 20), fg_color="black", text_color="white", command=back_to_type_selection,corner_radius = 10,width=150 , height=35)
btn_back.pack(side="bottom", pady=20)


##ฟังก์ชันจองห้องพัก
def check_room(room_number):
    """ฟังก์ชันตรวจสอบสถานะห้องพักในฐานข้อมูล"""
    cursor.execute("SELECT status FROM rooms WHERE room_number = ?", (room_number,))
    return cursor.fetchone()
# ฟังก์ชันเปิดหน้าจองห้องพัก
def open_booking_page(room_number, floor, room_type_str, status):
    """[แก้ไข] เปิดหน้าเพื่อจองห้องพักและตั้งค่าเริ่มต้นให้ถูกต้อง"""
    room_status = check_room(room_number)
    
    if room_status and room_status[0] == "ไม่ว่าง":
        messagebox.showinfo("ห้องไม่ว่าง", "ห้องนี้ถูกจองแล้ว")
        return
    
    # ล้างข้อมูลเก่าใน Entry widgets
    name_booking_entry.delete(0, 'end')
    surname_booking_entry.delete(0, 'end')
    nickname_entry.delete(0, 'end')
    phone_entry.delete(0, 'end')
    result_label.configure(text="ราคาที่ต้องจ่าย: ")

    # ตั้งค่าเริ่มต้นสำหรับตัวแปรต่างๆ
    selected_room_number.set(room_number)
    selected_room.set(f"ห้อง {room_number} ชั้น {floor} ({room_type_str})")
    
    # ตั้งค่าเริ่มต้นให้ Dropdown ของชั้นและสัญญาโดยอัตโนมัติ
    floor_var.set(f"ชั้น {floor}")
    insurance_var.set("สัญญา 6 เดือน") # ตั้งเป็นค่าเริ่มต้นที่ใช้บ่อย
    
    hide_all_frames()
    header_after_frame.pack(fill='x', pady=10)
    booking_frame.pack(fill="both", expand=True)

# สร้างหน้าแสดงรายละเอียดประกันหอ
insurance_frame = ctk.CTkFrame(app)

# หัวข้อประกันหอ
insurance_header_label = ctk.CTkLabel(insurance_frame, text="รายละเอียดประกันหอพัก", font=("FC Minimal Regular", 30, "bold"),text_color="black")
insurance_header_label.pack(pady=10)
   
# สร้าง frame สำหรับจัดวาง ให้แสดงในแนวนอน
type_frame = ctk.CTkFrame(insurance_frame)  # ใช้ frame สำหรับจัดการวางในแนวนอน

# ประกันหอพัก
dorm_img = Image.open(r"D:\\Python\\pic\\pk1.png")
dorm_img = dorm_img.resize((1300, 750), Image.LANCZOS)  # ปรับขนาดภาพให้ใหญ่ขึ้น
dorm_photo = ImageTk.PhotoImage(dorm_img)

 # สร้าง label เพื่อแสดงภาพ
dorm_label = ctk.CTkLabel(insurance_frame, image=dorm_photo, text="")  # ใช้แค่ภาพ
dorm_label.image = dorm_photo  # เก็บการอ้างอิงไว้
dorm_label.pack(side="top", padx=100, pady=10)  # แสดง label

# ปุ่มย้อนกลับไปยังหน้าแรก
back_button = ctk.CTkButton(insurance_frame, text="ย้อนกลับ", command=show_afterlogin_main_frame, font=("FC Minimal Regular", 20), fg_color="black", text_color="white")
back_button.pack(side="bottom", pady=10)

# about
about_frame = ctk.CTkFrame(app,fg_color="white", width=1800, height=1080)
about_frame.pack(fill="both", expand=True)
 #โหลดภาพสำหรับ About
about_img = Image.open(r"D:\\Python\\pic\\about3.png")
about_img = about_img.resize((1800, 1080), Image.LANCZOS)  # ปรับขนาดภาพให้เต็มหน้าจอ
about_photo = ImageTk.PhotoImage(about_img)

# แสดงภาพเป็น Background
about_header_label = ctk.CTkLabel(about_frame,image=about_photo, text="")
about_header_label.place(relx=0, rely=0, relwidth=1, relheight=1)  # วางภาพให้เต็มหน้าจอ

# ปุ่มย้อนกลับ
back_button = ctk.CTkButton(about_frame,text="ย้อนกลับ",command=logout_user,font=("FC Minimal Regular", 20),fg_color="black",text_color="white",width=120,height=40)
back_button.place(relx=0.01, rely=0.9) 


# about หลังlogin
about_after_frame = ctk.CTkFrame(app,fg_color="white", width=1800, height=1080)
about_after_frame.pack(fill="both", expand=True)
 #โหลดภาพสำหรับ About หน้าหลังล็อคอิน
about_after_img = Image.open(r"D:\\Python\\pic\\about3.png")
about_after_img = about_after_img.resize((1800, 1080), Image.LANCZOS)  # ปรับขนาดภาพให้เต็มหน้าจอ
about_after_photo = ImageTk.PhotoImage(about_after_img)
back_button = ctk.CTkButton(about_after_frame, text="ย้อนกลับ", command=show_afterlogin_main_frame, font=("FC Minimal Regular", 20), fg_color="black", text_color="white")
# แสดงภาพเป็น Background
about_header_label = ctk.CTkLabel(about_after_frame,image=about_after_photo, text="")
about_header_label.place(relx=0, rely=0, relwidth=1, relheight=1)  # วางภาพให้เต็มหน้าจอ

# ปุ่มย้อนกลับ
back_button = ctk.CTkButton(about_after_frame,text="ย้อนกลับ",command=show_afterlogin_main_frame,font=("FC Minimal Regular", 20),fg_color="black",text_color="white",width=120,height=40)
back_button.place(relx=0.01, rely=0.9) 


### ฟังก์ชันเกี่ยวกับการจองห้องพัก#######
def refresh_rooms(floor_frame, floor):
    """รีเฟรชห้องพักจากฐานข้อมูลและส่ง 'floor' ไปด้วย"""
    for widget in floor_frame.winfo_children(): # ลบ widget เก่า
        widget.destroy() 

    # [แก้ไข] เพิ่มการดึงข้อมูล floor และ monthly_rate
    cursor.execute("SELECT room_number, room_type, status, monthly_rate, floor FROM rooms WHERE floor = ?", (floor,)) 
    rooms = cursor.fetchall()

    columns = 4  # กำหนดจำนวนคอลัมน์ที่ต้องการแสดง
    for index, (room_number, room_type_str, status, monthly_rate, floor_num) in enumerate(rooms): 
        row = index // columns
        col = index % columns   
        
        # สร้างปุ่มสำหรับห้องพัก
        room_button = ctk.CTkButton(
            floor_frame,
            text=f"ห้อง {room_number}\n{room_type_str}\nสถานะ: {status}",
            fg_color="black" if status == "ไม่ว่าง" else "green", # ทำให้ปุ่มสีต่างกัน
            text_color="white",
            # ส่งพารามิเตอร์ให้ครบ
            command=lambda rn=room_number, rt=room_type_str, f=floor_num, s=status: open_booking_page(rn, f, rt, s)
        )
        room_button.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")
        
    for i in range((len(rooms) + columns - 1) // columns):
        floor_frame.grid_rowconfigure(i, weight=1)
    for j in range(columns):
        floor_frame.grid_columnconfigure(j, weight=1)
        
    back_button = ctk.CTkButton(floor_frame, text="กลับ", command=open_floor_room_selection)
    back_button.grid(row=(len(rooms) + columns - 1) // columns + 1, columnspan=columns, pady=10) # ปุ่มกลับ++++++


def calculate_price():
    """ คำนวณราคาที่ต้องจ่ายตามชั้นและสัญญา """
    global price, insurance_fee, rent, room_price_per_month
    
    try:
        room_number = selected_room.get().split()[1] # ดึงหมายเลขห้องจาก selected_room
        selected_floor_str = floor_var.get() # ดึงชั้นที่เลือกจาก dropdown
        selected_contract = insurance_var.get() # ดึงสัญญาที่เลือกจาก dropdown

        if not selected_floor_str or not selected_contract:
            messagebox.showerror("ข้อมูลไม่ครบ", "กรุณาเลือกชั้นและสัญญาก่อนสรุปราคา")
            return

        floor = int(selected_floor_str.replace("ชั้น ", ""))

        conn_calc = sqlite3.connect("goodnight191.db")
        cursor_calc = conn_calc.cursor()
        cursor_calc.execute("SELECT monthly_rate FROM rooms WHERE room_number = ?", (room_number,))
        result = cursor_calc.fetchone()
        conn_calc.close()

        if not result or result[0] is None:
            messagebox.showerror("ข้อผิดพลาด", f"ไม่พบข้อมูล 'ราคาต่อเดือน' ของห้อง {room_number}\nกรุณาตั้งค่าที่หน้า 'เพิ่มห้องพัก'")
            return
            
        room_price_per_month = result[0]
        
        if floor in [2, 3]:
            if selected_contract == "สัญญา 3 เดือน": insurance_fee, rent = 6000, 3
            elif selected_contract == "สัญญา 6 เดือน": insurance_fee, rent = 5000, 6
            elif selected_contract == "สัญญา 12 เดือน": insurance_fee, rent = 4000, 12
            else: messagebox.showerror("ข้อผิดพลาด", "โปรดเลือกระยะเวลาสัญญา"); return
        elif floor in [4, 5]:
            if selected_contract == "สัญญา 3 เดือน": insurance_fee, rent = 8000, 3
            elif selected_contract == "สัญญา 6 เดือน": insurance_fee, rent = 7000, 6
            elif selected_contract == "สัญญา 12 เดือน": insurance_fee, rent = 6000, 12
            else: messagebox.showerror("ข้อผิดพลาด", "โปรดเลือกระยะเวลาสัญญา"); return
        else:
            messagebox.showerror("ข้อผิดพลาด", "ชั้นที่เลือกไม่ถูกต้อง"); return

        total_rent_for_contract = room_price_per_month * rent
        price = total_rent_for_contract + insurance_fee 

        result_label.configure(text=f"ราคาที่ต้องจ่าย ({room_price_per_month}x{rent} + {insurance_fee}): {price:,.2f} บาท")
    
    except IndexError:
        messagebox.showerror("ข้อผิดพลาด", "ไม่สามารถดึงข้อมูลห้องได้ กรุณาลองใหม่อีกครั้ง")
    except Exception as e:
        messagebox.showerror("เกิดข้อผิดพลาด", str(e))


# ฟังก์ชั่นยืนยันการจอง(สุดท้ายก่อนขึ้นสลิป)
def confirm_booking():
    """ยืนยันการจองและบันทึกข้อมูลลง DB"""
    try:
        # [แก้ไข] เรียกใช้ calculate_price เพื่อให้แน่ใจว่าค่าถูกต้องก่อนยืนยัน
        calculate_price()
        
        room_number = selected_room.get().split()[1]
        room_type_str = ' '.join(selected_room.get().split('(')[1:]).replace(')', '')
        booker_name = name_booking_entry.get()
        surname = surname_booking_entry.get()
        nickname = nickname_entry.get()
        phone = phone_entry.get()

        if not all([room_number, booker_name, surname, phone, insurance_var.get(), floor_var.get()]):
            messagebox.showerror("ข้อผิดพลาด", "กรุณากรอกข้อมูลและเลือกให้ครบถ้วน!")
            return

        confirm = messagebox.askyesno("ยืนยันการจอง", f"คุณต้องการจองห้อง {room_number} ใช่หรือไม่?\nราคารวมที่ต้องชำระ: {price:,.2f} บาท")
        if confirm:
            cursor.execute("""
                UPDATE rooms 
                SET status = ?, booker_name = ?, surname = ?, nickname = ?, phone = ?, price = ?
                WHERE room_number = ?
            """, ("ไม่ว่าง", booker_name, surname, nickname, phone, price, room_number))

            now = datetime.datetime.now()
            cursor.execute("""
                INSERT INTO my_room (
                    user_id, room_number, booker_name, surname, nickname, phone,
                    price, rent, insurance_fee,
                    user_photo, review,
                    year, month, room_type,
                    rent_current_month,
                    water_units, water_cost, electricity_units, electricity_cost,
                    total_cost, slip_month, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?)
            """, (
                current_user_id, room_number, booker_name, surname, nickname, phone,
                price, rent, insurance_fee,
                now.year, now.month, room_type_str,
                room_price_per_month,
                0, 0, 0, 0,
                price,
                datetime.datetime.now()
            ))
            conn.commit()
            
            floor = int(room_number[0])
            frame_map = {2: floor_a_frame, 3: floor_b_frame, 4: floor_c_frame, 5: floor_d_frame}
            if floor in frame_map:
                refresh_rooms(frame_map[floor], floor)

            generate_slip()
        else:
            messagebox.showinfo("ยกเลิก", "การจองห้องถูกยกเลิก")
    except Exception as e:
        messagebox.showerror("ข้อผิดพลาดในการจอง", f"เกิดข้อผิดพลาด: {str(e)}")

def run_confirm_then_enable_upload():
    global upload_slip_button
    confirm_booking()
    if upload_slip_button:
        upload_slip_button.configure(state="normal")
        messagebox.showinfo("ถัดไป", "กรุณาอัปโหลดสลิปการชำระเงินของคุณ")


# ฟังก์ชันแสดงข้อความยืนยันการจอง
def message_confirm_booking():
    # แสดง messagebox ยืนยันการจอง
    response = messagebox.askyesno("ยืนยันการจอง", "คุณต้องการยืนยันการจองห้องนี้หรือไม่?")
    header_after_frame.pack(fill='x', pady=10)

    if response:  # ถ้าเลือก 'Yes'
        show_payment_frame()  # ไปที่หน้า payment
    else:  # ถ้าเลือก 'No'
        booking_frame()  # กลับไปที่หน้า booking_frame

# ฟังก์ชันที่ไปหน้า Payment
def show_payment_frame():
    hide_all_frames()
    header_after_frame.pack(fill='x', pady=10)
    slip_image_label.configure(text=f"ราคาที่คุณต้องจ่าย: {price} บาท")
    payment_frame.pack(fill="both", expand=True)  # แสดงหน้าจ่ายเงิน
    booking_frame.pack_forget()  # ซ่อนหน้าจองห้อง

# ฟังก์ชันอัปโหลดสลิป
def upload_slip(room_number):
    file_path = filedialog.askopenfilename(filetypes=[("Image files", "*.jpg;*.jpeg;*.png")])
    if file_path:
        try:
            with open(file_path, "rb") as file: # เปิดไฟล์ในโหมดอ่านไบนารี
                img_data = file.read() # อ่านข้อมูลไบนารีของภาพ

            # เก็บสลิปตอนจองห้องในตาราง rooms เท่านั้น
            cursor.execute(
                "UPDATE rooms SET slip_image = ? WHERE room_number = ?",
                (img_data, room_number)
            )
            conn.commit()

            messagebox.showinfo("สำเร็จ", "อัปโหลดสลิปการจองสำเร็จแล้ว!")

        except Exception as e:
            messagebox.showerror("ผิดพลาด", f"เกิดข้อผิดพลาด: {str(e)}")
    else:
        messagebox.showwarning("ไม่มีไฟล์", "กรุณาเลือกไฟล์สลิปก่อนอัปโหลด")

        
def generate_slip():
    """แสดงสลิปการจองห้องพัก"""
    # ดึงข้อมูลจากหน้า booking_frame
    name = name_booking_entry.get()
    surname = surname_booking_entry.get()
    nickname = nickname_entry.get()
    phone = phone_entry.get()
    selected_floor = floor_var.get()
    selected_contract = insurance_var.get()

    # ตรวจสอบว่าข้อมูลครบถ้วนหรือไม่
    if not (name and surname and nickname and phone and selected_floor and selected_contract):
        messagebox.showerror("ข้อผิดพลาด", "กรุณากรอกข้อมูลให้ครบถ้วน!")
        return

    # คำนวณราคา
    calculate_price()

    # สร้างข้อความสลิป
    slip_text = (
        f"ชื่อ-สกุล: {name} {surname}\n"

        f"ชื่อเล่น: {nickname}\n"

        f"เบอร์โทร: {phone}\n"

        f"ชั้น: {selected_floor}\n"

        f"สัญญา: {selected_contract}\n"

        f"ราคาที่จ่าย: {price:,} บาท\n"
    )

    # ซ่อน booking_frame และ payment_frame
    booking_frame.pack_forget()
    payment_frame.pack_forget()

    # แสดง slip_frame
    slip_frame.pack(padx=20, pady=30)
    slip_image_label.configure(text=slip_text ,font=("FC Minimal Regular",20))  # อัปเดตข้อความใน label

        # ขนาดปุ่มและฟอนต์ที่ใช้ร่วมกัน
    button_font = ("FC Minimal Regular", 20)
    button_width = 250
    button_height = 40
    # ปุ่มพิมพ์ใบเสร็จ PDF
    print_pdf_button = ctk.CTkButton(
        slip_frame,
        text="พิมพ์ใบเสร็จ PDF",
        font=button_font,
        width=button_width,
        height=button_height,
        command=lambda: generate_receipt_pdf(selected_room.get().split()[1])
    )
    print_pdf_button.pack(pady=10)
    
    # ปุ่มไปยัง "ห้องพักของฉัน"
    go_to_my_room_button = ctk.CTkButton(
        slip_frame,
        text="ไปยังห้องพักของฉัน",
        font=button_font,
        width=button_width,
        height=button_height,
        command=show_my_room
    )
    go_to_my_room_button.pack(pady=10)

    # ปุ่มย้อนกลับไปหน้าจองห้อง
    back_button_slip = ctk.CTkButton(
        slip_frame,
        text="ย้อนกลับไปหน้าจองห้อง",
        font=button_font,
        width=button_width,
        height=button_height,
        command=open_floor_room_selection
    )
    back_button_slip.pack(pady=10)

    # ปุ่มกลับหน้าหลัก
    back_to_main_button = ctk.CTkButton(
        slip_frame,
        text="กลับหน้าหลัก",
        font=button_font,
        width=button_width,
        height=button_height,
        command=show_afterlogin_main_frame
    )
    back_to_main_button.pack(pady=10)


    
def hide_all_frames():
    """ฟังก์ชันซ่อนทุกเฟรม"""
    frames_to_hide = [
        main_frame, header_after_frame, about_after_frame, admin_frame, 
        main_after_frame, header_frame, login_frame, header_login_frame, 
        register_frame, type_selection_frame, type_a_frame, insurance_frame, 
        about_frame, type_b_frame, footer_frame, floor_selection_frame, 
        floor_a_frame, floor_b_frame, floor_c_frame, floor_d_frame, 
        booking_frame, payment_frame, slip_frame, my_room_frame, logoutadmin_frame
    ]
    for frame in frames_to_hide:
        if frame:
            frame.pack_forget()


# สร้างหน้าเลือกชั้นห้องพัก
floor_selection_frame = ctk.CTkFrame(app,fg_color="#1c3470")
header_label_main = ctk.CTkLabel(floor_selection_frame, text="จองห้องพัก", font=("FC Minimal Regular", 24, "bold"), text_color="white")
header_label_main.pack(pady=20)
floor_buttons = []
for floor in range(2, 6): # นับจากชั้น 2 ถึง ชั้น 5
    button = ctk.CTkButton(floor_selection_frame, text=f"ชั้น {floor}", font=("FC Minimal Regular", 24), fg_color="black", text_color="white", command=lambda f=floor: open_floor_details(f),width= 150 , height=50)
    button.pack(pady=(50,30))
    floor_buttons.append(button) # เก็บปุ่มในลิสต์ถ้าต้องการใช้งานภายหลัง
btn_back_floor_selection = ctk.CTkButton(floor_selection_frame, text="ย้อนกลับ", compound="left", command=show_afterlogin_main_frame, font=("FC Minimal Regular", 20),fg_color = "black",corner_radius = 10,width=150 , height=35)
btn_back_floor_selection.pack(side="bottom", pady=10 ,expand=True)

# สร้างหน้าแสดงรายละเอียดชั้น
floor_a_frame = ctk.CTkFrame(app) # ชั้น 2
floor_b_frame = ctk.CTkFrame(app) # ชั้น 3
floor_c_frame = ctk.CTkFrame(app)
floor_d_frame = ctk.CTkFrame(app)
selected_floor = StringVar() # ตัวแปรเก็บชั้นที่เลือก
room_type = StringVar() # ตัวแปรเก็บประเภทห้องที่เลือก
selected_room_number = StringVar() # ตัวแปรเก็บหมายเลขห้องที่เลือก

# สร้างหน้าแบบฟอร์มการจองห้องพัก
booking_frame = ctk.CTkFrame(app)
header_label_booking = ctk.CTkLabel(booking_frame, text="จองห้องพัก", font=("FC Minimal Regular", 30, "bold"))
header_label_booking.pack(pady=10)
selected_room = StringVar()
room_label = ctk.CTkLabel(booking_frame, textvariable=selected_room, font=("FC Minimal Regular", 24, "bold"))
room_label.pack(pady=10)

name_frame = ctk.CTkFrame(booking_frame)
name_frame.pack(pady=5)
ctk.CTkLabel(name_frame, text="ชื่อจริง:", font=("FC Minimal Regular", 25), width=100, anchor="w").pack(side="left", padx=5)
name_booking_entry = ctk.CTkEntry(name_frame, placeholder_text="ชื่อ", font=("FC Minimal Regular", 20))
name_booking_entry.pack(pady=10)

surname_frame = ctk.CTkFrame(booking_frame)
surname_frame.pack(pady=5)
ctk.CTkLabel(surname_frame, text="นามสกุล:", font=("FC Minimal Regular", 25), width=100, anchor="w").pack(side="left", padx=5)
surname_booking_entry = ctk.CTkEntry(surname_frame, placeholder_text="สกุล", font=("FC Minimal Regular", 20))
surname_booking_entry.pack(pady=10)

nickname_frame = ctk.CTkFrame(booking_frame)
nickname_frame.pack(pady=5)
ctk.CTkLabel(nickname_frame, text="ชื่อเล่น:", font=("FC Minimal Regular", 25), width=100, anchor="w").pack(side="left", padx=5)
nickname_entry = ctk.CTkEntry(nickname_frame, placeholder_text="ชื่อเล่น", font=("FC Minimal Regular", 20))
nickname_entry.pack(pady=10)

phone_frame = ctk.CTkFrame(booking_frame)
phone_frame.pack(pady=5)
ctk.CTkLabel(phone_frame, text="เบอร์โทร:", font=("FC Minimal Regular", 25), width=100, anchor="w").pack(side="left", padx=5)
phone_entry = ctk.CTkEntry(phone_frame, placeholder_text="เบอร์โทร", font=("FC Minimal Regular", 20))
phone_entry.pack(pady=10)

# floor_frame
floor_var = StringVar()
floor_frame = ctk.CTkFrame(booking_frame)
floor_frame.pack(pady=5)
floor_label = ctk.CTkLabel(floor_frame, text=" เลือกชั้น :  ",font=("FC Minimal Regular", 20))
floor_label.pack(side="left",pady=10, padx=10)
floor_option = ctk.CTkOptionMenu(floor_frame, values=["ชั้น 2","ชั้น 3","ชั้น 4","ชั้น 5"], variable=floor_var, font=("FC Minimal Regular", 25))
floor_option.pack(side="left")

insurance_var = ctk.StringVar()
insuranceop_frame = ctk.CTkFrame(booking_frame)
insuranceop_frame.pack(pady=10)
insuranceop_label = ctk.CTkLabel(insuranceop_frame, text="ประกันหอ:", font=("FC Minimal Regular", 25))
insuranceop_label.pack(side="left", padx=10)
insuranceop_option = ctk.CTkOptionMenu(insuranceop_frame, values=["สัญญา 3 เดือน", "สัญญา 6 เดือน", "สัญญา 12 เดือน"], variable=insurance_var, font=("FC Minimal Regular", 20))
insuranceop_option.pack(side="left")

calculate_button = ctk.CTkButton(booking_frame,text="สรุปราคา",font=("FC Minimal Regular",25), command=calculate_price)
calculate_button.pack(pady=10)
result_label = ctk.CTkLabel(booking_frame, text="ราคาที่ต้องจ่าย: ", font=("FC Minimal Regular", 25))
result_label.pack(pady=10)
confirm_button = ctk.CTkButton(booking_frame, text="ยืนยัน", font=("FC Minimal Regular", 25), fg_color="black", text_color="white", command=message_confirm_booking)
confirm_button.pack(pady=10)
back_button_booking = ctk.CTkButton(booking_frame, text="ย้อนกลับ", font=("FC Minimal Regular", 25), fg_color="red", text_color="white", command=open_floor_room_selection)
back_button_booking.pack( pady=10)

# เติมข้อมูลห้องพักหากยังไม่มีข้อมูลในฐานข้อมูล
rooms_data = [
    # Floor 2: Type A เตียงเล็ก, 4500/เดือน
    (f"{i}", 2, "Type A เตียงเล็ก (3.5 ฟุต)", 4500) for i in range(201, 209)
] + [
    # Floor 3: Type A เตียงใหญ่, 5000/เดือน
    (f"{i}", 3, "Type A เตียงใหญ่ (5 ฟุต)", 5000) for i in range(301, 309)
] + [
    # Floor 4: Type B เตียงเล็ก, 6500/เดือน
    (f"{i}", 4, "Type B เตียงเล็ก (3.5 ฟุต)", 6500) for i in range(401, 409)
] + [
    # Floor 5: Type B เตียงใหญ่, 7000/เดือน
    (f"{i}", 5, "Type B เตียงใหญ่ (5 ฟุต)", 7000) for i in range(501, 509)
]

for room in rooms_data: # เติมข้อมูลห้องพัก
    cursor.execute("""
        INSERT OR IGNORE INTO rooms (room_number, floor, room_type, monthly_rate) 
        VALUES (?, ?, ?, ?)
    """, room)
conn.commit()

# Payment Frame หน้าจ่ายเงิน
payment_frame = ctk.CTkFrame(app)

header_label_payment = ctk.CTkLabel(payment_frame, text="จ่ายค่าหอพัก (ไม่สามารถยกเลิกขอเงินคืนได้)", font=("FC Minimal Regular", 24, "bold"))
header_label_payment.pack(pady=10)

# โหลดและปรับขนาดภาพ QR Code
qr_image = Image.open("D:\Python\pic\\patment.jpg")
qr_image = qr_image.resize((500, 500), Image.LANCZOS)  # ปรับขนาดให้เหมาะสม
qr_photo = ImageTk.PhotoImage(qr_image)
# สร้าง CTkLabel สำหรับแสดงภาพ QR Code
qr_label = ctk.CTkLabel(payment_frame, image=qr_photo,text=" ")  # ใช้ image เพื่อแสดงภาพ
qr_label.image = qr_photo  # เก็บการอ้างอิงของภาพไว้เพื่อไม่ให้ถูกเก็บเป็น garbage
qr_label.pack(pady=10)  # แสดง label
# สร้าง Label เพื่อแสดงข้อมูลสลิปการชำระเงิน

back_button_payment = ctk.CTkButton(payment_frame, text="ย้อนกลับ", command=confirm_booking)
back_button_payment.pack(pady=10)

upload_slip_button = ctk.CTkButton(
    payment_frame,
    text="อัปโหลดสลิปการชำระเงิน",
    command=lambda: upload_slip(selected_room.get().split()[1]) 
)
upload_slip_button.pack(pady=10)

complete_button = ctk.CTkButton(
    payment_frame,
    text="เสร็จสิ้น",
    command=confirm_booking  # ยืนยันภายหลัง ไม่ต้องบันทึกสลิปซ้ำ
)
complete_button.pack(pady=10)


# สร้าง slip_frame สำหรับแสดงสลิป
slip_frame = ctk.CTkFrame(app)

header_label_slip = ctk.CTkLabel(slip_frame, text="จองห้องพัก\nGoodnight\n\n************************************", font=("FC Minimal Regular", 24, "bold"))
header_label_slip.pack(pady=10)

# สร้าง label สำหรับแสดงข้อมูลสลิป
slip_image_label = ctk.CTkLabel(slip_frame, text="", font=("FC Minimal Regular", 20))
slip_image_label.pack(pady=30, padx=20)


###--------------------------------แบ่ง----------------------------------###

# ฟังก์ชันแสดงห้องพักของผู้ใช้
my_room_frame = ctk.CTkFrame(app,fg_color="#1c3470")

def show_my_room():
    """แสดงข้อมูลห้องพักของผู้ใช้"""
    hide_all_frames()
    header_after_frame.pack(fill="x", pady=10)
    my_room_frame.pack(fill="both", expand=True)

    for widget in my_room_frame.winfo_children():
        widget.destroy()
    
    try:
        conn_show = sqlite3.connect("goodnight191.db")
        cursor_show = conn_show.cursor()

        # ดึงข้อมูลพื้นฐานของผู้ใช้ (ห้อง, ชื่อ, เบอร์, รูป)
        cursor_show.execute("""
            SELECT room_number, booker_name, surname, nickname, phone, user_photo
            FROM my_room
            WHERE user_id = ?
            ORDER BY year DESC, month DESC, created_at DESC 
            LIMIT 1
        """, (current_user_id,))
        
        user_info = cursor_show.fetchone()  #fetchone อ่านว่า เฟตวัน ดึงข้อมูล

        if not user_info:
            ctk.CTkLabel(my_room_frame, text="ยังไม่มีข้อมูลห้องพัก", text_color="white", font=("FC Minimal Regular", 30)).pack(pady=10)
            ctk.CTkButton(my_room_frame, text="ย้อนกลับ", command=show_afterlogin_main_frame, font=("FC Minimal Regular", 30)).pack(pady=5)
            return

        room_number, booker_name, surname, nickname, phone, user_photo_data = user_info

        # ดึงข้อมูลบิลล่าสุดของผู้ใช้
        cursor_show.execute("""
            SELECT rent_current_month, water_cost, electricity_cost, total_cost
            FROM my_room
            WHERE user_id = ?
            ORDER BY year DESC, month DESC, created_at DESC
            LIMIT 1
        """, (current_user_id,))
        
        bill_info = cursor_show.fetchone()
        
        # ดึงข้อมูลรายจ่ายรายเดือนทั้งหมดของผู้ใช้
        cursor_show.execute("""
            SELECT year, month,
                MAX(COALESCE(rent_current_month, 0))   AS rent,
                SUM(COALESCE(water_cost, 0))           AS water,
                SUM(COALESCE(electricity_cost, 0))     AS elec
            FROM my_room
            WHERE user_id = ?
            GROUP BY year, month
            ORDER BY year DESC, month DESC
        """, (current_user_id,))
        monthly_rows = cursor_show.fetchall() #fetchall อ่านว่า เฟตออล ดึงข้อมูลทุกแถว
        
        # --- เริ่มแสดงผล ---
        
        photo = get_user_photo(user_photo_data)
        if photo:
            photo_label = ctk.CTkLabel(my_room_frame, image=photo, text="")
            photo_label.image = photo
            photo_label.pack(pady=10)

        ctk.CTkLabel(my_room_frame, text=f"หมายเลขห้อง: {room_number}", text_color="white", font=("FC Minimal Regular", 30)).pack(pady=5)
        ctk.CTkLabel(my_room_frame, text=f"ชื่อผู้จอง: {booker_name} {surname}", text_color="white", font=("FC Minimal Regular", 30)).pack(pady=5)
        ctk.CTkLabel(my_room_frame, text=f"ชื่อเล่น: {nickname}", text_color="white", font=("FC Minimal Regular", 30)).pack(pady=5)
        ctk.CTkLabel(my_room_frame, text=f"เบอร์โทร: {phone}", text_color="white", font=("FC Minimal Regular", 30)).pack(pady=5)
        
        # แปลงเดือนเป็นชื่อไทย
        thai_months = ["มกราคม","กุมภาพันธ์","มีนาคม","เมษายน","พฤษภาคม","มิถุนายน",
               "กรกฎาคม","สิงหาคม","กันยายน","ตุลาคม","พฤศจิกายน","ธันวาคม"]

        ctk.CTkLabel(my_room_frame, text="--- สรุปรายจ่าย ---",
                text_color="yellow", font=("FC Minimal Regular", 30, "bold")).pack(pady=(15, 8))

        if not monthly_rows: # ถ้าไม่มีข้อมูลรายเดือน ยังไม่มีข้อมูลรายจ่าย
            ctk.CTkLabel(my_room_frame, text="ยังไม่มีข้อมูลรายจ่าย",
                 text_color="white", font=("FC Minimal Regular", 25)).pack(pady=5)
        else: #ถ้ามีข้อมูลรายจ่าย
            for y, m, rent, water, elec in monthly_rows: #วนลูปข้อมูลที่ดึงมา
        # ป้องกัน index ผิดพลาดของเดือน
                month_name = thai_months[m-1] if 1 <= int(m) <= 12 else f"เดือน {m}" # ป้องกัน index ผิดพลาดของเดือน ถ้าไม่ใช่ 1-12 ให้แสดงเป็น เดือน m เลย

        # ยอดที่ต้องจ่าย = ค่าน้ำ + ค่าไฟ
                total_due = safe_float(water) + safe_float(elec)

        ctk.CTkLabel(
            my_room_frame,
            text=f" {month_name} {y}  ห้องราคา {safe_float(rent):,.2f} บาท  "
                 f"ค่าน้ำ {safe_float(water):,.2f} บาท  "
                 f"ค่าไฟ {safe_float(elec):,.2f} บาท  "
                 f"ต้องจ่าย {total_due:,.2f} บาท",
            text_color="white",
            font=("FC Minimal Regular", 30)
        ).pack(pady=3)

        button_width = 60
        button_height = 40
        
            # แสดงปุ่มจ่ายเงินเฉพาะเมื่อมีบิลค่าน้ำค่าไฟ
        ctk.CTkButton(my_room_frame, text="    จ่ายค่าน้ำค่าไฟ     ", command=lambda rn=room_number: pay_bills(rn),font=ctk.CTkFont(family="FC Minimal Regular", size=27)).pack(pady=10)
        ctk.CTkButton(my_room_frame, text="   เพิ่ม/แก้ไขรูปภาพ    ", command=lambda rn=room_number: upload_user_photo(rn),font=ctk.CTkFont(family="FC Minimal Regular", size=27)).pack(pady=10)
        ctk.CTkButton(my_room_frame, text="พิมพ์ใบเสร็จ (สรุปบิลล่าสุด)", command=lambda rn=room_number: generate_receipt_pdf(rn),font=ctk.CTkFont(family="FC Minimal Regular", size=27),corner_radius =5,width=button_width,height=button_height).pack(pady=10)
        ctk.CTkButton(my_room_frame, text="ย้อนกลับ", command=show_afterlogin_main_frame, font=ctk.CTkFont(family="FC Minimal Regular", size=27)).pack(pady=10)

    except Exception as e:
        messagebox.showerror("ผิดพลาด", f"ไม่สามารถโหลดข้อมูลห้องพักได้: {e}")
    finally:
            # ปิดการเชื่อมต่อฐานข้อมูล
            if 'conn_show' in locals() and conn_show:
                conn_show.close()

# ตรวจสอบให้แน่ใจว่าฟังก์ชัน show_my_room ถูกกำหนดไว้ก่อนปุ่มนี้
my_room_after_button = ctk.CTkButton(header_after_frame, text="ห้องพักของฉัน", font=ctk.CTkFont(family="FC Minimal Regular", size=30), fg_color="#AAC5D6", text_color="black", command=show_my_room)
my_room_after_button.pack(side="right", padx=10)
my_room_button = ctk.CTkButton(header_frame, text="ห้องพักของฉัน", font=ctk.CTkFont(family="FC Minimal Regular", size=30), fg_color="#AAC5D6", text_color="black", command=show_my_room)


def update_user_info(room_number, booker_name, surname, nickname, phone):
    """อัปเดตข้อมูลผู้ใช้ในฐานข้อมูล"""
    try:
        # อัปเดตข้อมูลในทุก record ของผู้ใช้นั้นๆ
        cursor.execute("""
            UPDATE my_room
            SET booker_name = ?, surname = ?, nickname = ?, phone = ?
            WHERE room_number = ? AND user_id = ?
        """, (booker_name, surname, nickname, phone, room_number, current_user_id))
        conn.commit()

        messagebox.showinfo("สำเร็จ", "บันทึกข้อมูลเรียบร้อยแล้ว!")
        show_my_room()  # รีเฟรชข้อมูลในหน้า "ห้องพักของฉัน"
    except Exception as e:
        messagebox.showerror("ข้อผิดพลาด", f"เกิดข้อผิดพลาด: {str(e)}")

# ฟังก์ชันสำหรับอัปโหลดและบันทึกรูปภาพผู้ใช้
def upload_user_photo(room_number):
    file_path = filedialog.askopenfilename(filetypes=[("Image files", "*.jpg;*.jpeg;*.png")])
    if file_path:
        with open(file_path, "rb") as file:
            img_data = file.read()
        # อัปเดตรูปภาพในทุก record ของผู้ใช้นั้นๆ
        cursor.execute("UPDATE my_room SET user_photo = ? WHERE room_number = ? AND user_id = ?", (img_data, room_number, current_user_id))
        conn.commit()
        messagebox.showinfo("สำเร็จ", "เพิ่มรูปภาพสำเร็จ!")
        show_my_room()

# ฟังก์ชันสำหรับแสดงรูปภาพผู้ใช้ใน "ห้องพักของฉัน"
def get_user_photo(photo_data):
    if photo_data:
        image = Image.open(io.BytesIO(photo_data))
        image = image.resize((200, 200), Image.LANCZOS)
        return ImageTk.PhotoImage(image)
    return None

# ฟังก์ชันสำหรับชำระค่าน้ำค่าไฟและอัปโหลดใบเสร็จ
def pay_bills(room_number):
    
    def upload_receipt():
        file_path = filedialog.askopenfilename(filetypes=[("Image files", "*.jpg;*.jpeg;*.png")])
        if not file_path:
            return

        with open(file_path, "rb") as file:
            img_data = file.read()

        from datetime import datetime
        now = datetime.now()
        current_month = now.month
        current_year = now.year

        try:
        # พยายามอัปเดตเรคอร์ดของเดือนปัจจุบันก่อน
            cursor.execute("""
                UPDATE my_room SET slip_month = ?
                WHERE room_number = ? AND user_id = ? AND month = ? AND year = ?
                """, (img_data, room_number, current_user_id, current_month, current_year))

            if cursor.rowcount == 0:
            # 2) ถ้าเดือนนี้ยังไม่มีบิล → แนบให้เรคอร์ดล่าสุดของผู้ใช้นี้/ห้องนี้
                cursor.execute("""
                    SELECT transaction_id FROM my_room
                    WHERE room_number = ? AND user_id = ?
                    ORDER BY year DESC, month DESC, COALESCE(created_at, '1970-01-01') DESC
                    LIMIT 1
                """, (room_number, current_user_id))
                latest = cursor.fetchone()

                if latest:
                    cursor.execute("""
                        UPDATE my_room SET slip_month = ?
                        WHERE transaction_id = ?
                    """, (img_data, latest[0]))
                else:
                # 3) หากไม่เคยมีเรคอร์ดเลย → สร้างเรคอร์ดว่างของเดือนปัจจุบันแล้วแนบสลิป
                # ดึงข้อมูลผู้เช่าล่าสุดจาก rooms + (ถ้ามี) my_room
                    cursor.execute("""
                        SELECT booker_name, surname, nickname, phone
                        FROM rooms WHERE room_number = ?
                    """, (room_number,))
                    name_row = cursor.fetchone() or ("", "", "", "")

                    cursor.execute("""
                        INSERT INTO my_room (
                            user_id, room_number, booker_name, surname, nickname, phone,
                            price, rent, insurance_fee, user_photo, review,
                            year, month, room_type,
                            rent_current_month, water_units, water_cost,
                            electricity_units, electricity_cost, total_cost,
                            slip_month, created_at
                        )
                        SELECT
                            ?, ?, ?, ?, ?, ?,
                            price, rent, insurance_fee, user_photo, review,
                            ?, ?, room_type,
                            rent_current_month, 0, 0, 0, 0, 0,
                            ?, ?
                        FROM my_room
                        WHERE room_number = ? AND user_id = ?
                        ORDER BY year DESC, month DESC, COALESCE(created_at, '1970-01-01') DESC
                        LIMIT 1
                    """, (
                        current_user_id, room_number, name_row[0], name_row[1], name_row[2], name_row[3],
                        current_year, current_month,
                        img_data, now,
                        room_number, current_user_id
                    ))
                # กรณีไม่มี my_room เดิมเลย ให้ fallback แบบ minimal insert
                    if cursor.rowcount == 0:
                        cursor.execute("""
                            INSERT INTO my_room (
                                user_id, room_number, booker_name, surname, nickname, phone,
                                price, rent, insurance_fee, user_photo, review,
                                year, month, room_type,
                                rent_current_month, water_units, water_cost,
                                electricity_units, electricity_cost, total_cost,
                                slip_month, created_at
                            ) VALUES (?, ?, ?, ?, ?, ?, 0, 0, 0, NULL, NULL,
                                  ?, ?, NULL, 0, 0, 0, 0, 0, 0, ?, ?)
                        """, (
                            current_user_id, room_number, name_row[0], name_row[1], name_row[2], name_row[3],
                            current_year, current_month,
                            img_data, now
                        ))

            conn.commit()
            messagebox.showinfo("สำเร็จ", "บันทึกสลิปการชำระเงินเรียบร้อยแล้ว!")
            receipt_window.destroy()
            show_my_room()

        except Exception as e:
            messagebox.showerror("ผิดพลาด", f"เกิดข้อผิดพลาด: {e}")

    def show_receipt():
        cursor.execute("SELECT slip_month FROM my_room WHERE room_number = ? AND user_id = ? ORDER BY year DESC, month DESC", (room_number, current_user_id))
        results = cursor.fetchall()
        if results and results[0][0]:
            image_data = results[0][0]
            image = Image.open(io.BytesIO(image_data))
            image = image.resize((400, 500), Image.LANCZOS)
            photo = ImageTk.PhotoImage(image)

            popup = ctk.CTkToplevel(receipt_window)
            popup.title("สลิปการชำระเงินล่าสุด")
            label = ctk.CTkLabel(popup, image=photo, text="")
            label.image = photo
            label.pack(padx=10, pady=10)
        else:
            messagebox.showinfo("ไม่มีสลิป", "ยังไม่มีสลิปการชำระเงินสำหรับห้องนี้")

    receipt_window = ctk.CTkToplevel()
    receipt_window.title("ชำระค่าน้ำค่าไฟ")
    receipt_window.geometry("400x500")

    ctk.CTkLabel(receipt_window, text="อัปโหลดสลิปการชำระเงิน", font=("FC Minimal Regular", 30)).pack(pady=20)

    qr_image = Image.open("D:\Python\pic\\patment.jpg")
    qr_image = qr_image.resize((300, 300), Image.LANCZOS)
    qr_photo = ImageTk.PhotoImage(qr_image)

    qr_label = ctk.CTkLabel(receipt_window, image=qr_photo, text="")
    qr_label.image = qr_photo
    qr_label.pack(pady=10)

    ctk.CTkButton(receipt_window, text="อัปโหลดสลิป", command=upload_receipt, font=("FC Minimal Regular", 25)).pack(pady=10)
    ctk.CTkButton(receipt_window, text="ดูสลิปที่บันทึกไว้", command=show_receipt, font=("FC Minimal Regular", 25)).pack(pady=10)

pdfmetrics.registerFont(TTFont('THSarabun', 'THSarabunNew.ttf'))

def generate_receipt_pdf(room_number, year=None, month=None):
    try:
        conn = sqlite3.connect("goodnight191.db")
        cursor = conn.cursor()

        # ดึงเรคคอร์ดของเดือนที่ระบุ (ถ้ามี) หรือเดือนล่าสุด โดยไม่กรองตามค่าน้ำ/ค่าไฟ
        params = [room_number, current_user_id]
        if year is not None and month is not None:
            query = """
                SELECT booker_name, surname, nickname, phone,
                       COALESCE(water_cost,0), COALESCE(electricity_cost,0),
                       COALESCE(total_cost,0), COALESCE(rent_current_month,0),
                       year, month
                FROM my_room
                WHERE room_number = ? AND user_id = ? AND year = ? AND month = ?
                ORDER BY COALESCE(created_at,'1970-01-01') DESC
                LIMIT 1
            """
            params += [int(year), int(month)]
        else:
            query = """
                SELECT booker_name, surname, nickname, phone,
                       COALESCE(water_cost,0), COALESCE(electricity_cost,0),
                       COALESCE(total_cost,0), COALESCE(rent_current_month,0),
                       year, month
                FROM my_room
                WHERE room_number = ? AND user_id = ?
                ORDER BY year DESC, month DESC, COALESCE(created_at,'1970-01-01') DESC
                LIMIT 1
            """

        cursor.execute(query, tuple(params))
        result = cursor.fetchone()
        conn.close()

        if not result:
            messagebox.showerror("ไม่พบข้อมูล", "ยังไม่มีข้อมูลใบเสร็จของห้องนี้สำหรับเดือนที่เลือก/ล่าสุด")
            return

        (booker_name, surname, nickname, phone,
         water, elec, total_cost_db, rent, y, m) = result

        water_f = safe_float(water)
        elec_f  = safe_float(elec)
        rent_f  = safe_float(rent)

        thai_months = ["มกราคม","กุมภาพันธ์","มีนาคม","เมษายน","พฤษภาคม","มิถุนายน",
                       "กรกฎาคม","สิงหาคม","กันยายน","ตุลาคม","พฤศจิกายน","ธันวาคม"]
        month_name = thai_months[int(m)-1] if 1 <= int(m) <= 12 else f"เดือน {m}"

        # กรณีค่าน้ำ/ค่าไฟเป็น 0 ทั้งคู่ => พิมพ์เฉพาะค่าห้อง
        only_rent = (water_f <= 0 and elec_f <= 0)

        if only_rent:
            filename = f"ใบเสร็จค่าห้อง_{room_number}_{int(y):04d}-{int(m):02d}.pdf"
            title = f"ใบเสร็จค่าห้อง ประจำเดือน {month_name} {y} - Good Night Apartment"
            details = [
                f"หมายเลขห้อง: {room_number}",
                f"ชื่อ-สกุล: {booker_name} {surname}",
                f"ชื่อเล่น: {nickname}",
                f"เบอร์โทรศัพท์: {phone}",
                "รายการเรียกเก็บเฉพาะเดือนนี้:",
                f"- ค่าห้อง {'3 เดือน' if insurance_var.get() == 'สัญญา 3 เดือน' else '6 เดือน' if insurance_var.get() == 'สัญญา 6 เดือน' else '12 เดือน' if insurance_var.get() == 'สัญญา 12 เดือน' else ''} ราคาเดือนละ: {rent_f:,.2f} บาท",
                f"- ค่าประกันห้อง : {insurance_fee:,.2f} บาท" if insurance_var.get() else "",
                f"รวมต้องชำระ (ค่าห้อง): {price:,.2f} บาท",
            ]
        else:
            # ใบเสร็จค่าน้ำ-ค่าไฟ (ไม่แสดงค่าห้อง)
            total_util = water_f + elec_f
            # ถ้า total_cost ใน DB ไม่ถูกกรอก ให้ใช้ผลบวกค่าน้ำ+ค่าไฟ
            total_util_to_pay = total_util if safe_float(total_cost_db) <= 0 else safe_float(total_cost_db)

            filename = f"ใบเสร็จค่าน้ำไฟ_{room_number}_{int(y):04d}-{int(m):02d}.pdf"
            title = f"ใบเสร็จค่าน้ำ-ค่าไฟ ประจำเดือน {month_name} {y} - Good Night Apartment"
            details = [
                f"หมายเลขห้อง: {room_number}",
                f"ชื่อ-สกุล: {booker_name} {surname}",
                f"ชื่อเล่น: {nickname}",
                f"เบอร์โทรศัพท์: {phone}",
                "รายการเรียกเก็บเฉพาะเดือนนี้:",
                f"- ค่าน้ำ: {water_f:,.2f} บาท" if water_f > 0 else "- ค่าน้ำ: -",
                f"- ค่าไฟ: {elec_f:,.2f} บาท"  if elec_f > 0 else "- ค่าไฟ: -",
                f"รวมต้องชำระ (ค่าน้ำ+ค่าไฟ): {total_util_to_pay:,.2f} บาท",
            ]

        # --- สร้าง PDF ---
        c = canvas.Canvas(filename, pagesize=A4)
        c.setFont("THSarabun", 22)
        c.drawString(100, 800, title)
        c.setFont("THSarabun", 18)

        y_cursor = 760
        for line in details:
            c.drawString(100, y_cursor, line)
            y_cursor -= 30

        c.save()
        try:
            os.startfile(filename)  # Windows
        except Exception:
            pass

        messagebox.showinfo("สำเร็จ", f"สร้างใบเสร็จ PDF เรียบร้อยแล้ว: {filename}")

    except Exception as e:
        messagebox.showerror("ผิดพลาด", str(e))

 
# ฟังก์ชันสำหรับแอดมิน
def show_admin_frame():
    """ฟังก์ชันสำหรับแสดงเฟรมหน้าแอดมินเข้าสำเร็จ"""
    hide_all_frames()  # ซ่อนหน้าเข้าสู่ระบบ
    # header_admin_frame.pack
    admin_frame.pack(fill="both", expand=True)  # แสดงหน้าหลัก
    footer_frame.pack(fill='x', pady=10)

def logout_admin():
    """ฟังก์ชันออกจากระบบสำหรับแอดมิน"""
    response = messagebox.askyesno("ยืนยันการออกจากระบบ", "คุณต้องการออกจากระบบใช่หรือไม่?")
    if response:  # ถ้าผู้ใช้กด Yes
        hide_all_frames()
        header_frame.pack(fill="x", pady=10)
        main_frame.pack(fill="both", expand=True)
        login_button.pack(side="right", padx=20)
        footer_frame.pack(fill='x', pady=10)
        my_room_button.pack_forget()
        logout_button.pack_forget()
        messagebox.showinfo("ออกจากระบบ", "คุณได้ออกจากระบบเรียบร้อยแล้ว")
    else:
        show_admin_frame()

#admin
def open_check_room():
    """ฟังก์ชันเปิดหน้าต่าง 'เช็คห้องว่าง'"""
    check_room = ctk.CTkToplevel(app)
    check_room.title("เช็คห้องว่าง")
    check_room.geometry("1000x600")

    # แสดงหัวข้อ
    label = ctk.CTkLabel(check_room, text="เช็คห้องว่าง", font=("FC Minimal Regular", 24, "bold"))
    label.pack(pady=15)

    # สร้างตาราง Treeview
    style = ttk.Style()
    style.configure("CheckRoom.Treeview.Heading", font=("FC Minimal Regular", 18, "bold"))
    style.configure("CheckRoom.Treeview", font=("FC Minimal Regular", 16))
    tree = ttk.Treeview(
        check_room,
        columns=("room_number", "floor", "room_type", "status", "name", "surname", "nickname", "phone"),
        show="headings",
        style="CheckRoom.Treeview"
    )
    tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=20)

    # เพิ่มหัวข้อคอลัมน์
    tree.heading("room_number", text="เลขห้อง")
    tree.heading("floor", text="ชั้น")
    tree.heading("room_type", text="ประเภทห้อง")
    tree.heading("status", text="สถานะ")
    tree.heading("name", text="ชื่อ")
    tree.heading("surname", text="นามสกุล")
    tree.heading("nickname", text="ชื่อเล่น")
    tree.heading("phone", text="เบอร์")

    # กำหนดขนาดของแต่ละคอลัมน์
    tree.column("room_number", width=100, anchor="center")
    tree.column("floor", width=50, anchor="center")
    tree.column("room_type", width=150, anchor="center")
    tree.column("status", width=100, anchor="center")
    tree.column("name", width=120, anchor="center")
    tree.column("surname", width=120, anchor="center")
    tree.column("nickname", width=100, anchor="center")
    tree.column("phone", width=150, anchor="center")

    # ฟังก์ชันโหลดข้อมูลจากฐานข้อมูลลงใน Treeview
    def refresh_table():
        # ลบข้อมูลเก่าทั้งหมดใน Treeview
        for item in tree.get_children():
            tree.delete(item)

        # ดึงข้อมูลจากฐานข้อมูล
        cursor.execute("SELECT room_number, floor, room_type, status, booker_name, surname, nickname, phone FROM rooms")
        rooms = cursor.fetchall()

        # เพิ่มข้อมูลใหม่ลงใน Treeview
        for room in rooms:
            tree.insert("", "end", values=room)

    # เรียกใช้งานฟังก์ชันโหลดข้อมูลครั้งแรก
    refresh_table()

    # ฟังก์ชันเปิดฟอร์มแก้ไขข้อมูล
    def open_edit_form(selected_room):
        edit_window = ctk.CTkToplevel(check_room)
        edit_window.title("แก้ไขข้อมูลห้องพัก")
        edit_window.geometry("400x500")

        # แสดงช่องกรอกข้อมูล
        ctk.CTkLabel(edit_window, text="เลขห้อง:").pack(pady=5)
        room_number_entry = ctk.CTkEntry(edit_window)
        room_number_entry.insert(0, selected_room[0])
        room_number_entry.pack(pady=5)

        ctk.CTkLabel(edit_window, text="ชั้น:").pack(pady=5)
        floor_entry = ctk.CTkEntry(edit_window)
        floor_entry.insert(0, selected_room[1])
        floor_entry.pack(pady=5)

        ctk.CTkLabel(edit_window, text="ประเภทห้อง:").pack(pady=5)
        room_type_entry = ctk.CTkEntry(edit_window)
        room_type_entry.insert(0, selected_room[2])
        room_type_entry.pack(pady=5)

        ctk.CTkLabel(edit_window, text="สถานะ:").pack(pady=5)
        status_entry = ctk.CTkEntry(edit_window)
        status_entry.insert(0, selected_room[3])
        status_entry.pack(pady=5)

        ctk.CTkLabel(edit_window, text="ชื่อ:").pack(pady=5)
        name_entry = ctk.CTkEntry(edit_window)
        name_entry.insert(0, selected_room[4])
        name_entry.pack(pady=5)

        ctk.CTkLabel(edit_window, text="นามสกุล:").pack(pady=5)
        surname_entry = ctk.CTkEntry(edit_window)
        surname_entry.insert(0, selected_room[5])
        surname_entry.pack(pady=5)

        ctk.CTkLabel(edit_window, text="ชื่อเล่น:").pack(pady=5)
        nickname_entry = ctk.CTkEntry(edit_window)
        nickname_entry.insert(0, selected_room[6])
        nickname_entry.pack(pady=5)

        ctk.CTkLabel(edit_window, text="เบอร์:").pack(pady=5)
        phone_entry = ctk.CTkEntry(edit_window)
        phone_entry.insert(0, selected_room[7])
        phone_entry.pack(pady=5)

        # ฟังก์ชันบันทึกข้อมูล
        def save_changes():
            new_room_number = room_number_entry.get()
            new_floor = floor_entry.get()
            new_room_type = room_type_entry.get()
            new_status = status_entry.get()
            new_name = name_entry.get()
            new_surname = surname_entry.get()
            new_nickname = nickname_entry.get()
            new_phone = phone_entry.get()

            # อัปเดตข้อมูลในฐานข้อมูล
            cursor.execute("""
                UPDATE rooms SET room_number = ?, floor = ?, room_type = ?, status = ?, booker_name = ?, surname = ?, nickname = ?, phone = ?
                WHERE room_number = ?
            """, (new_room_number, new_floor, new_room_type, new_status, new_name, new_surname, new_nickname, new_phone, selected_room[0]))
            conn.commit()

            messagebox.showinfo("สำเร็จ", "แก้ไขข้อมูลเรียบร้อยแล้ว")
            edit_window.destroy()

            # รีเฟรชตาราง
            refresh_table()

        # ปุ่มบันทึกและยกเลิก
        ctk.CTkButton(edit_window, text="บันทึก", command=save_changes).pack(pady=10)
        ctk.CTkButton(edit_window, text="ยกเลิก", command=edit_window.destroy).pack(pady=10)

    # ฟังก์ชันเปิดฟอร์มแก้ไขข้อมูลเมื่อเลือกแถว
    def on_item_select(event):
        selected_item = tree.selection()
        if selected_item:
            selected_room = tree.item(selected_item[0], "values")
            open_edit_form(selected_room)

    # ผูกเหตุการณ์การคลิกแถว
    tree.bind("<Double-1>", on_item_select)

    # ปุ่มปิดหน้าต่าง
    ctk.CTkButton(check_room, text="ปิด", command=check_room.destroy).pack(pady=10)

def open_account():
    """ฟังก์ชันเปิดหน้าต่าง บัญชี สำหรับแอดมิน"""
    account_window = ctk.CTkToplevel(app)
    account_window.title("บัญชีรายรับ-รายจ่าย")
    account_window.geometry("1400x700")

    thai_months = {
        "มกราคม": 1, "กุมภาพันธ์": 2, "มีนาคม": 3, "เมษายน": 4,
        "พฤษภาคม": 5, "มิถุนายน": 6, "กรกฎาคม": 7, "สิงหาคม": 8,
        "กันยายน": 9, "ตุลาคม": 10, "พฤศจิกายน": 11, "ธันวาคม": 12
    }
    thai_months_reversed = {v: k for k, v in thai_months.items()}

    # --- UI: Frame หลักสำหรับปุ่มและฟิลเตอร์ ---
    top_frame = ctk.CTkFrame(account_window)
    top_frame.pack(pady=20, padx=10, fill="x")

    button_font = ctk.CTkFont(family="FC Minimal Regular", size=22)

    # --- UI: ฟิลเตอร์ (ซ้าย) ---
    filter_frame = ctk.CTkFrame(top_frame)
    filter_frame.pack(side="left", padx=(0, 20))

    year_label = ctk.CTkLabel(filter_frame, text="เลือกปี:", font=button_font)
    year_label.pack(side="left", padx=5)
    year_options = [str(year) for year in range(2024, 2031)]
    year_combobox = ctk.CTkComboBox(filter_frame, values=year_options , font=button_font)
    year_combobox.set(str(datetime.datetime.now().year))
    year_combobox.pack(side="left", padx=5)

    month_label = ctk.CTkLabel(filter_frame, text="เลือกเดือน:" , font=button_font)
    month_label.pack(side="left", padx=5)
    month_options = list(thai_months.keys())
    month_combobox = ctk.CTkComboBox(filter_frame, values=month_options , font=button_font)
    month_combobox.set(month_options[datetime.datetime.now().month - 1])
    month_combobox.pack(side="left", padx=5)
    
    

    view_button = ctk.CTkButton(filter_frame, text="กรองข้อมูล" , font=button_font, command=lambda: refresh_table(use_filter=True))
    view_button.pack(side="left", padx=10)

    show_all_button = ctk.CTkButton(filter_frame, text="แสดงทั้งหมด" , font=button_font, command=lambda: refresh_table(use_filter=False))
    show_all_button.pack(side="left", padx=5)

    # --- UI: ปุ่มดำเนินการ (ขวา) ---
    actions_frame = ctk.CTkFrame(top_frame)
    actions_frame.pack(side="right")

    add_bill_button = ctk.CTkButton(actions_frame, text="เพิ่มค่าน้ำค่าไฟ" , font=button_font, command=lambda: open_add_bill_window())
    add_bill_button.pack(side="left", padx=5)
    
    view_slip_button = ctk.CTkButton(actions_frame, text="ดูสลิป" , font=button_font, command=lambda: view_slip_())
    view_slip_button.pack(side="left", padx=5)

    delete_button = ctk.CTkButton(actions_frame, text="ลบข้อมูล", font=button_font, command=lambda: delete_account_data())
    delete_button.pack(side="left", padx=5)

    # --- UI: ตาราง Treeview ---
    columns = ("เลขห้อง", "ไทป์ห้อง", "ชื่อ - สกุล", "ค่าห้อง", "หน่วยน้ำ", "ค่าน้ำ", "หน่วยไฟ", "ค่าไฟ", "รวม", "เดือน", "ปี", "วันที่บันทึก")
    style = ttk.Style()
    style.configure("Custom.Treeview.Heading", font=("FC Minimal Regular", 20, "bold"))
    style.configure("Custom.Treeview", font=("FC Minimal Regular", 17))
    table = ttk.Treeview(account_window, columns=columns, show="headings", style="Custom.Treeview")
    table.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    table.configure(style="Custom.Treeview")

    for col in columns:
        table.heading(col, text=col)
        table.column(col, width=100, anchor="center")
    table.column("ชื่อ - สกุล", width=150)
    table.column("ไทป์ห้อง", width=150)
    table.column("วันที่บันทึก", width=120)


    # --- Logic: Refresh Table ---
    def refresh_table(use_filter=False):
        for item in table.get_children():
            table.delete(item)

        conn_refresh = sqlite3.connect("goodnight191.db")
        cursor_refresh = conn_refresh.cursor()

        # --- เพิ่ม COALESCE เพื่อจัดการค่า NULL ในข้อมูลเก่า ---
        query = """
            SELECT transaction_id, room_number, room_type, booker_name, surname, 
                   rent_current_month, water_units, water_cost, 
                   electricity_units, electricity_cost, total_cost, 
                   month, year, COALESCE(created_at, '1970-01-01 00:00:00') as sort_date
            FROM my_room
        """
        params = []
        if use_filter:
            selected_month_num = thai_months[month_combobox.get()]
            selected_year = int(year_combobox.get())
            query += " WHERE month = ? AND year = ?"
            params.extend([selected_month_num, selected_year])

        query += " ORDER BY sort_date ASC" # เรียงตามวันที่ 

        cursor_refresh.execute(query, tuple(params))
        all_bills = cursor_refresh.fetchall()
        
        for bill in all_bills:
            (trans_id, room_num, r_type, b_name, s_name, rent_val, wu, wc, eu, ec, total, month_num, year_val, created_at_ts) = bill
            full_name = f"{b_name or ''} {s_name or ''}".strip()
            month_name = thai_months_reversed.get(month_num, "N/A")
            
            formatted_date = created_at_ts
            if created_at_ts and created_at_ts != '1970-01-01 00:00:00':
                 try:
                    dt_object = datetime.datetime.fromisoformat(created_at_ts)
                    formatted_date = dt_object.strftime("%Y-%m-%d %H:%M")
                 except:
                    formatted_date = "N/A"
            else:
                formatted_date = "N/A (ข้อมูลเก่า)"


            values_to_insert = (
                room_num, r_type, full_name, f"{safe_float(rent_val):.2f}",
                wu, f"{safe_float(wc):.2f}", eu, f"{safe_float(ec):.2f}",
                f"{safe_float(total):.2f}", month_name, year_val, formatted_date
            )
            table.insert("", "end", values=values_to_insert, iid=trans_id)

        conn_refresh.close()

    # --- หน้าต่างเพิ่มบิลใหม่ ---
    def open_add_bill_window():
        add_window = ctk.CTkToplevel(account_window)
        add_window.title("เพิ่มบิลค่าน้ำ-ค่าไฟ")
        add_window.geometry("400x450")
        add_window.transient(account_window) # ทำให้หน้าต่างนี้อยู่บนสุดของ account_window
        
        # ดึงห้องที่มีผู้เช่าอยู่
        cursor.execute("SELECT room_number FROM rooms WHERE status='ไม่ว่าง' ORDER BY room_number DESC")
        occupied_rooms = [row[0] for row in cursor.fetchall()]
        if not occupied_rooms:
            messagebox.showerror("ข้อผิดพลาด", "ไม่มีห้องที่มีผู้เช่าอยู่", parent=add_window)
            add_window.destroy()
            return
            
        ctk.CTkLabel(add_window, text="เลือกห้อง:", font=("FC Minimal Regular", 25)).pack(pady=(10,0))
        room_combo = ctk.CTkComboBox(add_window, values=occupied_rooms)
        room_combo.pack(pady=5)
        
        ctk.CTkLabel(add_window, text="เลือกเดือน/ปี:", font=("FC Minimal Regular", 18)).pack(pady=(10,0))
        bill_month_combo = ctk.CTkComboBox(add_window, values=list(thai_months.keys()))
        bill_month_combo.set(month_options[datetime.datetime.now().month - 1])
        bill_month_combo.pack(pady=5)
        
        bill_year_combo = ctk.CTkComboBox(add_window, values=[str(y) for y in range(2024, 2031)])
        bill_year_combo.set(str(datetime.datetime.now().year))
        bill_year_combo.pack(pady=5)
        
        ctk.CTkLabel(add_window, text="หน่วยน้ำที่ใช้:", font=("FC Minimal Regular", 18)).pack(pady=(10,0))
        water_units_entry = ctk.CTkEntry(add_window, placeholder_text="0.0")
        water_units_entry.pack(pady=5)

        ctk.CTkLabel(add_window, text="หน่วยไฟที่ใช้:", font=("FC Minimal Regular", 18)).pack(pady=(10,0))
        elec_units_entry = ctk.CTkEntry(add_window, placeholder_text="0.0")
        elec_units_entry.pack(pady=5)
        
        save_button = ctk.CTkButton(add_window, text="บันทึก", font=button_font , command=lambda: save_new_bill(
            add_window,
            room_combo.get(),
            bill_month_combo.get(),
            bill_year_combo.get(),
            water_units_entry.get(),
            elec_units_entry.get()
        ))
        save_button.pack(pady=20)
        
    def save_new_bill(window, room_number, month_name, year_str, water_units_str, elec_units_str):
        if not all([room_number, month_name, year_str, water_units_str, elec_units_str]):
            messagebox.showerror("ข้อมูลไม่ครบถ้วน", "กรุณากรอกข้อมูลให้ครบทุกช่อง", parent=window)
            return

        try:
            water_units = float(water_units_str)
            elec_units = float(elec_units_str)
            year = int(year_str)
            month_num = thai_months[month_name]
        except ValueError:
            messagebox.showerror("ข้อมูลผิดพลาด", "หน่วยน้ำและไฟต้องเป็นตัวเลข", parent=window)
            return
            
        # ดึงข้อมูลผู้เช่า (ข้อมูลคงที่) จาก record ล่าสุด
        cursor.execute("""
            SELECT user_id, booker_name, surname, nickname, phone, price, rent, 
                   insurance_fee, user_photo, review, room_type 
            FROM my_room WHERE room_number = ? 
            ORDER BY created_at DESC LIMIT 1
        """, (room_number,))
        tenant_data = cursor.fetchone()
        
        if not tenant_data:
            messagebox.showerror("ไม่พบข้อมูล", f"ไม่พบข้อมูลผู้เช่าสำหรับห้อง {room_number}", parent=window)
            return
        
        (user_id, booker_name, surname, nickname, phone, booking_price, rent_dur, 
         ins_fee, photo, review, r_type) = tenant_data
         
        # คำนวณค่าใช้จ่ายสำหรับบิลนี้
        water_cost = water_units * 7  # อัตราค่าน้ำ
        elec_cost = elec_units * 4    # อัตราค่าไฟ
        total_monthly_cost = water_cost + elec_cost # รวมเฉพาะค่าน้ำ + ค่าไฟ

        try:
            conn_save = sqlite3.connect("goodnight191.db")
            cursor_save = conn_save.cursor()
            
            # [แก้ไข] เปลี่ยนเป็น INSERT ธรรมดา
            cursor_save.execute(""" 
                INSERT INTO my_room (
                    user_id, room_number, booker_name, surname, nickname, phone, 
                    price, rent, insurance_fee, 
                    user_photo, review, 
                    year, month, room_type, 
                    water_units, water_cost, 
                    electricity_units, electricity_cost, 
                    total_cost, slip_month, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                user_id, room_number, booker_name, surname, nickname, phone,
                booking_price, rent_dur, ins_fee,
                photo, review,
                year, month_num, r_type,
                water_units, water_cost,
                elec_units, elec_cost,
                total_monthly_cost,
                None,
                datetime.datetime.now()
            ))

            conn_save.commit()
            messagebox.showinfo("สำเร็จ", "บันทึกข้อมูลเรียบร้อยแล้ว!", parent=account_window)
            window.destroy()
            refresh_table(use_filter=False) # รีเฟรชและแสดงข้อมูลทั้งหมด
        except Exception as e:
            messagebox.showerror("ข้อผิดพลาด", f"เกิดข้อผิดพลาดในการบันทึก: {str(e)}", parent=window)
        finally:
            if conn_save:
                conn_save.close()

    # --- View Slip ---
    def view_slip_():
        selected_item = table.selection()
        if not selected_item:
            messagebox.showerror("ข้อผิดพลาด", "กรุณาเลือกรายการที่ต้องการดูสลิป", parent=account_window)
            return

        transaction_id = selected_item[0]
        
        try:
            conn_slip = sqlite3.connect("goodnight191.db")
            cursor_slip = conn_slip.cursor()

            # ดึงข้อมูลจาก my_room
            cursor_slip.execute("""
                SELECT slip_month, room_number, month, year,
                       water_units, water_cost, electricity_units, electricity_cost
                FROM my_room WHERE transaction_id = ?
            """, (transaction_id,))
            result = cursor_slip.fetchone()

            if not result:
                messagebox.showerror("ผิดพลาด", "ไม่พบข้อมูลธุรกรรม", parent=account_window)
                conn_slip.close()
                return

            slip_month_data, room_num, month_num, year_num, w_units, w_cost, e_units, e_cost = result

            # ตรวจว่ามีค่าน้ำค่าไฟหรือไม่
            has_utilities = any([
                safe_float(w_units) > 0,
                safe_float(w_cost) > 0,
                safe_float(e_units) > 0,
                safe_float(e_cost) > 0
            ])

            # ถ้ามีค่าน้ำ-ไฟ → ใช้สลิปจาก my_room
            if has_utilities and slip_month_data:
                slip_data = slip_month_data
            else:
                # ถ้าไม่มีค่าน้ำ-ไฟ → ใช้สลิปจาก rooms.slip_image
                cursor_slip.execute("SELECT slip_image FROM rooms WHERE room_number = ?", (room_num,))
                slip_from_room = cursor_slip.fetchone()
                slip_data = slip_from_room[0] if slip_from_room else None

            conn_slip.close()

            if slip_data:
                month_name = thai_months_reversed.get(month_num, "N/A")
                slip_window = ctk.CTkToplevel(account_window)
                slip_window.title(f"สลิปห้อง {room_num} เดือน {month_name}/{year_num}")

                img = Image.open(io.BytesIO(slip_data)).resize((400, 500), Image.LANCZOS)
                img_photo = ImageTk.PhotoImage(img)

                label = ctk.CTkLabel(slip_window, image=img_photo, text="")
                label.image = img_photo
                label.pack(pady=10)
            else:
                messagebox.showinfo("ไม่มีสลิป", "ไม่มีสลิปสำหรับรายการนี้", parent=account_window)

        except Exception as e:
            messagebox.showerror("ข้อผิดพลาด", f"เกิดข้อผิดพลาด: {str(e)}", parent=account_window)
        finally:
            if conn_slip:
                conn_slip.close()

    # ---  Delete Data ---
    def delete_account_data():
        selected_items = table.selection()
        if not selected_items:
            messagebox.showerror("ข้อผิดพลาด", "กรุณาเลือกข้อมูลที่ต้องการลบ", parent=account_window)
            return
        
        confirm = messagebox.askyesno("ยืนยันการลบ", f"คุณแน่ใจหรือไม่ว่าต้องการลบ {len(selected_items)} รายการที่เลือก?", parent=account_window)
        if not confirm:
            return
        
        try:
            conn_del = sqlite3.connect("goodnight191.db")
            cursor_del = conn_del.cursor()

            for item_id in selected_items:
                cursor_del.execute("DELETE FROM my_room WHERE transaction_id = ?", (item_id,))

            conn_del.commit()
            conn_del.close()
            messagebox.showinfo("สำเร็จ", "ลบข้อมูลที่เลือกเรียบร้อยแล้ว!", parent=account_window)
            refresh_table(use_filter=False)
        except Exception as e:
            messagebox.showerror("ข้อผิดพลาด", f"เกิดข้อผิดพลาด: {str(e)}", parent=account_window)

    # --- โหลดข้อมูลเริ่มต้นเพื่อแสดงข้อมูลทั้งหมด ---
    refresh_table(use_filter=False)

def open_customer():
    """ฟังก์ชันเปิดหน้าต่าง 'รายละเอียดผู้เข้าพัก' (เวอร์ชันล่าสุด)"""
    customer_window = ctk.CTkToplevel(app)
    customer_window.title("จัดการรายละเอียดผู้เข้าพัก")
    customer_window.geometry("1100x600")

    customer_label = ctk.CTkLabel(customer_window, text="จัดการรายละเอียดผู้เข้าพัก", font=("FC Minimal Regular", 30))
    customer_label.pack(pady=10,)

    # --- Treeview แสดงรายชื่อผู้พัก (1 ห้องต่อ 1 บรรทัด จากตาราง rooms) ---
    columns = ("หมายเลขห้อง", "ชื่อจริง", "นามสกุล", "ชื่อเล่น", "เบอร์โทร", "รีวิว", "รูปภาพ")
    style = ttk.Style()
    style.configure("Customer.Treeview.Heading", font=("FC Minimal Regular", 18, "bold"))
    style.configure("Customer.Treeview", font=("FC Minimal Regular", 18))
    tree = ttk.Treeview(customer_window, columns=columns, show="headings", style="Customer.Treeview")
    tree.pack(fill="both", expand=True, padx=10, pady=10)

    for col in columns:
        tree.heading(col, text=col)
    tree.column("หมายเลขห้อง", width=100, anchor="center")
    tree.column("เบอร์โทร", width=120)
    tree.column("รูปภาพ", width=80, anchor="center")
    tree.column("รีวิว", width=250)
    
    def refresh_customer_table():
        """ดึงข้อมูลผู้พักที่ 'ไม่ว่าง' จากตาราง 'rooms' มาแสดง"""
        for item in tree.get_children():
            tree.delete(item)
            
        try:
            conn = sqlite3.connect("goodnight191.db")
            cursor = conn.cursor()
            
            # ดึงข้อมูลผู้พักจากตาราง rooms ที่สถานะไม่ว่าง
            cursor.execute("""
                SELECT room_number, booker_name, surname, nickname, phone 
                FROM rooms 
                WHERE status = 'ไม่ว่าง' ORDER BY room_number
            """)
            residents = cursor.fetchall()
            
            for res in residents:
                room_num, name, sname, nname, phone_num = res
                
                # ตรวจสอบว่ามีรูปภาพและรีวิวในตาราง my_room หรือไม่
                cursor.execute("SELECT review, user_photo FROM my_room WHERE room_number = ? ORDER BY created_at ASC LIMIT 1", (room_num,))
                extra_info = cursor.fetchone()
                review_text = extra_info[0] if extra_info and extra_info[0] else ""
                photo_status = "(มีรูป)" if extra_info and extra_info[1] else "(ไม่มี)"
                
                tree.insert("", "end", values=(room_num, name, sname, nname, phone_num, review_text, photo_status))

        except sqlite3.Error as e:
            messagebox.showerror("Database Error", f"ไม่สามารถดึงข้อมูลผู้เข้าพักได้: {e}", parent=customer_window)
        finally:
            if conn:
                conn.close()

    def show_photo(event=None):
        """ฟังก์ชันสำหรับดูรูปภาพ (จากปุ่มและดับเบิลคลิก)"""
        selected = tree.selection()
        if not selected:
            messagebox.showwarning("คำเตือน", "กรุณาเลือกผู้พักที่ต้องการดูรูปภาพ", parent=customer_window)
            return

        room_number = tree.item(selected[0])["values"][0]

        try:
            conn = sqlite3.connect("goodnight191.db")
            cursor = conn.cursor()
            cursor.execute("SELECT user_photo FROM my_room WHERE room_number = ? AND user_photo IS NOT NULL ORDER BY created_at DESC LIMIT 1", (room_number,))
            result = cursor.fetchone()

            if result and result[0]:
                image_data = result[0]
                photo_window = ctk.CTkToplevel(customer_window)
                photo_window.title(f"รูปภาพผู้พักห้อง {room_number}")
                
                img = Image.open(io.BytesIO(image_data)).resize((400, 400), Image.LANCZOS)
                photo = ImageTk.PhotoImage(img)
                
                label = ctk.CTkLabel(photo_window, image=photo, text="")
                label.image = photo
                label.pack(padx=10, pady=10)
            else:
                messagebox.showinfo("ไม่มีรูปภาพ", "ผู้เข้าพักนี้ยังไม่มีรูปภาพในระบบ", parent=customer_window)
        except Exception as e:
            messagebox.showerror("ผิดพลาด", str(e), parent=customer_window)
        finally:
            if conn:
                conn.close()
    
    tree.bind("<Double-1>", show_photo)

    def edit_selected_customer():
        """ฟังก์ชันสำหรับแก้ไขข้อมูลผู้พัก"""
        selected = tree.selection()
        if not selected:
            messagebox.showwarning("คำเตือน", "กรุณาเลือกผู้พักที่ต้องการแก้ไขข้อมูล", parent=customer_window)
            return

        data = tree.item(selected[0])["values"]
        room_num, name, sname, nname, phone_num, _, _ = data
        
        edit_window = ctk.CTkToplevel(customer_window)
        edit_window.title(f"แก้ไขข้อมูลห้อง {room_num}" )
        edit_window.geometry("400x400")

        ctk.CTkLabel(edit_window, text=f"กำลังแก้ไขข้อมูลห้อง: {room_num}", font=("FC Minimal Regular", 18, "bold")).pack(pady=10)

        ctk.CTkLabel(edit_window, text="ชื่อจริง:",font=("FC Minimal Regular", 25)).pack(pady=(10,0))
        name_entry_edit = ctk.CTkEntry(edit_window, width=250 ,font=("FC Minimal Regular", 22))
        name_entry_edit.insert(0, name)
        name_entry_edit.pack()

        ctk.CTkLabel(edit_window, text="นามสกุล:",font=("FC Minimal Regular", 25)).pack(pady=(10,0))
        surname_entry_edit = ctk.CTkEntry(edit_window, width=250 ,font=("FC Minimal Regular", 22))
        surname_entry_edit.insert(0, sname)
        surname_entry_edit.pack()
        
        ctk.CTkLabel(edit_window, text="ชื่อเล่น:",font=("FC Minimal Regular", 25)).pack(pady=(10,0))
        nickname_entry_edit = ctk.CTkEntry(edit_window, width=250 ,font=("FC Minimal Regular", 22))
        nickname_entry_edit.insert(0, nname)
        nickname_entry_edit.pack()

        def save_changes():
            new_name = name_entry_edit.get()
            new_surname = surname_entry_edit.get()
            new_nickname = nickname_entry_edit.get()
            
            if not all([new_name, new_surname]):
                messagebox.showerror("ข้อมูลไม่ครบ", "กรุณากรอกชื่อ และ นามสกุล", parent=edit_window)
                return

            try:
                conn = sqlite3.connect("goodnight191.db")
                cursor = conn.cursor()
                
                # อัปเดตทั้ง 2 ตารางเพื่อให้ข้อมูลตรงกัน
                cursor.execute("UPDATE rooms SET booker_name=?, surname=?, nickname=? WHERE room_number=?", 
                               (new_name, new_surname, new_nickname, room_num))
                
                cursor.execute("UPDATE my_room SET booker_name=?, surname=?, nickname=? WHERE room_number=?", 
                               (new_name, new_surname, new_nickname, room_num))
                
                conn.commit()
                messagebox.showinfo("สำเร็จ", "แก้ไขข้อมูลเรียบร้อยแล้ว", parent=customer_window)
                edit_window.destroy()
                refresh_customer_table()
            except Exception as e:
                messagebox.showerror("ผิดพลาด", f"ไม่สามารถบันทึกการเปลี่ยนแปลงได้: {e}", parent=edit_window)
            finally:
                if conn:
                    conn.close()

        ctk.CTkButton(edit_window, text="บันทึกการเปลี่ยนแปลง",font=("FC Minimal Regular", 20), command=save_changes).pack(pady=20)

    def open_review_window():
        """เปิดหน้าต่างสำหรับเพิ่ม/แก้ไขรีวิว"""
        selected = tree.selection()
        if not selected:
            messagebox.showwarning("คำเตือน", "กรุณาเลือกรายการเพื่อเพิ่มรีวิว", parent=customer_window)
            return

        item_values = tree.item(selected[0])["values"]
        room_number = item_values[0]
        current_review = item_values[5]

        review_window = ctk.CTkToplevel(customer_window)
        review_window.title(f"เพิ่ม/แก้ไขรีวิว - ห้อง {room_number}")
        review_window.geometry("400x300")
        
        ctk.CTkLabel(review_window, text=f"รีวิวสำหรับผู้พักห้อง {room_number}", font=("FC Minimal Regular", 25)).pack(pady=10)
        review_textbox = ctk.CTkTextbox(review_window, width=350, height=150, font=("FC Minimal Regular", 20))
        review_textbox.pack(pady=5, padx=10, fill="both", expand=True)
        if current_review:
            review_textbox.insert("1.0", current_review)

        def save_review():
            new_review = review_textbox.get("1.0", "end-1c")
            try:
                conn = sqlite3.connect("goodnight191.db")
                cursor = conn.cursor()
                cursor.execute("UPDATE my_room SET review = ? WHERE room_number = ?", (new_review, room_number))
                conn.commit()
                messagebox.showinfo("สำเร็จ", "บันทึกรีวิวเรียบร้อยแล้ว", parent=review_window)
                review_window.destroy()
                refresh_customer_table()
            except Exception as e:
                messagebox.showerror("ผิดพลาด", f"ไม่สามารถบันทึกรีวิวได้: {e}", parent=review_window)
            finally:
                if conn:
                    conn.close()

        ctk.CTkButton(review_window, text="บันทึกรีวิว", command=save_review).pack(pady=10)

    def move_out_customer():
        """ฟังก์ชันสำหรับย้ายผู้พักออก"""
        selected = tree.selection()
        if not selected:
            messagebox.showwarning("คำเตือน", "กรุณาเลือกผู้พักที่จะย้ายออก", parent=customer_window)
            return

        room_to_delete = tree.item(selected[0])["values"][0]
        confirm_msg = f"คุณต้องการย้ายผู้พักออกจากห้อง {room_to_delete} ใช่หรือไม่?\nการดำเนินการนี้จะลบข้อมูลทางการเงินทั้งหมดและย้ายผู้พักไปไว้ในประวัติ"
        if not messagebox.askyesno("ยืนยันการย้ายออก", confirm_msg, parent=customer_window):
            return

        try:
            conn = sqlite3.connect("goodnight191.db")
            cursor = conn.cursor()
            
            cursor.execute("SELECT booker_name, surname, nickname, phone, review FROM my_room WHERE room_number = ? ORDER BY created_at DESC LIMIT 1", (room_to_delete,))
            cust_data = cursor.fetchone()
            if cust_data:
                cursor.execute("INSERT INTO deleted_customer (first_name, last_name, nickname, phone_number, room, review) VALUES (?, ?, ?, ?, ?, ?)",
                               (cust_data[0], cust_data[1], cust_data[2], cust_data[3], room_to_delete, cust_data[4]))

            cursor.execute("DELETE FROM my_room WHERE room_number = ?", (room_to_delete,))
            cursor.execute("UPDATE rooms SET status = 'ว่าง', booker_name = NULL, surname = NULL, nickname = NULL, phone = NULL, price = NULL WHERE room_number = ?", (room_to_delete,))
            conn.commit()
            messagebox.showinfo("สำเร็จ", f"ย้ายผู้พักออกจากห้อง {room_to_delete} เรียบร้อยแล้ว", parent=customer_window)
            refresh_customer_table()
        except Exception as e:
            messagebox.showerror("ผิดพลาด", f"ไม่สามารถย้ายผู้พักออกได้: {e}", parent=customer_window)
        finally:
            if conn:
                conn.close()

    # --- Frame สำหรับปุ่มดำเนินการ ---
    button_frame = ctk.CTkFrame(customer_window)
    button_frame.pack(pady=10, fill="x", padx=10)
    
    ctk.CTkButton(button_frame, text="แก้ไขข้อมูล",font=("FC Minimal Regular", 20), command=edit_selected_customer).pack(side="left", padx=5, expand=True)
    ctk.CTkButton(button_frame, text="ดูรูปภาพ",font=("FC Minimal Regular", 20), command=show_photo).pack(side="left", padx=5, expand=True)
    ctk.CTkButton(button_frame, text="เพิ่ม/แก้ไขรีวิว",font=("FC Minimal Regular", 20), command=open_review_window).pack(side="left", padx=5, expand=True)
    ctk.CTkButton(button_frame, text="ย้ายผู้พักออก",font=("FC Minimal Regular", 20), command=move_out_customer, fg_color="red").pack(side="left", padx=5, expand=True)
    
    refresh_customer_table()
    customer_window.protocol("WM_DELETE_WINDOW", customer_window.destroy)


def add_new_room():
    """หน้าต่างจัดการข้อมูลผู้เข้าพัก"""
    add_room_window = ctk.CTkToplevel(app)
    add_room_window.title("เพิ่มห้องใหม่")
    add_room_window.geometry("400x350")

    ctk.CTkLabel(add_room_window, text="เลือกชั้น:",font=("FC Minimal Regular", 25)).pack(pady=5)
    floor_var = ctk.StringVar()
    floor_menu = ctk.CTkOptionMenu(add_room_window, variable=floor_var, values=["2", "3", "4", "5"])
    floor_menu.pack(pady=5)

    ctk.CTkLabel(add_room_window, text="หมายเลขห้อง:",font=("FC Minimal Regular", 25)).pack(pady=5)
    room_number_entry = ctk.CTkEntry(add_room_window)
    room_number_entry.pack(pady=5)

    ctk.CTkLabel(add_room_window, text="ประเภทห้อง:",font=("FC Minimal Regular", 25)).pack(pady=5)
    room_type_entry = ctk.CTkEntry(add_room_window)
    room_type_entry.pack(pady=5)

    # [แก้ไข] เปลี่ยนป้ายกำกับเป็น "ราคาต่อเดือน"
    ctk.CTkLabel(add_room_window, text="ราคาต่อเดือน:",font=("FC Minimal Regular", 25)).pack(pady=5)
    monthly_rate_entry = ctk.CTkEntry(add_room_window)
    monthly_rate_entry.pack(pady=5)

    def save_room():
        floor = floor_var.get()
        room_number = room_number_entry.get()
        room_type = room_type_entry.get()
        monthly_rate = monthly_rate_entry.get()

        if not all([floor, room_number, room_type, monthly_rate]):
            messagebox.showerror("ข้อผิดพลาด", "กรุณากรอกข้อมูลให้ครบถ้วน")
            return

        try:
            # [แก้ไข] ระบุชื่อคอลัมน์ให้ชัดเจน และเพิ่มเฉพาะข้อมูลที่จำเป็น
            cursor.execute("""
                INSERT INTO rooms (room_number, floor, room_type, monthly_rate, status) 
                VALUES (?, ?, ?, ?, ?)
            """, (room_number, floor, room_type, int(monthly_rate), "ว่าง"))
            conn.commit()
            messagebox.showinfo("สำเร็จ", "เพิ่มห้องใหม่สำเร็จ!")
            add_room_window.destroy()
        except sqlite3.IntegrityError:
            messagebox.showerror("ข้อผิดพลาด", "ห้องนี้มีอยู่แล้ว")
        except ValueError:
            messagebox.showerror("ข้อผิดพลาด", "ราคาต่อเดือนต้องเป็นตัวเลข")
        except Exception as e:
            messagebox.showerror("ข้อผิดพลาด", f"เกิดข้อผิดพลาด: {e}")

    ctk.CTkButton(add_room_window, text="บันทึก",font=("FC Minimal Regular", 20), command=save_room).pack(pady=10)

# สร้างหน้าแอดมินเข้ามา (หลังจากล็อกอิน)
admin_frame = ctk.CTkFrame(app,fg_color="#f7bfd5", width=1800, height=1080)

admin_label = ctk.CTkLabel(admin_frame, text="Good Night Apartment(Admin)", font=header_font , text_color="black") 
admin_label.pack(side="top", anchor="w", padx=20, pady=10)

checkroom_label = ctk.CTkButton(admin_frame, text="เช็คห้องว่าง", font=("FC Minimal Regular", 40), fg_color="#000000", text_color="white" ,command=open_check_room,corner_radius = 50,width=500 , height=100)
checkroom_label.pack(pady=(50, 10))

account_label = ctk.CTkButton(admin_frame, text="บัญชี", font=("FC Minimal Regular", 40), fg_color="#000000", text_color="white" ,command=open_account , corner_radius = 50,width=500 , height=100)
account_label.pack(pady=(50, 10))

customer_label = ctk.CTkButton(admin_frame, text="รายละเอียดผู้เข้าพัก", font=("FC Minimal Regular", 40), fg_color="#000000", text_color="white" ,command=open_customer , corner_radius = 50,width=500 , height=100)
customer_label.pack(pady=(50, 10))

room_details_admin_label = ctk.CTkButton(admin_frame, text="เพิ่มห้องพัก", font=("FC Minimal Regular", 40), fg_color="#000000", text_color="white" ,command=add_new_room , corner_radius = 50,width=500 , height=100)
room_details_admin_label.pack(pady=(50, 10))


# สร้างปุ่ม ออกจากระบบ Admin
logoutadmin_frame = ctk.CTkFrame(app) # ทำให้เป็น child ของ app
logoutadmin_button = ctk.CTkButton(admin_frame, text="ออกจากระบบ", font=ctk.CTkFont(family="FC Minimal Regular", size=30), fg_color="#AAC5D6", text_color="black", command=logout_admin)
logoutadmin_button.place(relx=1, rely=0, anchor="ne", x=-10, y=10)

footeradmin_frame = ctk.CTkFrame(app)  # ทำให้เป็น child ของ app
footeradmin_label = ctk.CTkLabel(footer_frame, text="Good Night Apartment ") 
footer_label.pack(pady=5)


# เริ่มต้นแสดงหน้าแรก
main_frame.pack(fill="both", expand=True)
footer_frame.pack(fill='x', pady=10)

# เริ่มต้นแสดงหน้าแรก
show_main_frame()

# เริ่มต้นแอปพลิเคชันด้วย mainloop เพียงตัวเดียว
app.mainloop()

# ปิดการเชื่อมต่อฐานข้อมูลเมื่อโปรแกรมปิด
conn.close()