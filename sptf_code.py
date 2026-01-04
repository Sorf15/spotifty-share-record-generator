import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import requests
import io
import colorsys
import os
from PIL import Image, ImageDraw, ImageOps, ImageFilter, ImageFont, ImageTk
import base64
import sys
from dotenv import load_dotenv
load_dotenv()

def resource_path(relative_path):
    """ Получает абсолютный путь к ресурсам, работает и для dev, и для PyInstaller """
    try:
        # PyInstaller создает временную папку в _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)

CLIENT_ID = os.getenv('CLIENT_ID')
CLIENT_SECRET = os.getenv("CLIENT_SECRET")
FONT_PATH_BOLD = resource_path("Bold.woff2") # Bold
FONT_PATH_REG  = resource_path("Regular.woff2")   # Regular

FONT_SIZE_TITLE = 100
FONT_SIZE_SUB   = 80

def getToken() -> str:
    auth_str = f"{CLIENT_ID}:{CLIENT_SECRET}"
    auth_base64 = base64.b64encode(auth_str.encode()).decode()

    url = 'https://accounts.spotify.com/api/token'

    headers = {
        'Authorization': f'Basic {auth_base64}'
    }

    data = {
        'grant_type': 'client_credentials'
    }

    response = requests.post(url, headers=headers, data=data)

    if response.status_code == 200:
        body = response.json()
        token = body.get('access_token')
        return token
    else:
        messagebox.showerror("Error", f"Error Token: {response.status_code}")
    return ""

def get_average_color_hex(image: Image.Image) -> tuple[str, tuple[int, int, int]]:
    img_tiny = image.resize((1, 1), resample=Image.Resampling.BOX)
    rgb_color = img_tiny.getpixel((0, 0))
    if len(rgb_color) > 3: rgb_color = rgb_color[:3]
    hex_color = '{:02x}{:02x}{:02x}'.format(*rgb_color)
    return hex_color, rgb_color

def is_color_light(rgb_color: tuple[int, int, int]) -> bool:
    r, g, b = rgb_color
    # ITU BT.601
    brightness = (r * 299 + g * 587 + b * 114) / 1000
    return brightness > 180 

def lighten_color(rgb_color: tuple[int, int, int], amount_percent: float) -> tuple[int, int, int]:
    r, g, b = [x / 255.0 for x in rgb_color]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    new_l = min(1.0, l * (1 + amount_percent / 100.0))
    if l == 0: new_l = amount_percent / 100.0
    r_new, g_new, b_new = colorsys.hls_to_rgb(h, new_l, s)
    return (int(r_new * 255), int(g_new * 255), int(b_new * 255))

def recolor_image_to_black(image: Image.Image) -> Image.Image:
    black_fill = Image.new("RGBA", image.size, (0, 0, 0, 255))
    result = Image.new("RGBA", image.size, (0, 0, 0, 0))
    result.paste(black_fill, (0, 0), mask=image)
    return result

def create_transparent_squircle(size, color, radius):
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    fill_color = color + (255,) 
    draw.rounded_rectangle([(0, 0), size], radius=radius, fill=fill_color)
    return img

def download_image(url):
    print(f"Downloading: {url[:30]}...")
    headers = {'User-Agent': 'Mozilla/5.0'}
    try:
        response = requests.get(url, headers=headers, stream=True, timeout=10)
        response.raise_for_status()
        return Image.open(io.BytesIO(response.content)).convert('RGBA')
    except Exception as e:
        messagebox.showerror("Error", f"Download Failed: {e}")
        return None

def create_dummy_image(filename, size, color, text):
    if not os.path.exists(resource_path(filename)):
        messagebox.showerror('Error', f"File {filename} is not found, replacing...")
        img = Image.new('RGB', size, color)
        img.save(filename)


def render_text_line(text, font_path, font_size, color):
    """
    Render text as img
    if width > 1000px, scale down
    """
    try:
        font = ImageFont.truetype(font_path, font_size)
    except IOError:
        messagebox.showerror('Error', f"[!] font {font_path} is not found")
        font = ImageFont.load_default()

    bbox = font.getbbox(text) 
    text_width = bbox[2]
    text_height = bbox[3] + 5 # +5 for letters y, g, j

    img = Image.new("RGBA", (text_width, text_height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.text((0, 0), text, font=font, fill=color)

    # Логика масштабирования
    if text_width > 1000:
        print(f"Too wide! '{text}' > 1000px ({text_width}px). Scaling down...")
        ratio = 1040 / text_width
        new_height = int(text_height * ratio)
        img = img.resize((1000, new_height), Image.Resampling.LANCZOS)
    
    return img



def get_spotify_track_data(spotify_url: str, token: str) -> str:
    uri_short = spotify_url.replace('https://open.spotify.com/track/', '').split('?si=')[0]
    endpoint = f'https://api.spotify.com/v1/tracks/{uri_short}?market=MD'
    header = {
        "Authorization": f"Bearer {token}"
    }

    response = requests.get(endpoint, headers=header)

    if response.status_code == 200:
        body = response.json()
        return (body, uri_short)
    elif response.status_code == 401:
        app.token = getToken()
        header = {
            "Authorization": f"Bearer {token}"
        }
        response = requests.get(endpoint, headers=header)
        if response.status_code == 200:
            body = response.json()
            return (body, uri_short)    
        else:
            messagebox.showerror('Error', f"Error GetTrack: {response.status_code}")
        return ("", "")
    else:
        messagebox.showerror('Error', f"Error GetTrack: {response.status_code}")
    return ("", "")

def generate_composition(response, spotify_uri, track, artist):
    img_url = response['album']['images'][0]['url']
    
    #const
    CANVAS_W, CANVAS_H = 1200, 1250
    SIZE_IMG_MAIN = (640, 640)
    SIZE_IMG_2    = (400, 800)  # disc
    SIZE_CODE     = (640, 160) 
    SIZE_IMG_1    = (1040 , 282) # player
    
    PADDING_TOP = 60
    GAP_BELOW_CODE = 0
    GAP_BETWEEN_LINES = 15

    GAP_BOTTOM  = 25
    CORNER_RADIUS = 80

    # check file existance
    create_dummy_image("img2.png", SIZE_IMG_2, (100, 100, 200), "IMG 2")
    create_dummy_image("img1.png", SIZE_IMG_1, (100, 200, 100), "IMG 1")

    if not img_url: 
        return
    
    if not spotify_uri:
        return

    main_img = download_image(img_url)
    if not main_img: return
    
    _, avg_rgb = get_average_color_hex(main_img)
    bg_color = lighten_color(avg_rgb, 40)
    avg_hex = '{:02x}{:02x}{:02x}'.format(*avg_rgb)

    is_light = is_color_light(bg_color)

    main_img = main_img.resize(SIZE_IMG_MAIN, Image.Resampling.LANCZOS)

    if is_light:
        print(f"Background is to light (RGB: {bg_color}). Switching to dar mode.")
        code_bar_color = "black"
    else:
        print(f"Background is dark (RGB: {bg_color}). Continue.")
        code_bar_color = "white"
    code_url = f"https://scannables.scdn.co/uri/plain/jpeg/{avg_hex}/{code_bar_color}/640/spotify:track:{spotify_uri}"
    code_img = download_image(code_url)
    if code_img:
        code_img = code_img.resize(SIZE_CODE, Image.Resampling.LANCZOS)
    else:
        return
    
    text_line_1_str = track
    text_line_2_str = artist


    color ="#000000" if is_light else "#FFFFFF"
    txt_img_1 = render_text_line(text_line_1_str, FONT_PATH_BOLD, FONT_SIZE_TITLE, color)
    txt_img_2 = render_text_line(text_line_2_str, FONT_PATH_REG, FONT_SIZE_SUB, color)

    #local files
    try:
        local_img2 = Image.open(resource_path("img2.png")).convert("RGBA")
        local_img2 = local_img2.resize(SIZE_IMG_2, Image.Resampling.LANCZOS)
        
        local_img1 = Image.open(resource_path("img1.png")).convert("RGBA")
        local_img1 = local_img1.resize(SIZE_IMG_1, Image.Resampling.LANCZOS)

        if is_light:
            local_img1 = recolor_image_to_black(local_img1)
    except Exception as e:
        messagebox.showerror('Error', f"Error opening files:: {e}")
        return

    #Final
    final_canvas = create_transparent_squircle((CANVAS_W, CANVAS_H), bg_color, CORNER_RADIUS)

    
    start_x = (CANVAS_W - (SIZE_IMG_MAIN[0] + SIZE_IMG_2[0])) // 2
    pos_main = (start_x, PADDING_TOP)
    pos_img2 = (start_x + SIZE_IMG_MAIN[0], PADDING_TOP)
    pos_code = (start_x, PADDING_TOP + SIZE_IMG_MAIN[1])
    pos_txt1 = (start_x, PADDING_TOP + SIZE_IMG_MAIN[1] + SIZE_CODE[1] + GAP_BELOW_CODE)
    pos_txt2 = (start_x, PADDING_TOP + SIZE_IMG_MAIN[1] + SIZE_CODE[1] + GAP_BELOW_CODE +  GAP_BETWEEN_LINES + 100)
    pos_img1_y = PADDING_TOP + SIZE_IMG_MAIN[1] + SIZE_CODE[1] + GAP_BOTTOM
    pos_img1 = (start_x, pos_img1_y + 120)
    final_canvas.paste(main_img, pos_main, main_img)
    final_canvas.paste(local_img2, pos_img2, local_img2)
    final_canvas.paste(code_img, pos_code, code_img)
    final_canvas.paste(txt_img_1, pos_txt1, txt_img_1)
    final_canvas.paste(txt_img_2, pos_txt2, txt_img_2)
    final_canvas.paste(local_img1, pos_img1, local_img1)

    return final_canvas


class SpotifyGeneratorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Spotify Art Generator")
        self.root.geometry("600x800")
        self.token = getToken()
        
        self.generated_image = None 

        style = ttk.Style()
        style.configure("TButton", font=("Arial", 10), padding=5)
        style.configure("TLabel", font=("Arial", 11))
        
        #url
        frame_url = ttk.Frame(root, padding=10)
        frame_url.pack(fill=tk.X)
        
        ttk.Label(frame_url, text="Enter URL:").pack(anchor=tk.W)
        self.entry_url = ttk.Entry(frame_url)
        self.entry_url.pack(fill=tk.X, pady=5)
        #default
        self.entry_url.insert(0, "https://open.spotify.com/track/53iuhJlwXhSER5J2IYYv1W")

        #title (checkbox + entry)
        frame_title = ttk.Frame(root, padding=10)
        frame_title.pack(fill=tk.X)
        
        self.var_title_check = tk.BooleanVar(value=False)
        self.cb_title = ttk.Checkbutton(frame_title, variable=self.var_title_check, command=self.toggle_title_state)
        self.cb_title.grid(row=0, column=0, padx=5)
        
        ttk.Label(frame_title, text="Title:").grid(row=0, column=1, padx=5)
        
        self.entry_title = ttk.Entry(frame_title, width=40, state=tk.DISABLED)
        self.entry_title.grid(row=0, column=2, padx=5, sticky="ew")
        self.entry_title.insert(0, "Song Title Placeholder")

        #artist (checkbox + entry)
        frame_artist = ttk.Frame(root, padding=10)
        frame_artist.pack(fill=tk.X)
        
        self.var_artist_check = tk.BooleanVar(value=False)
        self.cb_artist = ttk.Checkbutton(frame_artist, variable=self.var_artist_check, command=self.toggle_artist_state)
        self.cb_artist.grid(row=0, column=0, padx=5)
        
        ttk.Label(frame_artist, text="Artist:").grid(row=0, column=1, padx=5)
        
        self.entry_artist = ttk.Entry(frame_artist, width=40, state=tk.DISABLED)
        self.entry_artist.grid(row=0, column=2, padx=5, sticky="ew")
        self.entry_artist.insert(0, "Artist Name")

        #buttons
        frame_btns = ttk.Frame(root, padding=10)
        frame_btns.pack(fill=tk.X)
        
        self.btn_preview = ttk.Button(frame_btns, text="Preview", command=self.start_generation)
        self.btn_preview.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        
        self.btn_save = ttk.Button(frame_btns, text="Save", command=self.save_image, state=tk.DISABLED)
        self.btn_save.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

        #img/placehoder
        self.lbl_image = ttk.Label(root, text="Here you'll see the image", background="#ccc", anchor="center")
        self.lbl_image.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
    def toggle_title_state(self):
        state = tk.NORMAL if self.var_title_check.get() else tk.DISABLED
        self.entry_title.config(state=state)

    def toggle_artist_state(self):
        state = tk.NORMAL if self.var_artist_check.get() else tk.DISABLED
        self.entry_artist.config(state=state)

    def start_generation(self):
        self.btn_preview.config(state=tk.DISABLED, text="Generating...")
        threading.Thread(target=self.process_image, daemon=True).start()

    def process_image(self):
        url = self.entry_url.get().strip()
        link = get_spotify_track_data(url, self.token)
        self.song_uri = link[1]

        if self.var_title_check.get():
            title = self.entry_title.get()
        else: 
            title = link[0]['name']

        if self.var_artist_check.get():
            artist = self.entry_artist.get()
        else:
            artist = link[0]['artists'][0]['name']
            for i in range(1, len(link[0]['artists'])):
                artist += ', '
                artist += link[0]['artists'][i]['name']
        
        try:
            
            pil_image = generate_composition(link[0], link[1], title, artist)
            self.generated_image = pil_image
            
            preview_h = 400
            ratio = preview_h / pil_image.height
            preview_w = int(pil_image.width * ratio)
            
            preview_img = pil_image.resize((preview_w, preview_h), Image.Resampling.LANCZOS)
            self.photo_image = ImageTk.PhotoImage(preview_img)
            
            
            self.root.after(0, self.update_preview)
            
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
            self.root.after(0, lambda: self.btn_preview.config(state=tk.NORMAL, text="Preview"))

    def update_preview(self):
        self.lbl_image.config(image=self.photo_image, text="")
        self.btn_preview.config(state=tk.NORMAL, text="Preview")
        self.btn_save.config(state=tk.NORMAL)

    def save_image(self):
        if not self.generated_image:
            return
            
        file_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG files", "*.png"), ("All files", "*.*")],
            initialfile=f"{self.song_uri}.png"
        )
        
        if file_path:
            try:
                self.generated_image.save(file_path)
            except Exception as e:
                messagebox.showerror("Could not save the image", str(e))


root = tk.Tk()
app = SpotifyGeneratorApp(root)
if __name__ == "__main__":
    root.mainloop()

    pass