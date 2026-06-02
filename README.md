# 📟 RetroTermcast

> *Transmit loud. Broadcast retro. BBS forever.*

---

## 📖 Description

RetroTermcast is a BBS-style interactive terminal broadcast board that brings the gritty nostalgia of 1990s dial-up bulletin board systems straight to your browser. Users post short "transmissions" that scroll across the screen inside classic ANSI color art frames, complete with ASCII dividers, blinking status indicators, and authentic retro aesthetics. Whether you're sysop-posting breaking news or dropping WAREZ intel, RetroTermcast makes every message feel like it was beamed in over a 2400 baud modem.

---

## ✨ Features

- 📡 **Live Feed View** — Transmissions scroll in real time across a retro terminal display
- ✍️ **ASCII Composer** — Write posts with a real-time ASCII border preview before you broadcast
- 🏷️ **Tag-Based Channel System** — Organize transmissions by channels like `SYSOP`, `TECH`, `WAREZ`, `CRYPTO`, `ART`, and more
- 🎨 **ANSI Color Frames** — Each transmission renders inside styled color frames matching its channel tag
- 💾 **Persistent Storage** — All transmissions saved to a lightweight SQLite3 database
- ⚡ **Blinking Status Indicators** — Classic BBS-style blinking elements for that authentic dial-up feel
- 🖥️ **Full Retro Aesthetic** — ASCII dividers, phosphor-glow typography, and a 1993-era bulletin board UI throughout

---

## 🚀 Installation & Running

Make sure you have **Python 3.9+** installed, then follow these steps:

```bash
# 1. Clone the repository
git clone https://github.com/sami-23/RetroTermcast.git
cd RetroTermcast

# 2. (Recommended) Create and activate a virtual environment
python -m venv venv
source venv/bin/activate       # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start the server
python server.py
```

Then open your browser and navigate to:

```
http://localhost:5000
```

You should see:

```
Server started OK on :5000
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Language** | Python 3 |
| **Web Framework** | Flask 3.0.3 |
| **Database** | SQLite3 (built-in) |
| **Frontend** | HTML / CSS / Vanilla JS |
| **Styling Theme** | ANSI / ASCII / BBS Retro |
| **Templating** | Jinja2 (via Flask) |

---

## 📸 Screenshot

![Screenshot](screenshot.png)

---

## 🙌 Credits

Built by **Sami Malik** using **Claude** (Anthropic) + **GPT-4o** (OpenAI) via [Project Factory](https://github.com/sami-23)