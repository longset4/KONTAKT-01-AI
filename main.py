import shutil
from tkinter import filedialog
from datetime import datetime
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageTk
import winsound
import os
import random
import threading
import time
import tkinter as tk
import customtkinter as ctk

import storage
import ai_service

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class DatingApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.current_account: str | None = None
        self.title("КОНТАКТ // 01")
        self.geometry("440x720")
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.on_app_close)

        self.user_gender = "male"
        self.user_name = ""
        self.user_age = ""
        self.user_bio = ""
        self.user_photo = ""
        self.user_photos: list[str] = []

        self.target_gender = "female"
        self.swiped_ids: list[str] = []
        self.profiles: list[dict] = []
        self.current_index = 0
        self.matches: list[dict] = []
        self.active_chat: dict | None = None

        self.show_disclaimer_screen()

    def apply_restored_state(self, state: dict):
        self.user_name = state["user_name"]
        self.user_age = state["user_age"]
        self.user_bio = state["user_bio"]
        self.user_photo = state.get("user_photo", "")
        self.user_photos = state.get("user_photos", [])
        self.user_gender = state["user_gender"]
        self.target_gender = state["target_gender"]
        self.swiped_ids = state["swiped_ids"]
        self.profiles = state["profiles"]
        self.matches = state["matches"]
        self.current_index = 0

    def save_progress(self):
        if not self.current_account:
            return
        storage.save_user_state(self.current_account, {
            "user_name": self.user_name,
            "user_age": self.user_age,
            "user_bio": self.user_bio,
            "user_gender": self.user_gender,
            "target_gender": self.target_gender,
            "swiped_ids": self.swiped_ids,
            "matches": self.matches,
            "user_photo": self.user_photo,
            "user_photos": self.user_photos,
        })

    def clear_window(self):
        for widget in self.winfo_children():
            widget.destroy()

    def on_app_close(self):
        self.save_progress()
        self.destroy()

    def show_auth_screen(self):
        self.clear_window()
        self.configure(fg_color="#0b0b0c")

        top_bar = ctk.CTkFrame(self, fg_color="#141416", height=36, corner_radius=0)
        top_bar.pack(fill="x")
        ctk.CTkLabel(
            top_bar, text="SYS // AUTH_GATEWAY v2.0",
            font=("Consolas", 11, "bold"), text_color="#ccff00"
        ).pack(side="left", padx=14, pady=6)

        ctk.CTkLabel(
            self, text="КОНТАКТ // ВХОД", font=("Consolas", 28, "bold"), text_color="#f4f4f5"
        ).pack(pady=(45, 4))

        ctk.CTkLabel(
            self, text="[ локальная база аккаунтов ]", font=("Consolas", 12), text_color="#71717a"
        ).pack(pady=(0, 26))

        frame = ctk.CTkFrame(
            self, fg_color="#121214", corner_radius=4, border_width=2, border_color="#27272a"
        )
        frame.pack(padx=26, pady=(0, 40), fill="both", expand=True)

        ctk.CTkLabel(frame, text="> ЛОГИН:", font=("Consolas", 13, "bold"), text_color="#a1a1aa").pack(anchor="w",
                                                                                                       padx=24,
                                                                                                       pady=(28, 6))
        self.auth_login_entry = ctk.CTkEntry(
            frame, placeholder_text="Логин...", height=38,
            font=("Consolas", 13), fg_color="#09090b", border_color="#3f3f46", corner_radius=4
        )
        self.auth_login_entry.pack(fill="x", padx=24)

        ctk.CTkLabel(frame, text="> ПАРОЛЬ:", font=("Consolas", 13, "bold"), text_color="#a1a1aa").pack(anchor="w",
                                                                                                        padx=24,
                                                                                                        pady=(18, 6))
        pass_row = ctk.CTkFrame(frame, fg_color="transparent")
        pass_row.pack(fill="x", padx=26, pady=(0, 12))

        self.auth_pass_entry = ctk.CTkEntry(
            pass_row, placeholder_text="Пароль...", show="*", height=38,
            font=("Consolas", 13), fg_color="#09090b", border_color="#3f3f46", corner_radius=4
        )
        self.auth_pass_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.auth_pass_entry.bind("<Return>", lambda e: self.handle_login())

        def make_eye_icon(crossed: bool, color: str):
            img = Image.new("RGBA", (22, 22), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            d.arc((2, 6, 20, 16), start=180, end=360, fill=color, width=2)
            d.arc((2, 6, 20, 16), start=0, end=180, fill=color, width=2)
            d.ellipse((8, 8, 14, 14), outline=color, width=2)
            if crossed:
                d.line((3, 19, 19, 3), fill=color, width=2)
            return ctk.CTkImage(img, size=(20, 20))

        eye_closed_img = make_eye_icon(False, "#a1a1aa")
        eye_open_img = make_eye_icon(True, "#ccff00")

        self._pass_visible = False

        def toggle_pass_visibility():
            self._pass_visible = not self._pass_visible
            if self._pass_visible:
                self.auth_pass_entry.configure(show="")
                eye_btn.configure(image=eye_open_img, border_color="#ccff00")
            else:
                self.auth_pass_entry.configure(show="*")
                eye_btn.configure(image=eye_closed_img, border_color="#3f3f46")

        eye_btn = ctk.CTkButton(
            pass_row, text="", image=eye_closed_img, width=40, height=38, corner_radius=4,
            fg_color="#09090b", hover_color="#18181b",
            border_width=1, border_color="#3f3f46",
            command=toggle_pass_visibility
        )
        eye_btn.pack(side="right")

        self.auth_error_lbl = ctk.CTkLabel(frame, text="", font=("Consolas", 12, "bold"), text_color="#ef4444")
        self.auth_error_lbl.pack(pady=(12, 4))

        ctk.CTkLabel(
            frame,
            text="18+ // Все персонажи вымышлены, им есть 18 лет.\nОтветы ИИ носят развлекательный характер и могут содержать нецензурную лексику. Данные хранятся локально.",
            font=("Consolas", 10), text_color="#71717a",
            wraplength=310, justify="center"
        ).pack(pady=(4, 14), padx=16)

        login_btn = ctk.CTkButton(
            frame, text="ВОЙТИ ->", height=44, font=("Consolas", 14, "bold"),
            text_color="#09090b", fg_color="#ccff00", hover_color="#b3e600",
            corner_radius=4, command=self.handle_login
        )
        login_btn.pack(pady=(12, 8), padx=24, fill="x")

        reg_btn = ctk.CTkButton(
            frame, text="[ СОЗДАТЬ АККАУНТ ]", height=40, font=("Consolas", 13, "bold"),
            text_color="#e4e4e7", fg_color="#18181b", hover_color="#27272a",
            border_width=1, border_color="#3f3f46", corner_radius=4, command=self.handle_register
        )
        reg_btn.pack(pady=(4, 20), padx=24, fill="x")

    def fade_window(self, current: float, target: float, step: float = 0.08, on_done=None):
        if abs(target - current) <= step:
            self.attributes("-alpha", target)
            if on_done:
                on_done()
            return
        next_val = current + step if target > current else current - step
        self.attributes("-alpha", round(next_val, 2))
        self.after(18, lambda: self.fade_window(next_val, target, step, on_done))

    def blend_hex(self, c1: str, c2: str, t: float) -> str:
        r1, g1, b1 = int(c1[1:3], 16), int(c1[3:5], 16), int(c1[5:7], 16)
        r2, g2, b2 = int(c2[1:3], 16), int(c2[3:5], 16), int(c2[5:7], 16)
        r = int(r1 + (r2 - r1) * t)
        g = int(g1 + (g2 - g1) * t)
        b = int(b1 + (b2 - b1) * t)
        return f"#{r:02x}{g:02x}{b:02x}"

    def animate_disclaimer(self, step: int, total_steps: int, fade_in: bool = True, on_done=None):
        if not hasattr(self, "disc_title") or not self.disc_title.winfo_exists():
            return

        t = step / total_steps
        if not fade_in:
            t = 1.0 - t

        bg = "#09090b"
        self.disc_box.configure(border_color=self.blend_hex(bg, "#ef4444", t))
        self.disc_title.configure(text_color=self.blend_hex(bg, "#ef4444", t))
        self.disc_body.configure(text_color=self.blend_hex(bg, "#e4e4e7", t))

        if not fade_in and hasattr(self, "disc_btn") and self.disc_btn.winfo_exists():
            self.disc_btn.configure(
                fg_color=self.blend_hex(bg, "#ef4444", t),
                text_color=self.blend_hex(bg, "#09090b", t)
            )

        if step < total_steps:
            self.after(60, lambda: self.animate_disclaimer(step + 1, total_steps, fade_in, on_done))
        elif on_done:
            on_done()

    def reveal_disclaimer_btn(self):
        if not hasattr(self, "disc_box") or not self.disc_box.winfo_exists():
            return
        self.disc_btn = ctk.CTkButton(
            self.disc_box, text="[ МНЕ ЕСТЬ 18 ЛЕТ // ПРИНЯТЬ ]", height=42,
            font=("Consolas", 12, "bold"), text_color="#09090b",
            fg_color="#ef4444", hover_color="#dc2626", corner_radius=4,
            command=self.accept_disclaimer
        )
        self.disc_btn.pack(fill="x", padx=18, pady=(0, 22))

    def show_disclaimer_screen(self):
        self.disc_closing = False
        for w in self.winfo_children():
            w.destroy()

        bg = ctk.CTkFrame(self, fg_color="#09090b", corner_radius=0)
        bg.pack(fill="both", expand=True)

        self.disc_box = ctk.CTkFrame(
            bg, fg_color="#09090b", corner_radius=6,
            border_width=2, border_color="#09090b"
        )
        self.disc_box.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.88)

        self.disc_title = ctk.CTkLabel(
            self.disc_box, text="ДИСКЛЕЙМЕР: 18+",
            font=("Consolas", 20, "bold"), text_color="#09090b"
        )
        self.disc_title.pack(pady=(24, 14), padx=18)

        self.disc_body = ctk.CTkLabel(
            self.disc_box,
            text=(
                "Все персонажи в симуляторе являются вымышленными, всем персонажам исполнилось 18 лет.\n\n"
                "Ответы генерируются локальной нейросетью в реальном времени и могут содержать нецензурную лексику. "
                "Все данные хранятся исключительно локально на вашем устройстве.\n\n"
                "Нажимая кнопку ниже, вы подтверждаете, что вам исполнилось 18 лет, и соглашаетесь с тем, "
                "что автор не несёт ответственности за сгенерированные нейросетью высказывания."
            ),
            font=("Consolas", 12), text_color="#09090b",
            wraplength=310, justify="center"
        )
        self.disc_body.pack(pady=(0, 22), padx=18)

        # появление дисклеймера
        delay_ms = 2000 if storage.is_disclaimer_accepted() else 20000
        self.animate_disclaimer(0, 30, fade_in=True)
        self.after(delay_ms, self.reveal_disclaimer_btn)

    def accept_disclaimer(self):
        if getattr(self, "disc_closing", False):
            return
        self.disc_closing = True
        storage.set_disclaimer_accepted()

        def _switch_screen():
            active_user = storage.get_active_session()
            if active_user:
                self.current_account = active_user
                restored = storage.restore_user_state(active_user)
                if restored:
                    self.apply_restored_state(restored)
                    self.build_main_ui()
                else:
                    self.user_name = active_user
                    self.show_setup_screen()
            else:
                self.show_auth_screen()

        # Медленное растворение текста в чёрный фон (~1.5 сек) перед открытием интерфейса
        self.animate_disclaimer(0, 25, fade_in=False, on_done=_switch_screen)

    def handle_register(self):
        login = self.auth_login_entry.get().strip()
        password = self.auth_pass_entry.get().strip()
        if not login or not password:
            self.auth_error_lbl.configure(text="> ОШИБКА: ВВЕДИ ЛОГИН И ПАРОЛЬ")
            return

        data = storage.load_accounts_raw()
        if login in data["users"]:
            self.auth_error_lbl.configure(text="> ОШИБКА: ЛОГИН УЖЕ ЗАНЯТ")
            return

        data["users"][login] = {"password": storage.hash_password(password), "data": None}
        data["active_session"] = login
        storage.save_accounts_raw(data)

        self.current_account = login
        self.user_name = login
        self.show_setup_screen()

    def handle_login(self):
        login = self.auth_login_entry.get().strip()
        password = self.auth_pass_entry.get().strip()
        data = storage.load_accounts_raw()

        if login not in data["users"] or not storage.verify_user_password(login, password):
            self.auth_error_lbl.configure(text="> ОШИБКА: НЕВЕРНЫЙ ЛОГИН ИЛИ ПАРОЛЬ")
            return

        self.current_account = login
        storage.set_active_session(login)
        restored = storage.restore_user_state(login)
        if restored:
            self.apply_restored_state(restored)
            self.build_main_ui()
        else:
            self.user_name = login
            self.show_setup_screen()

    # Стартовый экран выбора пола и предпочтений
    def show_setup_screen(self):
        self.clear_window()
        self.configure(fg_color="#0b0b0c")

        top_bar = ctk.CTkFrame(self, fg_color="#141416", height=36, corner_radius=0)
        top_bar.pack(fill="x")
        ctk.CTkLabel(
            top_bar, text="SYS // DATING_PROTOCOL v2.4",
            font=("Consolas", 11, "bold"), text_color="#ccff00"
        ).pack(side="left", padx=14, pady=6)

        logo_lbl = ctk.CTkLabel(
            self, text="КОНТАКТ // 01", font=("Consolas", 30, "bold"), text_color="#f4f4f5"
        )
        logo_lbl.pack(pady=(38, 4))

        sub_lbl = ctk.CTkLabel(
            self, text="[ локальная сеть без цензуры ]", font=("Consolas", 12), text_color="#71717a"
        )
        sub_lbl.pack(pady=(0, 24))

        frame = ctk.CTkFrame(
            self, fg_color="#121214", corner_radius=4,
            border_width=2, border_color="#27272a"
        )
        frame.pack(padx=24, pady=(0, 30), fill="both", expand=True)

        ctk.CTkLabel(frame, text="> ПОЗЫВНОЙ:", font=("Consolas", 13, "bold"), text_color="#a1a1aa").pack(anchor="w",
                                                                                                          padx=24,
                                                                                                          pady=(24, 6))
        self.setup_name_entry = ctk.CTkEntry(
            frame, height=40, font=("Consolas", 14, "bold"), text_color="#ccff00",
            fg_color="#09090b", border_color="#3f3f46", border_width=1, corner_radius=4
        )
        self.setup_name_entry.insert(0, self.user_name)
        self.setup_name_entry.pack(fill="x", padx=24)

        ctk.CTkLabel(frame, text="> ТВОЙ ПОЛ:", font=("Consolas", 13, "bold"), text_color="#a1a1aa").pack(anchor="w",
                                                                                                          padx=24,
                                                                                                          pady=(20, 6))
        self.user_gender_var = ctk.StringVar(value="male")
        row1 = ctk.CTkFrame(frame, fg_color="transparent")
        row1.pack(fill="x", padx=24)
        row1.grid_columnconfigure((0, 1), weight=1)

        self.ug_btns = {}
        for idx, (label, val) in enumerate([("Мужчина", "male"), ("Женщина", "female")]):
            btn = ctk.CTkButton(
                row1, text=label, height=38, corner_radius=4, font=("Consolas", 13, "bold"),
                border_width=1, border_color="#3f3f46",
                command=lambda v=val: self.select_user_gender(v)
            )
            btn.grid(row=0, column=idx, padx=(0 if idx == 0 else 4, 0), sticky="ew")
            self.ug_btns[val] = btn
        self.select_user_gender("male")

        ctk.CTkLabel(frame, text="> КОГО ИЩЕМ:", font=("Consolas", 13, "bold"), text_color="#a1a1aa").pack(anchor="w",
                                                                                                           padx=24,
                                                                                                           pady=(20, 6))
        self.target_gender_var = ctk.StringVar(value="female")
        row2 = ctk.CTkFrame(frame, fg_color="transparent")
        row2.pack(fill="x", padx=24)
        row2.grid_columnconfigure((0, 1, 2), weight=1)

        self.tg_btns = {}
        for idx, (label, val) in enumerate([("Девушки", "female"), ("Парни", "male"), ("Все", "all")]):
            btn = ctk.CTkButton(
                row2, text=label, height=38, corner_radius=4, font=("Consolas", 13, "bold"),
                border_width=1, border_color="#3f3f46",
                command=lambda v=val: self.select_target_gender(v)
            )
            btn.grid(row=0, column=idx, padx=(0 if idx == 0 else 4, 0), sticky="ew")
            self.tg_btns[val] = btn
        self.select_target_gender("female")

        start_btn = ctk.CTkButton(
            frame, text="ВОЙТИ В СЕТЬ ->", height=48,
            font=("Consolas", 15, "bold"), text_color="#09090b",
            fg_color="#ccff00", hover_color="#b3e600",
            corner_radius=4, command=self.finish_setup
        )
        start_btn.pack(pady=(34, 20), padx=24, fill="x")

    def select_user_gender(self, val: str):
        self.user_gender_var.set(val)
        for k, btn in self.ug_btns.items():
            if k == val:
                btn.configure(fg_color="#ccff00", hover_color="#b3e600", text_color="#09090b")
            else:
                btn.configure(fg_color="#18181b", hover_color="#27272a", text_color="#e4e4e7")

    def select_target_gender(self, val: str):
        self.target_gender_var.set(val)
        for k, btn in self.tg_btns.items():
            if k == val:
                btn.configure(fg_color="#ccff00", hover_color="#b3e600", text_color="#09090b")
            else:
                btn.configure(fg_color="#18181b", hover_color="#27272a", text_color="#e4e4e7")

    def finish_setup(self):
        self.user_name = self.setup_name_entry.get().strip() or self.current_account or "Аарон"
        self.user_gender = self.user_gender_var.get()
        self.target_gender = self.target_gender_var.get()
        self.swiped_ids = []
        self.matches = []
        self.current_index = 0

        all_p = storage.load_profiles()
        if self.target_gender == "all":
            self.profiles = [p.copy() for p in all_p]
        else:
            self.profiles = [p.copy() for p in all_p if p["gender"] == self.target_gender]

        self.build_main_ui()
        self.save_progress()

    def build_main_ui(self):
        self.clear_window()
        self.configure(fg_color="#0b0b0c")

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=0)

        self.main_area = ctk.CTkFrame(self, fg_color="#0b0b0c", corner_radius=0)
        self.main_area.grid(row=0, column=0, sticky="nsew")

        self.nav_bar = ctk.CTkFrame(self, height=56, fg_color="#121214", corner_radius=0, border_width=1, border_color="#27272a")
        self.nav_bar.grid(row=1, column=0, sticky="ew")
        self.nav_bar.grid_columnconfigure((0, 1, 2), weight=1)

        self.nav_swipe_btn = ctk.CTkButton(
            self.nav_bar, text="[ АНКЕТЫ ]", height=40, font=("Consolas", 13, "bold"),
            corner_radius=4, command=self.show_swipe_screen
        )
        self.nav_swipe_btn.grid(row=0, column=0, padx=6, pady=8, sticky="ew")

        self.nav_chats_btn = ctk.CTkButton(
            self.nav_bar, text="[ ЧАТЫ ]", height=40, font=("Consolas", 13, "bold"),
            corner_radius=4, command=self.show_chats_list_screen
        )
        self.nav_chats_btn.grid(row=0, column=1, padx=6, pady=8, sticky="ew")

        self.nav_profile_btn = ctk.CTkButton(
            self.nav_bar, text="[ ПРОФИЛЬ ]", height=40, font=("Consolas", 13, "bold"),
            corner_radius=4, command=self.show_profile_screen
        )
        self.nav_profile_btn.grid(row=0, column=2, padx=6, pady=8, sticky="ew")

        self.show_swipe_screen()
        self.update_chats_badge()
        self.after(30000, self.proactive_tick)

    def clear_main_area(self):
        for widget in self.main_area.winfo_children():
            widget.destroy()

    def set_active_tab(self, tab: str):
        tabs = {
            "swipe": self.nav_swipe_btn,
            "chats": self.nav_chats_btn,
            "profile": self.nav_profile_btn
        }
        for key, btn in tabs.items():
            if key == tab:
                btn.configure(fg_color="#ccff00", hover_color="#b3e600", text_color="#09090b")
            else:
                btn.configure(fg_color="#18181b", hover_color="#27272a", text_color="#e4e4e7")

    def show_chats_list_screen(self):
        self.clear_main_area()
        self.set_active_tab("chats")
        self.active_chat = None

        title = ctk.CTkLabel(self.main_area, text="// АКТИВНЫЕ_МЭТЧИ", font=("Consolas", 18, "bold"),
                             text_color="#ccff00")
        title.pack(pady=(20, 10))

        self.matches_frame = ctk.CTkScrollableFrame(self.main_area, fg_color="transparent")
        self.matches_frame.pack(pady=6, padx=18, fill="both", expand=True)
        self.update_matches_list()

    def show_profile_screen(self):
        self.clear_main_area()
        self.set_active_tab("profile")
        self.active_chat = None

        title = ctk.CTkLabel(
            self.main_area, text="// ЛИЧНОЕ_ДОСЬЕ", font=("Consolas", 18, "bold"),
            text_color="#ccff00"
        )
        title.pack(pady=(14, 8))

        card = ctk.CTkScrollableFrame(
            self.main_area, fg_color="#121214", corner_radius=4,
            border_width=2, border_color="#27272a"
        )
        card.pack(pady=4, padx=22, fill="both", expand=True)

        avatar_box = ctk.CTkFrame(card, fg_color="#18181b", corner_radius=6, border_width=1, border_color="#27272a")
        avatar_box.pack(fill="x", padx=14, pady=(12, 6))

        user_av_img = self.make_circle_avatar(self.user_photo, (64, 64))
        if user_av_img:
            av_lbl = ctk.CTkLabel(avatar_box, text="", image=user_av_img, cursor="hand2")
            av_lbl.pack(side="left", padx=10, pady=8)
            av_lbl.bind("<Button-1>", lambda e: self.open_photo_viewer())
        else:
            ctk.CTkLabel(
                avatar_box, text="NO\nPHOTO", width=64, height=64,
                fg_color="#09090b", text_color="#71717a", font=("Consolas", 10, "bold"), corner_radius=32
            ).pack(side="left", padx=10, pady=8)

        ctk.CTkButton(
            avatar_box, text="[ ЗАГРУЗИТЬ ФОТО ]", height=34,
            font=("Consolas", 11, "bold"), text_color="#09090b",
            fg_color="#ccff00", hover_color="#b3e600",
            command=self.choose_user_avatar
        ).pack(side="left", padx=(4, 10), pady=8, fill="x", expand=True)

        ctk.CTkLabel(card, text="> ПОЗЫВНОЙ:", font=("Consolas", 13, "bold"), text_color="#a1a1aa").pack(anchor="w",
                                                                                                         padx=14,
                                                                                                         pady=(6, 4))
        self.prof_name_entry = ctk.CTkEntry(
            card, height=36, font=("Consolas", 14, "bold"), text_color="#ccff00",
            fg_color="#09090b", border_color="#3f3f46", corner_radius=4
        )
        self.prof_name_entry.insert(0, self.user_name)
        self.prof_name_entry.pack(fill="x", padx=14)

        ctk.CTkLabel(card, text="> ВОЗРАСТ:", font=("Consolas", 13, "bold"), text_color="#a1a1aa").pack(anchor="w",
                                                                                                        padx=14,
                                                                                                        pady=(10, 4))
        self.prof_age_entry = ctk.CTkEntry(
            card, height=36, font=("Consolas", 14, "bold"), text_color="#ccff00",
            fg_color="#09090b", border_color="#3f3f46", corner_radius=4
        )
        self.prof_age_entry.insert(0, self.user_age)
        self.prof_age_entry.pack(fill="x", padx=14)

        ctk.CTkLabel(card, text="> ДАННЫЕ О СЕБЕ:", font=("Consolas", 13, "bold"), text_color="#a1a1aa").pack(
            anchor="w", padx=14, pady=(10, 4))
        self.prof_bio_box = ctk.CTkTextbox(
            card, height=95, font=("Consolas", 13), text_color="#f4f4f5",
            fg_color="#09090b", border_color="#3f3f46", border_width=1, corner_radius=4, wrap="word"
        )
        self.prof_bio_box.insert("1.0", self.user_bio)
        self.prof_bio_box.pack(fill="x", padx=14)

        save_btn = ctk.CTkButton(
            card, text="СОХРАНИТЬ ДАННЫЕ", height=40, font=("Consolas", 13, "bold"),
            text_color="#09090b", fg_color="#ccff00", hover_color="#b3e600",
            corner_radius=4, command=self.save_profile_data
        )
        save_btn.pack(pady=(14, 8), padx=14, fill="x")

        if storage.is_admin(self.current_account):
            admin_btn = ctk.CTkButton(
                card, text="[ АДМИН-ПАНЕЛЬ // БАЗА АНКЕТ ]", height=36, font=("Consolas", 12, "bold"),
                text_color="#09090b", fg_color="#38bdf8", hover_color="#0284c7",
                corner_radius=4, command=self.show_admin_login_screen
            )
            admin_btn.pack(pady=(0, 8), padx=14, fill="x")

        logout_btn = ctk.CTkButton(
            card, text="[ ВЫЙТИ ИЗ АККАУНТА ]", height=36, font=("Consolas", 12, "bold"),
            text_color="#ef4444", fg_color="#18181b", hover_color="#27272a",
            border_width=1, border_color="#3f3f46", corner_radius=4, command=self.logout_account
        )
        logout_btn.pack(pady=(0, 8), padx=14, fill="x")

        reset_btn = ctk.CTkButton(
            card, text="[ СБРОСИТЬ ЛЕНТУ АНКЕТ ]", height=34, font=("Consolas", 12, "bold"),
            text_color="#fbbf24", fg_color="#18181b", hover_color="#27272a",
            border_width=1, border_color="#3f3f46", corner_radius=4, command=self.reset_swipes
        )
        reset_btn.pack(pady=(0, 12), padx=14, fill="x")

    def make_circle_avatar(self, path: str, size: tuple[int, int] = (64, 64)):
        if not path or not os.path.exists(path):
            return None
        try:
            img = Image.open(path).convert("RGBA")
            img = ImageOps.fit(img, size, method=Image.Resampling.LANCZOS)
            mask = Image.new("L", size, 0)
            draw = ImageDraw.Draw(mask)
            draw.ellipse((0, 0, size[0], size[1]), fill=255)
            img.putalpha(mask)
            return ctk.CTkImage(img, size=size)
        except Exception:
            return None

    def choose_user_avatar(self):
        path = filedialog.askopenfilename(
            title="Выбери фото для аватарки",
            filetypes=[("Изображения", "*.png *.jpg *.jpeg *.webp")]
        )
        if not path:
            return
        user_dir = os.path.join("avatars", "users", self.current_account or "player")
        os.makedirs(user_dir, exist_ok=True)
        ext = os.path.splitext(path)[1] or ".jpg"
        dest = os.path.join(user_dir, f"photo_{int(time.time())}{ext}")
        try:
            shutil.copy2(path, dest)
            self.user_photo = dest
            if dest not in self.user_photos:
                self.user_photos.insert(0, dest)
            self.save_progress()
            self.show_toast_notification("✅ Фото добавлено в галерею!")
            self.show_profile_screen()
        except Exception:
            self.show_toast_notification("⚠️ Не удалось загрузить фото")

    def open_photo_viewer(self, index: int = 0):
        photos = [p for p in self.user_photos if p and os.path.exists(p)]
        if not photos and self.user_photo and os.path.exists(self.user_photo):
            photos = [self.user_photo]
        if not photos:
            return

        state = {"idx": index % len(photos)}
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()

        viewer = ctk.CTkFrame(self, fg_color="#09090b", corner_radius=0)
        viewer.place(relx=0, rely=0, relwidth=1.0, relheight=1.0)
        viewer.lift()

        top = ctk.CTkFrame(viewer, fg_color="#121214", height=46, corner_radius=0)
        top.pack(fill="x")

        title_lbl = ctk.CTkLabel(
            top, text="", font=("Consolas", 13, "bold"), text_color="#ccff00"
        )
        title_lbl.pack(side="left", padx=16, pady=10)

        def close_viewer():
            self.unbind("<Motion>")
            self.unbind("<Left>")
            self.unbind("<Right>")
            self.unbind("<Escape>")
            viewer.destroy()

        ctk.CTkButton(
            top, text="✕", width=36, height=30, font=("Consolas", 14, "bold"),
            fg_color="#18181b", hover_color="#ef4444", text_color="#f4f4f5",
            command=close_viewer
        ).pack(side="right", padx=12, pady=8)

        img_box = ctk.CTkFrame(viewer, fg_color="#09090b", corner_radius=0)
        img_box.pack(fill="both", expand=True)

        photo_lbl = ctk.CTkLabel(img_box, text="")
        photo_lbl.place(relx=0.5, rely=0.5, anchor="center")

        nav = ctk.CTkFrame(viewer, fg_color="#121214", height=54, corner_radius=0)
        nav.pack(fill="x", side="bottom")

        main_btn = ctk.CTkButton(
            nav, text="[ СДЕЛАТЬ ГЛАВНОЙ ]", height=34, font=("Consolas", 11, "bold"),
            fg_color="#ccff00", hover_color="#b3e600", text_color="#09090b"
        )

        def render_current():
            idx = state["idx"]
            current_path = photos[idx]
            title_lbl.configure(text=f"Фото {idx + 1} из {len(photos)}")

            try:
                pil_img = Image.open(current_path)
                cur_w = max(self.winfo_width(), 380)
                cur_h = max(self.winfo_height() - 104, 400)
                ratio = cur_w / pil_img.width
                new_w = cur_w
                new_h = int(pil_img.height * ratio)
                if new_h > cur_h:
                    new_h = cur_h
                    new_w = int(pil_img.width * (cur_h / pil_img.height))
                resized = pil_img.resize((new_w, new_h), Image.Resampling.LANCZOS)
                full_img = ctk.CTkImage(resized, size=(new_w, new_h))
                photo_lbl.configure(image=full_img, text="")
                photo_lbl.image = full_img
            except Exception:
                photo_lbl.configure(image=None, text="// ОШИБКА ЗАГРУЗКИ ФОТО", text_color="#ef4444")

            if current_path != self.user_photo:
                main_btn.configure(command=set_as_main)
                main_btn.pack(expand=True, padx=16, pady=10, fill="x")
            else:
                main_btn.pack_forget()

        def switch_photo(delta: int):
            state["idx"] = (state["idx"] + delta) % len(photos)
            render_current()

        def set_as_main():
            self.user_photo = photos[state["idx"]]
            self.save_progress()
            close_viewer()
            self.show_toast_notification("✅ Установлено как главное фото!")
            self.show_profile_screen()

        if len(photos) > 1:
            left_arrow = ctk.CTkLabel(
                img_box, text="‹", font=("Consolas", 46, "bold"),
                text_color="#ccff00", fg_color="transparent", cursor="hand2"
            )
            right_arrow = ctk.CTkLabel(
                img_box, text="›", font=("Consolas", 46, "bold"),
                text_color="#ccff00", fg_color="transparent", cursor="hand2"
            )
            left_arrow.bind("<Button-1>", lambda e: switch_photo(-1))
            right_arrow.bind("<Button-1>", lambda e: switch_photo(1))

            def on_mouse_move(event):
                if not viewer.winfo_exists():
                    return
                rel_x = self.winfo_pointerx() - self.winfo_rootx()
                cur_w = self.winfo_width()
                if rel_x <= 75:
                    left_arrow.place(relx=0.03, rely=0.5, anchor="w")
                    right_arrow.place_forget()
                elif rel_x >= cur_w - 75:
                    right_arrow.place(relx=0.97, rely=0.5, anchor="e")
                    left_arrow.place_forget()
                else:
                    left_arrow.place_forget()
                    right_arrow.place_forget()

            self.bind("<Motion>", on_mouse_move)
            viewer.bind("<Leave>", lambda e: (left_arrow.place_forget(), right_arrow.place_forget()))
            self.bind("<Left>", lambda e: switch_photo(-1))
            self.bind("<Right>", lambda e: switch_photo(1))

        self.bind("<Escape>", lambda e: close_viewer())
        render_current()

    def save_profile_data(self):
        self.user_name = self.prof_name_entry.get().strip() or "Аноним"
        self.user_age = self.prof_age_entry.get().strip() or "18"
        self.user_bio = self.prof_bio_box.get("1.0", "end").strip()
        self.show_toast_notification("✅ Профиль обновлён!")

    def logout_account(self):
        self.save_progress()
        storage.set_active_session(None)
        self.current_account = None
        self.active_chat = None
        self.matches = []
        self.profiles = []
        self.swiped_ids = []
        self.current_index = 0
        self.user_name = ""
        self.user_age = ""
        self.user_bio = ""
        self.show_auth_screen()

    # АДМИН-ПАНЕЛЬ
    def show_admin_login_screen(self):
        if not storage.is_admin(self.current_account):
            return
        self.clear_main_area()
        self.active_chat = None

        is_first_setup = not storage.has_admin_password()
        title_text = "// ПЕРВИЧНАЯ НАСТРОЙКА АДМИН-ПАРОЛЯ" if is_first_setup else "// ВХОД В АДМИН-ПАНЕЛЬ"
        placeholder_text = "Придумай мастер-пароль" if is_first_setup else "Введите админ-пароль"
        btn_text = "[ СОХРАНИТЬ И ВОЙТИ ]" if is_first_setup else "[ ВОЙТИ В АДМИНКУ ]"

        box = ctk.CTkFrame(self.main_area, fg_color="#121214", corner_radius=6, border_width=1, border_color="#38bdf8")
        box.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.85)

        ctk.CTkLabel(box, text=title_text, font=("Consolas", 14, "bold"), text_color="#38bdf8").pack(pady=(20, 12))

        self.admin_pass_entry = ctk.CTkEntry(
            box, placeholder_text=placeholder_text, show="*", height=38,
            fg_color="#18181b", border_color="#3f3f46"
        )
        self.admin_pass_entry.pack(fill="x", padx=20, pady=6)
        self.admin_pass_entry.bind("<Return>", lambda e: self.verify_admin_password(is_first_setup))
        self.admin_err_lbl = ctk.CTkLabel(
            box, text="", font=("Consolas", 11, "bold"),
            text_color="#ef4444", wraplength=290, justify="center"
        )
        self.admin_err_lbl.pack(pady=(2, 6))

        ctk.CTkButton(
            box, text=btn_text, height=38, font=("Consolas", 12, "bold"),
            text_color="#09090b", fg_color="#38bdf8", hover_color="#0284c7",
            command=lambda: self.verify_admin_password(is_first_setup)
        ).pack(fill="x", padx=20, pady=(0, 8))

        ctk.CTkButton(
            box, text="[ ОТМЕНА ]", height=32, font=("Consolas", 11, "bold"),
            text_color="#a1a1aa", fg_color="#18181b", hover_color="#27272a",
            command=self.show_profile_screen
        ).pack(fill="x", padx=20, pady=(0, 18))

    def verify_admin_password(self, is_first_setup: bool = False):
        pwd = self.admin_pass_entry.get().strip()
        if is_first_setup:
            if len(pwd) < 4:
                self.admin_err_lbl.configure(text="// Мастер-пароль должен содержать МИНИМУМ 4 символа")
                return
            storage.set_admin_password(pwd)
            self.show_toast_notification("🔐 Мастер-пароль сохранён!")
            self.show_admin_screen()
            return

        if storage.check_admin_password(pwd):
            self.show_admin_screen()
        else:
            self.admin_err_lbl.configure(text="// НЕВЕРНЫЙ АДМИН-ПАРОЛЬ")

    def show_admin_screen(self):
        if not storage.is_admin(self.current_account):
            return
        self.clear_main_area()
        self.active_chat = None

        top = ctk.CTkFrame(self.main_area, fg_color="transparent")
        top.pack(fill="x", padx=16, pady=(14, 6))

        ctk.CTkLabel(top, text="// АДМИН: БАЗА_АНКЕТ", font=("Consolas", 16, "bold"), text_color="#38bdf8").pack(side="left")
        ctk.CTkButton(
            top, text="<- НАЗАД", width=80, height=30, font=("Consolas", 12, "bold"),
            fg_color="#18181b", hover_color="#27272a", command=self.show_profile_screen
        ).pack(side="right")

        scroll = ctk.CTkScrollableFrame(self.main_area, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=14, pady=4)

        form = ctk.CTkFrame(scroll, fg_color="#121214", corner_radius=4, border_width=1, border_color="#38bdf8")
        form.pack(fill="x", pady=(4, 14))

        ctk.CTkLabel(form, text="+ ДОБАВИТЬ ПЕРСОНАЖА", font=("Consolas", 13, "bold"), text_color="#38bdf8").pack(anchor="w", padx=14, pady=(10, 6))

        self.adm_name = ctk.CTkEntry(form, placeholder_text="Имя, возраст (напр: Даша, 19)", height=34, font=("Consolas", 12), fg_color="#09090b")
        self.adm_name.pack(fill="x", padx=14, pady=4)

        self.adm_gender = ctk.CTkEntry(form, placeholder_text="Пол: female или male", height=34, font=("Consolas", 12), fg_color="#09090b")
        self.adm_gender.pack(fill="x", padx=14, pady=4)

        self.adm_photo = ctk.CTkEntry(form, placeholder_text="Фото (напр: avatars/dasha.jpg)", height=34, font=("Consolas", 12), fg_color="#09090b")
        self.adm_photo.pack(fill="x", padx=14, pady=4)

        self.adm_bio = ctk.CTkEntry(form, placeholder_text="Короткое био в карточке", height=34, font=("Consolas", 12), fg_color="#09090b")
        self.adm_bio.pack(fill="x", padx=14, pady=4)

        self.adm_prompt = ctk.CTkEntry(form, placeholder_text="Характер для ИИ (system_prompt)", height=34, font=("Consolas", 12), fg_color="#09090b")
        self.adm_prompt.pack(fill="x", padx=14, pady=4)

        self.adm_replies = ctk.CTkEntry(form, placeholder_text="Приветствия через | (Хай! | Чё как?)", height=34, font=("Consolas", 12), fg_color="#09090b")
        self.adm_replies.pack(fill="x", padx=14, pady=4)

        ctk.CTkButton(
            form, text="СОХРАНИТЬ В PROFILES.JSON", height=36, font=("Consolas", 12, "bold"),
            text_color="#09090b", fg_color="#ccff00", hover_color="#b3e600",
            command=self.admin_add_profile
        ).pack(fill="x", padx=14, pady=(8, 12))

        all_p = storage.load_profiles()
        ctk.CTkLabel(scroll, text=f"ТЕКУЩИЕ АНКЕТЫ ({len(all_p)}):", font=("Consolas", 13, "bold"), text_color="#a1a1aa").pack(anchor="w", pady=(4, 6))

        for idx, p in enumerate(all_p):
            row = ctk.CTkFrame(scroll, fg_color="#18181b", height=40, corner_radius=4)
            row.pack(fill="x", pady=3)
            row.pack_propagate(False)

            ctk.CTkLabel(row, text=f"{p['name']} [{p['gender']}]", font=("Consolas", 12, "bold")).pack(side="left", padx=12)
            ctk.CTkButton(
                row, text="ИЗМЕНИТЬ", width=78, height=28,
                font=("Consolas", 11, "bold"), text_color="#09090b",
                fg_color="#38bdf8", hover_color="#0284c7",
                command=lambda i=idx: self.show_admin_edit_screen(i)
            ).pack(side="right", padx=(0, 6), pady=8)
            ctk.CTkButton(
                row, text="УДАЛИТЬ", width=74, height=26, font=("Consolas", 11, "bold"),
                fg_color="#ef4444", hover_color="#dc2626",
                command=lambda i=idx: self.admin_delete_profile(i)
            ).pack(side="right", padx=8)

        # Снятие ЧС для любого аккаунта (только для админа)
        acc_data = storage.load_accounts_raw()
        users_dict = acc_data.get("users", {})
        ctk.CTkLabel(scroll, text=f"ПОЛЬЗОВАТЕЛИ ({len(users_dict)}) — СНЯТИЕ ЧС:", font=("Consolas", 13, "bold"),
                    text_color="#fbbf24").pack(anchor="w", pady=(14, 6))

        for u_login in users_dict:
            u_row = ctk.CTkFrame(scroll, fg_color="#18181b", height=40, corner_radius=4)
            u_row.pack(fill="x", pady=3)
            u_row.pack_propagate(False)

            ctk.CTkLabel(u_row, text=f"@{u_login}", font=("Consolas", 12, "bold"), text_color="#f4f4f5").pack(
                side="left", padx=12)
            ctk.CTkButton(
                u_row, text="СНЯТЬ ЧС", width=86, height=26, font=("Consolas", 11, "bold"),
                text_color="#09090b", fg_color="#fbbf24", hover_color="#f59e0b",
                command=lambda u=u_login: self.show_admin_user_blocks(u)
            ).pack(side="right", padx=8)

    def admin_add_profile(self):
        name = self.adm_name.get().strip()
        gender = self.adm_gender.get().strip().lower()
        if not name or gender not in ("female", "male"):
            self.show_toast_notification("⚠️ Укажи имя и пол (female/male)")
            return

        photo_path = self.adm_photo.get().strip()
        if photo_path and not os.path.exists(photo_path):
            self.show_toast_notification(f"⚠️ Файл фото не найден: {photo_path}")
            return

        replies_raw = [r.strip() for r in self.adm_replies.get().split("|") if r.strip()]
        if not replies_raw:
            replies_raw = ["Привет! Чё как?"]

        new_p = {
            "id": f"custom_{int(time.time())}",
            "name": name,
            "gender": gender,
            "photo": photo_path or "avatars/default.jpg",
            "bio": self.adm_bio.get().strip() or "Без описания.",
            "replies": replies_raw,
            "system_prompt": self.adm_prompt.get().strip() or f"Ты {name}. Общайся живо и неформально, 1-3 предложения."
        }
        all_p = storage.load_profiles()
        all_p.append(new_p)
        storage.save_profiles(all_p)

        if self.target_gender in ("all", gender):
            self.profiles.append(new_p.copy())

        self.show_toast_notification(f"✅ Анкета {name} добавлена!")
        self.show_admin_screen()

    def admin_delete_profile(self, idx: int):
        all_p = storage.load_profiles()
        if not (0 <= idx < len(all_p)):
            return
        target_name = all_p[idx].get("name", "персонажа")

        overlay, modal = self.create_modal_backdrop("#ef4444")

        ctk.CTkLabel(
            modal, text="// УДАЛЕНИЕ АНКЕТЫ",
            font=("Consolas", 15, "bold"), text_color="#ef4444"
        ).pack(pady=(18, 8), padx=16)

        ctk.CTkLabel(
            modal,
            text=f"Точно удалить анкету «{target_name}»?\n(Бэкап сохранится в папку backups/)",
            font=("Consolas", 12), text_color="#e4e4e7",
            wraplength=310, justify="center"
        ).pack(pady=(0, 18), padx=16)

        btn_row = ctk.CTkFrame(modal, fg_color="transparent")
        btn_row.pack(fill="x", padx=16, pady=(0, 18))
        btn_row.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            btn_row, text="ДА, УДАЛИТЬ", height=38, font=("Consolas", 12, "bold"),
            text_color="#f4f4f5", fg_color="#ef4444", hover_color="#dc2626",
            corner_radius=4, command=lambda: self.execute_admin_delete(idx, overlay)
        ).grid(row=0, column=0, padx=(0, 6), sticky="ew")

        ctk.CTkButton(
            btn_row, text="ОТМЕНА", height=38, font=("Consolas", 12, "bold"),
            text_color="#09090b", fg_color="#ccff00", hover_color="#b3e600",
            corner_radius=4, command=overlay.destroy
        ).grid(row=0, column=1, padx=(6, 0), sticky="ew")

    def create_modal_backdrop(self, border_color: str = "#ef4444"):
        self.update_idletasks()
        x = self.winfo_rootx()
        y = self.winfo_rooty()
        w = self.winfo_width()
        h = self.winfo_height()

        backdrop = ctk.CTkToplevel(self)
        backdrop.overrideredirect(True)
        backdrop.geometry(f"{w}x{h}+{x}+{y}")
        backdrop.configure(fg_color="#000000")
        backdrop.attributes("-alpha", 0.72)
        backdrop.transient(self)
        backdrop.grab_set()

        modal = ctk.CTkToplevel(self)
        modal.overrideredirect(True)
        modal.configure(fg_color="#121214")
        modal.transient(backdrop)
        modal.grab_set()

        box = ctk.CTkFrame(
            modal, fg_color="#121214", corner_radius=6,
            border_width=2, border_color=border_color
        )
        box.pack(fill="both", expand=True)

        mw = int(w * 0.86)
        mh = 210
        mx = x + (w - mw) // 2
        my = y + (h - mh) // 2
        modal.geometry(f"{mw}x{mh}+{mx}+{my}")

        orig_destroy = backdrop.destroy

        def close_both():
            if modal.winfo_exists():
                modal.destroy()
            if backdrop.winfo_exists():
                orig_destroy()

        backdrop.destroy = close_both
        return backdrop, box

    def execute_admin_delete(self, idx: int, overlay):
        overlay.destroy()
        all_p = storage.load_profiles()
        if 0 <= idx < len(all_p):
            removed = all_p.pop(idx)
            storage.save_profiles(all_p)
            self.show_toast_notification(f"🗑 Удалено: {removed['name']}")
            self.show_admin_screen()

    def show_admin_edit_screen(self, idx: int):
        all_p = storage.load_profiles()
        if not (0 <= idx < len(all_p)):
            return
        prof = all_p[idx]

        self.clear_main_area()
        scroll = ctk.CTkScrollableFrame(self.main_area, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=12, pady=10)

        ctk.CTkLabel(
            scroll, text=f"// РЕДАКТИРОВАНИЕ: {prof.get('name', '')}",
            font=("Consolas", 15, "bold"), text_color="#38bdf8"
        ).pack(pady=(6, 12))

        ctk.CTkLabel(scroll, text="Имя и возраст (напр. Аня, 19):", font=("Consolas", 11), text_color="#a1a1aa").pack(anchor="w")
        self.edit_name_entry = ctk.CTkEntry(scroll, height=34, fg_color="#18181b", border_color="#3f3f46")
        self.edit_name_entry.insert(0, prof.get("name", ""))
        self.edit_name_entry.pack(fill="x", pady=(2, 8))

        ctk.CTkLabel(scroll, text="Пол персонажа:", font=("Consolas", 11), text_color="#a1a1aa").pack(anchor="w")
        self.edit_gender_var = ctk.StringVar(value=prof.get("gender", "female"))
        g_row = ctk.CTkFrame(scroll, fg_color="transparent")
        g_row.pack(fill="x", pady=(2, 8))
        ctk.CTkRadioButton(g_row, text="Девушка", variable=self.edit_gender_var, value="female", fg_color="#38bdf8").pack(side="left", padx=(0, 16))
        ctk.CTkRadioButton(g_row, text="Парень", variable=self.edit_gender_var, value="male", fg_color="#38bdf8").pack(side="left")

        ctk.CTkLabel(scroll, text="Путь к фото (напр. avatars/anya.jpg):", font=("Consolas", 11), text_color="#a1a1aa").pack(anchor="w")
        self.edit_photo_entry = ctk.CTkEntry(scroll, height=34, fg_color="#18181b", border_color="#3f3f46")
        self.edit_photo_entry.insert(0, prof.get("photo", ""))
        self.edit_photo_entry.pack(fill="x", pady=(2, 8))

        ctk.CTkLabel(scroll, text="Описание анкеты (Bio):", font=("Consolas", 11), text_color="#a1a1aa").pack(anchor="w")
        self.edit_bio_box = ctk.CTkTextbox(scroll, height=65, fg_color="#18181b", border_width=1, border_color="#3f3f46")
        self.edit_bio_box.insert("1.0", prof.get("bio", ""))
        self.edit_bio_box.pack(fill="x", pady=(2, 8))

        ctk.CTkLabel(scroll, text="Характер для ИИ (System Prompt):", font=("Consolas", 11), text_color="#a1a1aa").pack(anchor="w")
        self.edit_prompt_box = ctk.CTkTextbox(scroll, height=85, fg_color="#18181b", border_width=1, border_color="#3f3f46")
        self.edit_prompt_box.insert("1.0", prof.get("system_prompt", ""))
        self.edit_prompt_box.pack(fill="x", pady=(2, 8))

        ctk.CTkLabel(scroll, text="Приветственные фразы (по одной на строку):", font=("Consolas", 11), text_color="#a1a1aa").pack(anchor="w")
        self.edit_replies_box = ctk.CTkTextbox(scroll, height=90, fg_color="#18181b", border_width=1, border_color="#3f3f46")
        replies_list = prof.get("replies") or ([prof["first_reply"]] if prof.get("first_reply") else [])
        self.edit_replies_box.insert("1.0", "\n".join(replies_list))
        self.edit_replies_box.pack(fill="x", pady=(2, 12))

        ctk.CTkButton(
            scroll, text="[ СОХРАНИТЬ ИЗМЕНЕНИЯ ]", height=40,
            font=("Consolas", 12, "bold"), text_color="#09090b",
            fg_color="#ccff00", hover_color="#b3e600",
            command=lambda: self.admin_save_edited_profile(idx)
        ).pack(fill="x", pady=(0, 8))

        ctk.CTkButton(
            scroll, text="[ ОТМЕНА ]", height=34,
            font=("Consolas", 11, "bold"), text_color="#a1a1aa",
            fg_color="#18181b", hover_color="#27272a",
            command=self.show_admin_screen
        ).pack(fill="x", pady=(0, 12))

    def admin_save_edited_profile(self, idx: int):
        all_p = storage.load_profiles()
        if not (0 <= idx < len(all_p)):
            return

        name = self.edit_name_entry.get().strip()
        photo = self.edit_photo_entry.get().strip()
        bio = self.edit_bio_box.get("1.0", "end").strip()
        prompt = self.edit_prompt_box.get("1.0", "end").strip()
        raw_replies = self.edit_replies_box.get("1.0", "end").strip()
        replies = [line.strip() for line in raw_replies.splitlines() if line.strip()]

        if not name or not bio or not prompt:
            self.show_toast_notification("⚠️ Заполни имя, био и характер!")
            return
        if not replies:
            replies = ["Привет) Поболтаем?"]

        all_p[idx]["name"] = name
        all_p[idx]["gender"] = self.edit_gender_var.get()
        all_p[idx]["photo"] = photo
        all_p[idx]["bio"] = bio
        all_p[idx]["system_prompt"] = prompt
        all_p[idx]["replies"] = replies

        storage.save_profiles(all_p)
        self.show_toast_notification(f"✅ Анкета обновлена: {name}")
        self.show_admin_screen()

    def reset_swipes(self):
        # Открываем окно подтверждения поверх тёмного затенения
        overlay, modal = self.create_modal_backdrop("#ef4444")

        ctk.CTkLabel(
            modal, text="// ВНИМАНИЕ: ПОЛНЫЙ СБРОС",
            font=("Consolas", 15, "bold"), text_color="#ef4444"
        ).pack(pady=(18, 8), padx=16)

        ctk.CTkLabel(
            modal,
            text="Действительно ли вы хотите сбросить все анкеты?\nЭто безвозвратно удалит все текущие чаты и мэтчи.",
            font=("Consolas", 12), text_color="#e4e4e7",
            wraplength=310, justify="center"
        ).pack(pady=(0, 18), padx=16)

        btn_row = ctk.CTkFrame(modal, fg_color="transparent")
        btn_row.pack(fill="x", padx=16, pady=(0, 18))
        btn_row.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            btn_row, text="ДА, УДАЛИТЬ", height=38, font=("Consolas", 12, "bold"),
            text_color="#f4f4f5", fg_color="#ef4444", hover_color="#dc2626",
            corner_radius=4, command=lambda: self.execute_full_reset(overlay)
        ).grid(row=0, column=0, padx=(0, 6), sticky="ew")

        ctk.CTkButton(
            btn_row, text="ОТМЕНА", height=38, font=("Consolas", 12, "bold"),
            text_color="#09090b", fg_color="#ccff00", hover_color="#b3e600",
            corner_radius=4, command=overlay.destroy
        ).grid(row=0, column=1, padx=(6, 0), sticky="ew")

    def execute_full_reset(self, overlay):
        overlay.destroy()
        self.matches = []
        self.swiped_ids = []
        self.active_chat = None

        all_p = storage.load_profiles()
        if self.target_gender == "all":
            self.profiles = [p.copy() for p in all_p]
        else:
            self.profiles = [p.copy() for p in all_p if p["gender"] == self.target_gender]

        self.current_index = 0
        self.save_progress()
        self.update_matches_list()
        self.show_swipe_screen()
        self.show_toast_notification("🔄 Все анкеты и чаты сброшены!")

    def show_admin_user_blocks(self, target_login: str):
        if not storage.is_admin(self.current_account):
            return
        self.clear_main_area()
        self.active_chat = None

        top = ctk.CTkFrame(self.main_area, fg_color="transparent")
        top.pack(fill="x", padx=16, pady=(14, 6))

        ctk.CTkLabel(top, text=f"// ЧС: @{target_login}", font=("Consolas", 16, "bold"), text_color="#fbbf24").pack(
            side="left")
        ctk.CTkButton(
            top, text="<- НАЗАД", width=80, height=30, font=("Consolas", 12, "bold"),
            fg_color="#18181b", hover_color="#27272a", command=self.show_admin_screen
        ).pack(side="right")

        scroll = ctk.CTkScrollableFrame(self.main_area, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=14, pady=8)

        if target_login == self.current_account:
            user_matches = self.matches
        else:
            data = storage.load_accounts_raw()
            user_data = data.get("users", {}).get(target_login, {}).get("data") or {}
            user_matches = user_data.get("matches", [])

        blocked_list = [m for m in user_matches if m.get("blocked")]
        all_profiles = {p.get("id", p["name"]): p["name"] for p in storage.load_profiles()}

        if not blocked_list:
            ctk.CTkLabel(
                scroll, text="// У ПОЛЬЗОВАТЕЛЯ НЕТ АКТИВНЫХ ЧС",
                font=("Consolas", 14, "bold"), text_color="#71717a"
            ).pack(pady=60)
            return

        for m in blocked_list:
            bot_id = m.get("id") or m.get("name", "unknown")
            bot_name = m.get("name") or all_profiles.get(bot_id, bot_id)
            reason = m.get("block_reason") or "Симпатия упала до 0%"
            b_date = m.get("blocked_at") or "неизвестно"
            offenses = m.get("offense_count", 1)
            info_text = f"Дата: {b_date} | Нарушений: {offenses}\nПричина: {reason}"

            card = ctk.CTkFrame(scroll, fg_color="#121214", corner_radius=4, border_width=1, border_color="#ef4444")
            card.pack(fill="x", pady=6)

            ctk.CTkLabel(
                card, text=f"🚫 {bot_name}",
                font=("Consolas", 14, "bold"), text_color="#ef4444"
            ).pack(anchor="w", padx=14, pady=(10, 4))

            ctk.CTkLabel(
                card, text=info_text,
                font=("Consolas", 12), text_color="#d4d4d8",
                wraplength=340, justify="left"
            ).pack(anchor="w", padx=14, pady=(0, 10))

            ctk.CTkButton(
                card, text="[ РАЗБЛОКИРОВАТЬ ЭТОГО БОТА ]", height=34, font=("Consolas", 12, "bold"),
                text_color="#09090b", fg_color="#ccff00", hover_color="#b3e600",
                corner_radius=4,
                command=lambda u=target_login, b=bot_id: self.admin_unblock_specific_bot(u, b)
            ).pack(fill="x", padx=14, pady=(0, 12))

    def admin_unblock_specific_bot(self, target_login: str, bot_id: str):
        if not storage.is_admin(self.current_account):
            return

        if target_login == self.current_account:
            for m in self.matches:
                if (m.get("id") or m.get("name")) == bot_id:
                    m["blocked"] = False
                    m["block_reason"] = ""
                    m["affection"] = 50
            self.save_progress()
        else:
            data = storage.load_accounts_raw()
            user_obj = data.get("users", {}).get(target_login)
            if user_obj and user_obj.get("data"):
                for m in user_obj["data"].get("matches", []):
                    if (m.get("id") or m.get("name")) == bot_id:
                        m["blocked"] = False
                        m["block_reason"] = ""
                        m["affection"] = 50
                storage.save_accounts_raw(data)

        self.show_toast_notification(f"✅ ЧС снят для @{target_login}!")
        self.show_admin_user_blocks(target_login)

    def get_avatar_image(self, profile: dict, size: tuple[int, int]):
        base_name = os.path.splitext(profile.get("photo", ""))[0]
        for ext in (".jpg", ".jpeg", ".png"):
            if os.path.exists(base_name + ext):
                pil_img = Image.open(base_name + ext)
                cropped = ImageOps.fit(pil_img, size, method=Image.Resampling.LANCZOS)
                return ctk.CTkImage(light_image=cropped, dark_image=cropped, size=size)
        return None

    def show_swipe_screen(self):
        self.clear_main_area()
        self.set_active_tab("swipe")
        self.active_chat = None

        if self.current_index >= len(self.profiles):
            box = ctk.CTkFrame(self.main_area, fg_color="transparent")
            box.pack(expand=True)

            ctk.CTkLabel(
                box, text="// АНКЕТЫ_ЗАКОНЧИЛИСЬ",
                font=("Consolas", 18, "bold"), text_color="#71717a"
            ).pack(pady=(0, 16))

            ctk.CTkButton(
                box, text="[ ПЕРЕЗАПУСТИТЬ АНКЕТЫ ]", height=42, font=("Consolas", 13, "bold"),
                text_color="#09090b", fg_color="#ccff00", hover_color="#b3e600",
                corner_radius=4, command=self.reset_swipes
            ).pack()
            return

        profile = self.profiles[self.current_index]

        hint = ctk.CTkLabel(
            self.main_area, text="<- СВАЙП ВЛЕВО [МИМО]  |  ВПРАВО [КОНТАКТ] ->",
            font=("Consolas", 11, "bold"), text_color="#71717a"
        )
        hint.pack(pady=(12, 0))

        self.swipe_canvas = tk.Canvas(
            self.main_area, bg="#0b0b0c", highlightthickness=0
        )
        self.swipe_canvas.pack(fill="both", expand=True, padx=10, pady=6)

        self.tk_photo = self.get_rotated_tk_image(0, "#27272a", "")
        self.card_item = self.swipe_canvas.create_image(210, 275, image=self.tk_photo)
        self.card_start_x = 0

        self.swipe_canvas.bind("<ButtonPress-1>", self.on_card_press)
        self.swipe_canvas.bind("<B1-Motion>", self.on_card_drag)
        self.swipe_canvas.bind("<ButtonRelease-1>", self.on_card_release)

    def render_card_image(self, profile: dict, border_color: str, stamp: str = "") -> Image.Image:
        w, h = 340, 440
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle((2, 2, w - 3, h - 3), radius=6, fill="#121214", outline=border_color, width=3)

        base_name = os.path.splitext(profile.get("photo", ""))[0]
        found_path = ""
        for ext in (".jpg", ".jpeg", ".png"):
            if os.path.exists(base_name + ext):
                found_path = base_name + ext
                break

        if found_path:
            avatar = Image.open(found_path).convert("RGBA")
            avatar = ImageOps.fit(avatar, (210, 210), method=Image.Resampling.LANCZOS)
            img.paste(avatar, ((w - 210) // 2, 22))
        else:
            draw.rectangle(((w - 210) // 2, 22, (w + 210) // 2, 232), fill="#18181b", outline="#27272a")

        try:
            font_title = ImageFont.truetype("consolab.ttf", 21)
            font_bio = ImageFont.truetype("consola.ttf", 13)
            font_stamp = ImageFont.truetype("consolab.ttf", 26)
        except Exception:
            font_title = ImageFont.load_default()
            font_bio = ImageFont.load_default()
            font_stamp = ImageFont.load_default()

        draw.text((w // 2, 250), profile["name"].upper(), fill="#ccff00", font=font_title, anchor="mt")

        words = profile["bio"].split()
        lines, line = [], ""
        for word in words:
            test = f"{line} {word}".strip()
            if len(test) <= 36:
                line = test
            else:
                lines.append(line)
                line = word
        if line:
            lines.append(line)

        y_text = 288
        for l in lines[:5]:
            draw.text((w // 2, y_text), l, fill="#d4d4d8", font=font_bio, anchor="mt")
            y_text += 22

        # Штамп поверх фото при наклоне карточки
        if stamp == "LIKE":
            draw.rectangle((35, 38, 175, 82), fill="#09090b", outline="#ccff00", width=3)
            draw.text((105, 60), "КОНТАКТ", fill="#ccff00", font=font_stamp, anchor="mm")
        elif stamp == "NOPE":
            draw.rectangle((165, 38, 305, 82), fill="#09090b", outline="#ef4444", width=3)
            draw.text((235, 60), "МИМО", fill="#ef4444", font=font_stamp, anchor="mm")

        return img

    def get_rotated_tk_image(self, angle: float, border_color: str, stamp: str = ""):
        from PIL import ImageTk
        profile = self.profiles[self.current_index]
        card = self.render_card_image(profile, border_color, stamp)
        rotated = card.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
        return ImageTk.PhotoImage(rotated)

    def on_card_press(self, event):
        self.card_start_x = event.x

    def on_card_drag(self, event):
        dx = event.x - self.card_start_x
        angle = -dx * 0.06

        if dx > 45:
            color, stamp = "#ccff00", "LIKE"
        elif dx < -45:
            color, stamp = "#ef4444", "NOPE"
        else:
            color, stamp = "#27272a", ""

        self.tk_photo = self.get_rotated_tk_image(angle, color, stamp)
        self.swipe_canvas.itemconfig(self.card_item, image=self.tk_photo)
        self.swipe_canvas.coords(self.card_item, 210 + dx * 0.45, 275 + abs(dx) * 0.05)

    def on_card_release(self, event):
        dx = event.x - self.card_start_x
        if dx > 105:
            self.swipe_right()
        elif dx < -105:
            self.swipe_left()
        else:
            self.tk_photo = self.get_rotated_tk_image(0, "#27272a", "")
            self.swipe_canvas.itemconfig(self.card_item, image=self.tk_photo)
            self.swipe_canvas.coords(self.card_item, 210, 275)

    def swipe_left(self):
        profile = self.profiles[self.current_index]
        pid = str(profile.get("id", profile["name"]))
        if pid not in self.swiped_ids:
            self.swiped_ids.append(pid)

        self.current_index += 1
        self.show_swipe_screen()
        self.save_progress()

    def swipe_right(self):
        profile = self.profiles[self.current_index]
        pid = str(profile.get("id", profile["name"]))
        if pid not in self.swiped_ids:
            self.swiped_ids.append(pid)

        user_role_note = "Твой собеседник — парень." if self.user_gender == "male" else "Твой собеседник — девушка."
        bot_gender_note = (
            "Ты девушка. Пиши о себе ТОЛЬКО в женском роде (говорила, поняла, пошла, играла). Отвечай ИСКЛЮЧИТЕЛЬНО на русском языке, без иероглифов и иностранных слов."
            if profile["gender"] == "female"
            else "Ты парень. Пиши о себе ТОЛЬКО в мужском роде. Отвечай ИСКЛЮЧИТЕЛЬНО на русском языке, без иероглифов и иностранных слов."
        )

        first_msg = random.choice(profile.get("replies", [profile.get("reply", "Привет!")]))
        profile["status"] = random.choice(["в сети", "не в сети"])
        profile["affection"] = 50
        profile["blocked"] = False
        profile["messages"] = [
            {"role": "system", "content": f"{profile['system_prompt']} {bot_gender_note} {user_role_note}"},
            {"role": "assistant", "content": first_msg}
        ]

        delay_ms = random.randint(3000, 15000)
        self.after(delay_ms, lambda p=profile: self.trigger_delayed_match(p))

        self.current_index += 1
        self.show_swipe_screen()
        self.save_progress()

    def trigger_delayed_match(self, profile: dict):
        pid = profile.get("id") or profile["name"]
        if pid not in self.swiped_ids:
            return
        already_matched = any((m.get("id") or m["name"]) == pid for m in self.matches)
        if not already_matched:
            profile["unread"] = 1
            self.matches.append(profile)
            self.update_matches_list()
            self.update_chats_badge()
            self.play_notify_sound("match")
            name = profile["name"].split(",")[0]
            self.show_toast_notification(f"💚 Взаимный контакт: {name}!")
            self.save_progress()

    def show_toast_notification(self, text: str):
        toast = ctk.CTkLabel(
            self, text=text, fg_color="#1f6aa5", text_color="white",
            corner_radius=10, font=("Arial", 13, "bold"), padx=16, pady=8
        )
        toast.place(relx=0.5, rely=0.04, anchor="n")
        toast.lift()
        self.after(4000, toast.destroy)

    def play_notify_sound(self, kind: str = "msg"):
        def _play():
            try:
                if kind == "match":
                    winsound.PlaySound("SystemAsterisk", winsound.SND_ALIAS)
                else:
                    winsound.PlaySound("MessageNudge", winsound.SND_ALIAS)
            except Exception:
                pass
        threading.Thread(target=_play, daemon=True).start()

    def update_chats_badge(self):
        if not hasattr(self, "nav_chats_btn") or not self.nav_chats_btn.winfo_exists():
            return
        total_unread = sum(m.get("unread", 0) for m in self.matches)
        if total_unread > 0:
            self.nav_chats_btn.configure(text=f"[ ЧАТЫ ({total_unread}) ]")
        else:
            self.nav_chats_btn.configure(text="[ ЧАТЫ ]")

    def update_matches_list(self):
        if not hasattr(self, "matches_frame") or not self.matches_frame.winfo_exists():
            return
        for widget in self.matches_frame.winfo_children():
            widget.destroy()

        for match in self.matches:
            unread_count = match.get("unread", 0)
            border_col = "#ccff00" if unread_count > 0 else "#27272a"

            row = ctk.CTkFrame(
                self.matches_frame, fg_color="#18181b", corner_radius=6,
                height=48, border_width=2 if unread_count > 0 else 1, border_color=border_col
            )
            row.pack(pady=4, fill="x")
            row.pack_propagate(False)

            mini_avatar = self.get_avatar_image(match, (32, 32))
            if mini_avatar:
                ava_lbl = ctk.CTkLabel(row, text="", image=mini_avatar)
                ava_lbl.pack(side="left", padx=(10, 10))
            else:
                ava_lbl = None

            name_lbl = ctk.CTkLabel(row, text=match["name"], font=("Consolas", 14, "bold"), text_color="#f4f4f5")
            name_lbl.pack(side="left")

            is_online = (match.get("status") == "в сети")
            dot_color = "#22c55e" if is_online else "#6b7280"

            dot_canvas = tk.Canvas(row, width=12, height=12, bg="#18181b", highlightthickness=0)
            dot_canvas.pack(side="right", padx=(6, 12))
            dot_canvas.create_oval(1, 1, 11, 11, fill=dot_color, outline="")

            unread_canvas = None
            if unread_count > 0:
                unread_canvas = tk.Canvas(row, width=20, height=20, bg="#18181b", highlightthickness=0)
                unread_canvas.pack(side="right", padx=(0, 4))
                unread_canvas.create_oval(1, 1, 19, 19, fill="#ef4444", outline="")
                unread_canvas.create_text(
                    10, 10, text=str(unread_count),
                    fill="#ffffff", font=("Consolas", 10, "bold")
                )

            def on_enter(e, r=row, dc=dot_canvas, uc=unread_canvas):
                r.configure(fg_color="#27272a")
                dc.configure(bg="#27272a")
                if uc:
                    uc.configure(bg="#27272a")

            def on_leave(e, r=row, dc=dot_canvas, uc=unread_canvas):
                r.configure(fg_color="#18181b")
                dc.configure(bg="#18181b")
                if uc:
                    uc.configure(bg="#18181b")

            for w in (row, name_lbl, dot_canvas, ava_lbl, unread_canvas):
                if w:
                    w.bind("<Button-1>", lambda e, m=match: self.open_chat(m))
                    w.bind("<Enter>", on_enter)
                    w.bind("<Leave>", on_leave)

    def open_chat(self, profile: dict):
        self.clear_main_area()
        self.active_chat = profile
        profile["unread"] = 0
        self.update_chats_badge()
        self.save_progress()

        header_frame = ctk.CTkFrame(
            self.main_area, fg_color="#121214", corner_radius=4,
            height=62, border_width=1, border_color="#27272a", cursor="hand2"
        )
        header_frame.pack(pady=(10, 5), padx=12, fill="x")
        header_frame.pack_propagate(False)

        ctk.CTkButton(
            header_frame, text="←", width=30, height=34, corner_radius=4,
            font=("Consolas", 16, "bold"), text_color="#ccff00",
            fg_color="transparent", hover_color="#18181b",
            command=self.show_chats_list_screen
        ).pack(side="left", padx=(6, 2))

        def open_prof(e=None, p=profile):
            self.after(10, lambda: self.open_bot_profile(p))

        def bind_click(widget):
            widget.bind("<ButtonRelease-1>", open_prof)
            if hasattr(widget, "_label"):
                widget._label.bind("<ButtonRelease-1>", open_prof)
            if hasattr(widget, "_canvas"):
                widget._canvas.bind("<ButtonRelease-1>", open_prof)

        bind_click(header_frame)
        chat_avatar = self.get_avatar_image(profile, (44, 44))
        if chat_avatar:
            avatar_lbl = ctk.CTkLabel(header_frame, text="", image=chat_avatar, cursor="hand2")
            avatar_lbl.pack(side="left", padx=(10, 10))
            bind_click(avatar_lbl)

        info_frame = ctk.CTkFrame(header_frame, fg_color="transparent", cursor="hand2")
        info_frame.pack(side="left", pady=8)
        bind_click(info_frame)

        header = ctk.CTkLabel(
            info_frame, text=profile["name"], font=("Consolas", 15, "bold"),
            text_color="#f4f4f5", cursor="hand2"
        )
        header.pack(anchor="w")
        bind_click(header)

        is_online = profile.get("status", "в сети") == "в сети"
        status_text = "🟢 в сети" if is_online else "⚫ не в сети"
        status_color = "#22c55e" if is_online else "#71717a"

        self.status_lbl = ctk.CTkLabel(info_frame, text=status_text, font=("Consolas", 11), text_color=status_color,
                                       cursor="hand2")
        self.status_lbl.pack(anchor="w")
        bind_click(self.status_lbl)

        aff_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        aff_frame.pack(side="right", padx=12, pady=10)

        aff_val = profile.get("affection", 50)
        self.aff_lbl = ctk.CTkLabel(aff_frame, text=f"❤️ {aff_val}%", font=("Consolas", 12, "bold"), text_color="#ccff00")
        self.aff_lbl.pack(anchor="e")

        self.aff_bar = ctk.CTkProgressBar(aff_frame, width=90, height=8, progress_color="#ccff00", fg_color="#27272a")
        self.aff_bar.set(aff_val / 100)
        self.aff_bar.pack(pady=(4, 0))

        self.chat_scroll = ctk.CTkScrollableFrame(
            self.main_area, fg_color="#09090b", corner_radius=4,
            border_width=1, border_color="#27272a"
        )
        self.chat_scroll.pack(pady=5, padx=12, fill="both", expand=True)

        self.refresh_chat_box()

        self.typing_lbl = ctk.CTkLabel(self.main_area, text="", font=("Consolas", 11, "italic"), text_color="#ccff00")
        self.typing_lbl.pack(anchor="w", padx=16)

        input_frame = ctk.CTkFrame(self.main_area, fg_color="transparent")
        input_frame.pack(pady=(2, 10), padx=12, fill="x")

        self.msg_entry = ctk.CTkEntry(
            input_frame, placeholder_text="> Ввести сообщение...", height=40,
            font=("Consolas", 13), corner_radius=4, fg_color="#121214", border_color="#3f3f46"
        )
        self.msg_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.msg_entry.bind("<Return>", lambda event: self.send_message())
        self.msg_entry.bind("<KeyRelease>", lambda event: self.on_user_typing())

        self.send_btn = ctk.CTkButton(
            input_frame, text="➤", width=46, height=40, corner_radius=4,
            font=("Consolas", 16, "bold"), text_color="#09090b",
            fg_color="#ccff00", hover_color="#b3e600",
            command=self.send_message
        )
        self.send_btn.pack(side="right")

        if profile.get("blocked"):
            self.apply_blocked_ui()
        elif profile.get("user_blocked_until", 0) > time.time():
            mins_left = max(1, int((profile["user_blocked_until"] - time.time()) // 60) + 1)
            self.msg_entry.delete(0, "end")
            self.msg_entry.insert(0, f"// ВЫ ДОБАВИЛИ В ЧС (ОСТАЛОСЬ ~{mins_left} МИН)")
            self.msg_entry.configure(state="disabled", text_color="#ef4444", border_color="#ef4444")
            self.send_btn.configure(state="disabled", fg_color="#27272a")
        elif profile.get("user_blocked_until", 0) > 0:
            profile["user_blocked_until"] = 0
            self.save_progress()


    def open_bot_profile(self, profile: dict):
        self.clear_main_area()
        self.active_chat = None

        top_bar = ctk.CTkFrame(self.main_area, fg_color="#121214", height=48, corner_radius=4, border_width=1, border_color="#27272a")
        top_bar.pack(fill="x", padx=12, pady=(10, 6))
        top_bar.pack_propagate(False)

        ctk.CTkButton(
            top_bar, text="← НАЗАД В ЧАТ", width=130, height=30,
            font=("Consolas", 11, "bold"), text_color="#ccff00",
            fg_color="#18181b", hover_color="#27272a",
            command=lambda p=profile: self.open_chat(p)
        ).pack(side="left", padx=10, pady=8)

        card = ctk.CTkFrame(self.main_area, fg_color="#121214", corner_radius=6, border_width=1, border_color="#27272a")
        card.pack(fill="both", expand=True, padx=12, pady=(0, 10))

        av_img = self.make_circle_avatar(profile.get("photo", ""), (110, 110))
        if av_img:
            ctk.CTkLabel(card, text="", image=av_img).pack(pady=(22, 10))

        ctk.CTkLabel(
            card, text=profile["name"],
            font=("Consolas", 18, "bold"), text_color="#f4f4f5"
        ).pack()

        is_online = profile.get("status", "в сети") == "в сети"
        ctk.CTkLabel(
            card,
            text="🟢 в сети" if is_online else "⚫ не в сети",
            font=("Consolas", 12),
            text_color="#22c55e" if is_online else "#71717a"
        ).pack(pady=(2, 10))

        aff_val = profile.get("affection", 50)
        ctk.CTkLabel(
            card, text=f"Уровень симпатии: ❤️ {aff_val}%",
            font=("Consolas", 12, "bold"), text_color="#ccff00"
        ).pack()

        bar = ctk.CTkProgressBar(card, width=220, height=8, progress_color="#ccff00", fg_color="#27272a")
        bar.set(aff_val / 100)
        bar.pack(pady=(4, 14))

        bio_box = ctk.CTkFrame(card, fg_color="#18181b", corner_radius=4, border_width=1, border_color="#27272a")
        bio_box.pack(fill="x", padx=20, pady=(0, 16))

        ctk.CTkLabel(
            bio_box, text=profile.get("bio", "Описание отсутствует."),
            font=("Consolas", 12), text_color="#d4d4d8",
            wraplength=310, justify="center"
        ).pack(pady=12, padx=12)

        proactive_on = profile.get("proactive_enabled", True)
        proactive_btn = ctk.CTkButton(
            card,
            text=f"🔔 ПИШЕТ ПЕРВОЙ: {'ВКЛ' if proactive_on else 'ВЫКЛ'}",
            height=36, font=("Consolas", 12, "bold"),
            text_color="#ccff00" if proactive_on else "#a1a1aa",
            fg_color="#18181b", hover_color="#27272a",
            border_width=1, border_color="#3f3f46",
            command=lambda p=profile: self.toggle_bot_proactive(p)
        )
        proactive_btn.pack(fill="x", padx=20, pady=(0, 8))

        is_user_blocked = profile.get("user_blocked_until", 0) > time.time()
        block_btn_text = "[ 🔓 СНЯТЬ ЧС ]" if is_user_blocked else "[ 🚫 В ЧЁРНЫЙ СПИСОК ]"
        block_btn_color = "#ccff00" if is_user_blocked else "#ef4444"
        block_text_color = "#09090b" if is_user_blocked else "#f4f4f5"

        ctk.CTkButton(
            card, text=block_btn_text, height=38,
            font=("Consolas", 12, "bold"), text_color=block_text_color,
            fg_color=block_btn_color, hover_color="#dc2626" if not is_user_blocked else "#b3e600",
            command=lambda p=profile: self.toggle_user_block(p)
        ).pack(fill="x", padx=20, pady=(0, 8))

        ctk.CTkButton(
            card, text="[ 🗑 УДАЛИТЬ ЧАТ ]", height=38,
            font=("Consolas", 12, "bold"), text_color="#ef4444",
            fg_color="#18181b", hover_color="#27272a",
            border_width=1, border_color="#3f3f46",
            command=lambda p=profile: self.confirm_delete_chat(p)
        ).pack(fill="x", padx=20, pady=(0, 16))

    def toggle_bot_proactive(self, profile: dict):
        cur = profile.get("proactive_enabled", True)
        profile["proactive_enabled"] = not cur
        self.save_progress()
        state_lbl = "включена" if profile["proactive_enabled"] else "отключена"
        self.show_toast_notification(f"🔔 Инициатива {profile['name']} {state_lbl}")
        self.open_bot_profile(profile)

    def toggle_user_block(self, profile: dict):
        now = time.time()
        if profile.get("user_blocked_until", 0) > now:
            profile["user_blocked_until"] = 0
            self.save_progress()
            self.show_toast_notification(f"🔓 {profile['name']} убрана из ЧС")
            self.open_bot_profile(profile)
            return

        overlay, modal = self.create_modal_backdrop("#ef4444")

        ctk.CTkLabel(
            modal, text="// ЧЁРНЫЙ СПИСОК",
            font=("Consolas", 15, "bold"), text_color="#ef4444"
        ).pack(pady=(18, 8), padx=16)

        ctk.CTkLabel(
            modal,
            text=f"Кинуть {profile['name']} в ЧС?\nЧат закроется на 10 минут, чтобы остыть.",
            font=("Consolas", 12), text_color="#e4e4e7",
            wraplength=310, justify="center"
        ).pack(pady=(0, 18), padx=16)

        btn_row = ctk.CTkFrame(modal, fg_color="transparent")
        btn_row.pack(fill="x", padx=16, pady=(0, 18))
        btn_row.grid_columnconfigure((0, 1), weight=1)

        def confirm_block():
            overlay.destroy()
            profile["user_blocked_until"] = time.time() + 600
            profile["status"] = "не в сети"
            self.save_progress()
            self.update_matches_list()
            self.show_toast_notification(f"🚫 {profile['name']} в ЧС на 10 мин")
            self.open_bot_profile(profile)

        ctk.CTkButton(
            btn_row, text="ДА, В ЧС", height=38, font=("Consolas", 12, "bold"),
            text_color="#f4f4f5", fg_color="#ef4444", hover_color="#dc2626",
            corner_radius=4, command=confirm_block
        ).grid(row=0, column=0, padx=(0, 6), sticky="ew")

        ctk.CTkButton(
            btn_row, text="ОТМЕНА", height=38, font=("Consolas", 12, "bold"),
            text_color="#09090b", fg_color="#ccff00", hover_color="#b3e600",
            corner_radius=4, command=overlay.destroy
        ).grid(row=0, column=1, padx=(6, 0), sticky="ew")

    def confirm_delete_chat(self, profile: dict):
        overlay, modal = self.create_modal_backdrop("#ef4444")

        ctk.CTkLabel(
            modal, text="// УДАЛЕНИЕ ЧАТА",
            font=("Consolas", 15, "bold"), text_color="#ef4444"
        ).pack(pady=(18, 8), padx=16)

        ctk.CTkLabel(
            modal,
            text=f"Удалить переписку с {profile['name']}?\nИстория сообщений сотрётся безвозвратно.",
            font=("Consolas", 12), text_color="#e4e4e7",
            wraplength=310, justify="center"
        ).pack(pady=(0, 18), padx=16)

        btn_row = ctk.CTkFrame(modal, fg_color="transparent")
        btn_row.pack(fill="x", padx=16, pady=(0, 18))
        btn_row.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            btn_row, text="ДА, УДАЛИТЬ", height=38, font=("Consolas", 12, "bold"),
            text_color="#f4f4f5", fg_color="#ef4444", hover_color="#dc2626",
            corner_radius=4, command=lambda: self.execute_delete_chat(profile, overlay)
        ).grid(row=0, column=0, padx=(0, 6), sticky="ew")

        ctk.CTkButton(
            btn_row, text="ОТМЕНА", height=38, font=("Consolas", 12, "bold"),
            text_color="#09090b", fg_color="#ccff00", hover_color="#b3e600",
            corner_radius=4, command=overlay.destroy
        ).grid(row=0, column=1, padx=(6, 0), sticky="ew")

    def execute_delete_chat(self, profile: dict, overlay):
        overlay.destroy()
        if profile in self.matches:
            self.matches.remove(profile)
        self.active_chat = None
        self.save_progress()
        self.update_matches_list()
        self.update_chats_badge()
        self.show_toast_notification(f"🗑 Чат с {profile['name']} удалён")
        self.show_chats_list_screen()

    def apply_blocked_ui(self):
        self.status_lbl.configure(text="🚫 Вы в чёрном списке", text_color="#ef4444")
        self.msg_entry.configure(state="disabled", placeholder_text="Пользователь ограничил вам доступ к сообщениям")
        self.send_btn.configure(state="disabled")

    def refresh_chat_box(self):
        if not self.active_chat or not hasattr(self, "chat_scroll") or not self.chat_scroll.winfo_exists():
            return

        for widget in self.chat_scroll.winfo_children():
            widget.destroy()

        for msg in self.active_chat["messages"]:
            if msg["role"] == "system":
                continue

            is_user = (msg["role"] == "user")
            row = ctk.CTkFrame(self.chat_scroll, fg_color="transparent")
            row.pack(fill="x", pady=4, padx=4)

            bubble = ctk.CTkFrame(
                row,
                fg_color="#ccff00" if is_user else "#18181b",
                corner_radius=6,
                border_width=0 if is_user else 1,
                border_color="#27272a"
            )
            bubble.pack(side="right" if is_user else "left", padx=4)

            msg_lbl = ctk.CTkLabel(
                bubble,
                text=msg.get("content") or msg.get("text", ""),
                font=("Consolas", 13, "bold" if is_user else "normal"),
                text_color="#09090b" if is_user else "#f4f4f5",
                wraplength=260,
                justify="left"
            )
            msg_lbl.pack(padx=12, pady=8)

        self.chat_scroll.update_idletasks()
        self.chat_scroll._parent_canvas.yview_moveto(1.0)

    def send_message(self):
        if not self.active_chat:
            return
        text = self.msg_entry.get().strip()
        if not text:
            return

        self.msg_entry.delete(0, "end")
        self.active_chat["messages"].append({"role": "user", "content": text})
        self.refresh_chat_box()
        self.save_progress()

        # Увеличиваем счётчик версии диалога, чтобы при нескольких сообщениях подряд бот ответил на все сразу!
        msg_version = self.active_chat.get("msg_version", 0) + 1
        self.active_chat["msg_version"] = msg_version

        if self.active_chat.get("status") != "в сети":
            # Если не в сети — ждём от 5 до 45 секунд перед заходом
            online_delay = random.randint(5000, 45000)
        else:
            # Если уже в сети — пауза 1–3 секунды на "прочтение"
            online_delay = random.randint(1000, 3000)

        self.after(online_delay, lambda p=self.active_chat, v=msg_version: self.start_bot_typing(p, v))

    def start_bot_typing(self, profile: dict, version: int):
        # Если за это время ты успел дописать ещё сообщение, ждём новый таймер
        if profile.get("msg_version") != version:
            return

        profile["status"] = "в сети"
        self.update_matches_list()
        if self.active_chat == profile:
            bot_name = profile["name"].split(",")[0]
            self.status_lbl.configure(text="🟢 в сети", text_color="#4ade80")
            self.typing_lbl.configure(text=f"{bot_name} печатает...")

        threading.Thread(target=self.generate_ai_reply, args=(profile, version), daemon=True).start()

    def generate_ai_reply(self, profile: dict, version: int):
        start_time = time.time()
        user_info = {
            "name": self.user_name,
            "age": self.user_age,
            "bio": self.user_bio,
            "gender": self.user_gender
        }

        reply_text, delta = ai_service.generate_chat_reply(profile, user_info)

        new_aff = max(0, min(100, profile.get("affection", 50) + delta))
        profile["affection"] = new_aff
        if new_aff == 0:
            profile["blocked"] = True
            last_user_msgs = [m["content"] for m in profile["messages"] if m["role"] == "user"]
            last_text = last_user_msgs[-1] if last_user_msgs else "неизвестно"
            profile["block_reason"] = f"Сообщение: «{last_text}»"

        target_typing_sec = min(6.0, max(2.5, len(reply_text) * 0.04))
        elapsed = time.time() - start_time
        if elapsed < target_typing_sec:
            time.sleep(target_typing_sec - elapsed)

        if profile.get("msg_version") != version:
            return

        profile["messages"].append({"role": "assistant", "content": reply_text})
        self.after(0, lambda: self.on_reply_ready(profile))

    def on_reply_ready(self, profile: dict):
        if self.active_chat != profile:
            profile["unread"] = profile.get("unread", 0) + 1
            self.update_chats_badge()
            self.update_matches_list()
            self.play_notify_sound("msg")
        self.save_progress()

        if self.active_chat == profile:
            self.typing_lbl.configure(text="")
            self.refresh_chat_box()

            aff_val = profile.get("affection", 50)
            self.aff_lbl.configure(text=f"❤️ {aff_val}%")
            self.aff_bar.set(aff_val / 100)

            if profile.get("blocked"):
                if profile.get("blocked"):
                    profile["blocked_at"] = datetime.now().strftime("%d.%m.%Y %H:%M")
                    profile["offense_count"] = profile.get("offense_count", 0) + 1
                    self.save_progress()
                    self.apply_blocked_ui()
                    return

        version = profile.get("msg_version", 0)
        offline_delay = random.randint(15000, 40000)
        self.after(offline_delay, lambda p=profile, v=version: self.go_offline_if_idle(p, v))

    def on_user_typing(self):
        if self.active_chat and self.msg_entry.get().strip():
            self.active_chat["last_typing_time"] = time.time()

    def go_offline_if_idle(self, profile: dict, version: int):
        if profile.get("msg_version", 0) != version:
            return

        is_typing_now = False
        if self.active_chat == profile and hasattr(self, "msg_entry") and self.msg_entry.winfo_exists():
            if self.msg_entry.get().strip() != "":
                is_typing_now = True

        recently_typed = (time.time() - profile.get("last_typing_time", 0)) < 10.0

        if is_typing_now or recently_typed:
            self.after(10000, lambda p=profile, v=version: self.go_offline_if_idle(p, v))
            return

        profile["status"] = "не в сети"
        self.update_matches_list()
        if self.active_chat == profile:
            self.status_lbl.configure(text="⚫ не в сети", text_color="#71717a")

    def proactive_tick(self):
        if self.current_account and self.matches:
            now = time.time()
            candidates = [
                p for p in self.matches
                if p.get("proactive_enabled", True)
                and not p.get("blocked")
                and p.get("user_blocked_until", 0) <= now
                and p.get("unread", 0) == 0
                and p.get("affection", 50) >= 45
                and (now - p.get("last_msg_time", 0)) >= 180
                and self.active_chat != p
            ]
            if candidates and random.random() < 0.35:
                target = random.choice(candidates)
                target["last_msg_time"] = now
                self.trigger_proactive_chat(target)

        self.after(30000, self.proactive_tick)

    def trigger_proactive_chat(self, profile: dict):
        profile["status"] = "в сети"
        self.update_matches_list()

        def worker():
            text = ai_service.generate_proactive_message(
                profile, self.user_name, self.user_bio, self.user_gender
            )
            self.after(0, lambda: self.on_proactive_ready(profile, text))

        threading.Thread(target=worker, daemon=True).start()

    def on_proactive_ready(self, profile: dict, text: str):
        if profile.get("blocked") or profile.get("user_blocked_until", 0) > time.time():
            return
        profile["messages"].append({
            "role": "bot",
            "content": text,
            "time": datetime.now().strftime("%H:%M")
        })

        profile["last_msg_time"] = time.time()
        profile["unread"] = profile.get("unread", 0) + 1
        self.save_progress()
        self.update_matches_list()
        self.update_chats_badge()
        self.show_toast_notification(f"💬 {profile['name']}: {text[:36]}...")

        ver = profile.get("msg_version", 0) + 1
        profile["msg_version"] = ver
        self.after(20000, lambda p=profile, v=ver: self.go_offline_if_idle(p, v))


if __name__ == "__main__":
    app = DatingApp()
    app.mainloop()