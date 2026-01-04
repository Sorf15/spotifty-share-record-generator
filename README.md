# Spotify Record Generator

A desktop application built with Python and Tkinter that allows you to create Spotify record-artwork cards.

<img src="app.png" height=350px>

## Features

* GUI Interface
* Automatically generates a matching background
* Automatically detects if the background is light or dark and switches text/code color (Black/White)
* Spotify Codes
* Custom Text

## Examples
<img src="ex1.png" height=150px>
<img src="ex2.png" height=150px>
<img src="ex3.png" height=150px>

## Installation

### Prerequisites

* Python 3.8+
* pip (Python Package Manager)


```bash
git clone https://github.com/your-username/spotify-art-generator.git
cd spotify-art-generator
pip install -r requirements.txt

```

## Configuration (Required)

To fetch track data (such as track name, artist, image), the application needs access to the Spotify API. You must set up a `.env` file with your credentials.

### 1. Get Spotify Credentials

1. Go to the [Spotify Developer Dashboard](https://developer.spotify.com/dashboard/).
2. Log in and click **"Create App"**.
3. Give your app a name (e.g., "Art Generator") and description.
4. Once created, open the app settings and find your **Client ID** and **Client Secret**.

### 2. Create the .env file

1. Create a new file named `.env` in the root folder of the project.
2. Paste your credentials inside it like this:

```env
CLIENT_ID=your_client_id_here
CLIENT_SECRET=your_client_secret_here
```

## Usage

1. Run the script:
```bash
python sptf_code.py
```
2. **Paste Spotify URL**: The URL of the track (e.g., `https://open.spotify.com/track/53iuhJlwXhSER5J2IYYv1W`).
4. **Customize Text**:
* Check the boxes to enable custom text editing.
* Uncheck to fetch the data from spotify.


5. Click **"Preview"** to generate the image.
6. Click **"Save"** to export the result as a `.png` file.

## Building executable (.exe)

You can compile this application into a standalone `.exe` file using PyInstaller. This allows you to share it with friends who don't have Python installed.

```bash
pyinstaller --noconsole --onefile --add-data "Bold.woff2;." --add-data "Regular.woff2;." --add-data "img1.png;." --add-data "img2.png;." sptf_code.py

```

*Note: The separator `;` is for Windows. Use `:` for Mac/Linux.*
