from kivy.lang import Builder
from kivy.core.window import Window
from kivy.uix.image import Image
from kivy.animation import Animation
from kivymd.app import MDApp
from kivymd.uix.filemanager import MDFileManager
from kivymd.toast import toast
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDRaisedButton, MDFlatButton
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.menu import MDDropdownMenu
from kivy.metrics import dp
import os
import cv2 as cv
import numpy as np
import platform

Window.size = (400, 700)

KV = '''
BoxLayout:
    orientation: 'vertical'

    MDTopAppBar:
        title: "🖼️ Image Processor"
        elevation: 4
        md_bg_color: app.theme_cls.primary_color
        specific_text_color: 1, 1, 1, 1
        left_action_items: [["image", lambda x: app.toggle_drive_menu()]]

    MDBoxLayout:
        orientation: 'horizontal'
        padding: dp(10)
        spacing: dp(10)
        size_hint_y: None
        height: dp(50)

        MDLabel:
            text: "Select a drive:"
            halign: "left"
            theme_text_color: "Secondary"
            size_hint_y: None
            height: dp(24)

        MDRaisedButton:
            id: drive_button
            text: "Choose Drive"
            on_release: app.toggle_drive_menu()
            md_bg_color: app.theme_cls.primary_light
            size_hint_y: None
            height: dp(40)

    ScrollView:
        MDGridLayout:
            id: image_box
            cols: 2
            adaptive_height: True
            padding: dp(12)
            spacing: dp(12)

    MDBoxLayout:
        orientation: 'vertical'
        size_hint: None, None
        size: dp(48), dp(120)
        pos_hint: {'right': 1, 'y': 0.3}
        spacing: dp(8)
        padding: dp(4)

        MDRaisedButton:
            text: '↑'
            on_release: app.scroll_to_top()

        MDRaisedButton:
            text: '↓'
            on_release: app.scroll_to_bottom()
'''

class ImageApp(MDApp):
    def build(self):
        self.theme_cls.primary_palette = "DeepPurple"
        self.theme_cls.theme_style = "Light"
        self.file_manager = MDFileManager(
            exit_manager=self.exit_manager,
            select_path=self.select_path,
            ext=['.png', '.jpg', '.jpeg', '.webp'],
            search='all',
            preview=True,
            use_access=True,
            sort_by='name'
        )
        self.menu = None
        self.processed_images = {}
        return Builder.load_string(KV)

    def toggle_drive_menu(self):
        if not self.menu:
            self.create_drive_dropdown()

        self.menu.caller = self.root.ids.drive_button
        self.menu.open()

    def create_drive_dropdown(self):
        drives = self.get_available_drives()
        menu_items = [
            {"text": drive, "viewclass": "OneLineListItem", "on_release": lambda x=drive: self.open_drive(x)}
            for drive in drives
        ]
        self.menu = MDDropdownMenu(items=menu_items, width_mult=4)

    def get_available_drives(self):
        drives = []
        if platform.system() == "Windows":
            import string
            drives = [f"{d}:/" for d in string.ascii_uppercase if os.path.exists(f"{d}:/")]
        else:
            drives = ["/mnt", "/media", "/"]  # Unix-like systems
        return drives

    def open_drive(self, drive):
        self.menu.dismiss()
        self.file_manager.show(drive)

    def exit_manager(self, *args):
        self.file_manager.close()

    def select_path(self, path):
        self.exit_manager()
        if path and os.path.exists(path):
            toast("🔄 Processing image...")
            self.process_and_display(path)
        else:
            toast("❌ Invalid image path")

    def process_and_display(self, path):
        img = cv.imread(path, cv.IMREAD_GRAYSCALE)
        if img is None:
            toast("⚠️ Could not load image.")
            return

        blur = cv.GaussianBlur(img, (5, 5), 0)
        _, th3 = cv.threshold(blur, 0, 255, cv.THRESH_BINARY + cv.THRESH_OTSU)
        kernel = np.ones((9, 9), np.uint8)
        opening = cv.morphologyEx(th3, cv.MORPH_OPEN, kernel)
        inv_op = np.max(opening) - opening
        roi_img = cv.multiply(img, inv_op)

        self.processed_images = {
            'Original': img,
            'Thresholded': th3,
            'Opened': opening,
            'Inverse ROI': roi_img
        }

        toast("✅ Image processed.")
        self.show_all_images()

    def show_all_images(self):
        image_box = self.root.ids.image_box
        image_box.clear_widgets()

        for label, img_data in self.processed_images.items():
            texture = self.convert_to_texture(img_data)

            card = MDCard(
                orientation='vertical',
                size_hint_y=None,
                height=dp(220),
                elevation=8,
                radius=[16],
                padding=dp(8),
                md_bg_color=(0.95, 0.95, 1, 1)
            )

            kivy_img = Image(texture=texture, allow_stretch=True, keep_ratio=True)
            card.add_widget(kivy_img)

            card.add_widget(MDLabel(
                text=label,
                halign="center",
                font_style="Subtitle2",
                theme_text_color="Primary"
            ))

            anim = Animation(opacity=0, d=0)
            anim += Animation(opacity=1, d=0.5)
            card.opacity = 0
            anim.start(card)

            image_box.add_widget(card)

    def scroll_to_top(self):
        self.root.children[1].scroll_y = 1

    def scroll_to_bottom(self):
        self.root.children[1].scroll_y = 0

    def convert_to_texture(self, image_data):
        from kivy.graphics.texture import Texture
        img_rgb = cv.cvtColor(image_data, cv.COLOR_GRAY2RGB)
        texture = Texture.create(size=(img_rgb.shape[1], img_rgb.shape[0]), colorfmt='rgb')
        texture.blit_buffer(img_rgb.tobytes(), colorfmt='rgb', bufferfmt='ubyte')
        texture.flip_vertical()
        return texture

if __name__ == "__main__":
    ImageApp().run()
