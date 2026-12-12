import tkinter as tk
import threading
import time
import ctypes
import pymem

PLAYER_PED_PTR = 0xB6F5F0

# รหัสปุ่มบน Windows (Virtual-Key Codes)
VK_F9 = 0x78
VK_ADD = 0x6B       # ปุ่ม + บน Numpad
VK_SUBTRACT = 0x6D  # ปุ่ม - บน Numpad
VK_OEM_PLUS = 0xBB  # ปุ่ม =/+ แถวบน
VK_OEM_MINUS = 0xBD # ปุ่ม -/_ แถวบน

pm = None
target_speed = 1.1  # เริ่มต้นที่ 1.1x (ปรับแบบเนียนๆ)
is_active = False
is_connected = False
running = True

def connect_game():
    global pm, is_connected
    try:
        if pm is None:
            pm = pymem.Pymem("gta_sa.exe")
        pm.read_int(PLAYER_PED_PTR)
        if not is_connected:
            is_connected = True
            root.after(0, update_ui)
        return True
    except Exception:
        pm = None
        if is_connected:
            is_connected = False
            root.after(0, update_ui)
        return False

def set_player_anim_speed(speed_val):
    if not connect_game():
        return
    try:
        ped = pm.read_int(PLAYER_PED_PTR)
        if ped:
            clump = pm.read_int(ped + 0x18)
            if clump:
                plugin_offset = pm.read_int(0xB5F878)
                blend_data = pm.read_int(clump + plugin_offset)
                if blend_data:
                    assoc_head = blend_data + 0x04
                    curr_node = pm.read_int(assoc_head)
                    while curr_node and curr_node != assoc_head:
                        assoc = curr_node - 0x04
                        pm.write_float(assoc + 0x24, speed_val)
                        curr_node = pm.read_int(curr_node)
    except Exception:
        pass

def change_speed_step(delta):
    global target_speed
    new_val = round(target_speed + delta, 1)
    if new_val < 1.0:
        new_val = 1.0
    elif new_val > 3.0:
        new_val = 3.0
    target_speed = new_val
    root.after(0, lambda: slider.set(target_speed))
    root.after(0, update_ui)

def worker_loop():
    global is_active, running
    user32 = ctypes.windll.user32
    prev_f9 = False
    prev_plus = False
    prev_minus = False
    check_timer = 0

    while running:
        # เช็กการเชื่อมต่อเกมทุกๆ 1 วินาที
        check_timer += 1
        if check_timer >= 100:
            connect_game()
            check_timer = 0

        # ตรวจจับปุ่ม F9 (เปิด/ปิด)
        f9_down = bool(user32.GetAsyncKeyState(VK_F9) & 0x8000)
        if f9_down and not prev_f9:
            is_active = not is_active
            if not is_active:
                set_player_anim_speed(1.0)
            root.after(0, update_ui)
        prev_f9 = f9_down

        # ตรวจจับปุ่ม + (เพิ่มความเร็วทีละ 0.1x)
        plus_down = bool((user32.GetAsyncKeyState(VK_ADD) & 0x8000) or (user32.GetAsyncKeyState(VK_OEM_PLUS) & 0x8000))
        if plus_down and not prev_plus:
            change_speed_step(0.1)
        prev_plus = plus_down

        # ตรวจจับปุ่ม - (ลดความเร็วทีละ 0.1x)
        minus_down = bool((user32.GetAsyncKeyState(VK_SUBTRACT) & 0x8000) or (user32.GetAsyncKeyState(VK_OEM_MINUS) & 0x8000))
        if minus_down and not prev_minus:
            change_speed_step(-0.1)
        prev_minus = minus_down

        # เขียนค่าความเร็วต่อเนื่องเมื่อเปิดใช้งาน
        if is_active:
            set_player_anim_speed(target_speed)

        time.sleep(0.01)

def update_ui():
    if is_connected:
        lbl_conn.config(text="การเชื่อมต่อ: พบเกม gta_sa.exe แล้ว", fg="green")
    else:
        lbl_conn.config(text="การเชื่อมต่อ: กำลังรอเปิดเกม gta_sa.exe...", fg="orange")

    if is_active:
        lbl_mode.config(text="สถานะ [F9]: เปิดใช้งาน (เร่งความเร็ว)", fg="green")
        btn_toggle.config(text="ปิดความเร็ว (F9)")
    else:
        lbl_mode.config(text="สถานะ [F9]: ปิดใช้งาน (ความเร็วปกติ 1.0x)", fg="red")
        btn_toggle.config(text="เปิดความเร็ว (F9)")

    lbl_status.config(text=f"ความเร็วที่ตั้งไว้: {target_speed:.1f}x  (กด + / - เพื่อปรับทีละ 0.1)")

def on_slider_change(val):
    global target_speed
    target_speed = round(float(val), 1)
    update_ui()

def toggle_button():
    global is_active
    is_active = not is_active
    if not is_active:
        set_player_anim_speed(1.0)
    update_ui()

def on_closing():
    global running
    running = False
    set_player_anim_speed(1.0)
    root.destroy()

threading.Thread(target=worker_loop, daemon=True).start()

root = tk.Tk()
root.title("GTA SA Player Speed Panel")
root.geometry("360x220")
root.attributes("-topmost", True)
root.protocol("WM_DELETE_WINDOW", on_closing)

tk.Label(root, text="GTA SA วิ่งไว / ตีไว (เฉพาะตัวละคร)", font=("Tahoma", 11, "bold")).pack(pady=6)

lbl_conn = tk.Label(root, text="การเชื่อมต่อ: กำลังรอเปิดเกม gta_sa.exe...", font=("Tahoma", 9), fg="orange")
lbl_conn.pack()

lbl_mode = tk.Label(root, text="สถานะ [F9]: ปิดใช้งาน (ความเร็วปกติ 1.0x)", font=("Tahoma", 9, "bold"), fg="red")
lbl_mode.pack(pady=2)

lbl_status = tk.Label(root, text="ความเร็วที่ตั้งไว้: 1.1x  (กด + / - เพื่อปรับทีละ 0.1)", font=("Tahoma", 9))
lbl_status.pack(pady=2)

slider = tk.Scale(root, from_=1.0, to=3.0, resolution=0.1, orient="horizontal", length=270, command=on_slider_change)
slider.set(1.1)
slider.pack(pady=4)

btn_toggle = tk.Button(root, text="เปิดความเร็ว (F9)", command=toggle_button, width=20)
btn_toggle.pack(pady=6)

root.mainloop()
