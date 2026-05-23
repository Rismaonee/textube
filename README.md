# Textube

A terminal-based YouTube Music (YTM) player with a beautiful, lightweight Textual user interface.

![Textube TUI Player](textube_preview.png)

## Features
- **YouTube Music Catalog**: Stream directly from the official YouTube Music API.
- **TUI Dashboard**: Built with Textual, featuring full search capability, playlists, dynamic queues, and terminal-friendly navigation.
- **Audio Effects / EQ**: Includes equalizer presets (balanced, bass boost, vocals, lofi) powered by mpv.
- **Continuous Playback**: Handles audio streaming in the background using a Unix socket IPC daemon.
- **Lightweight**: Minimum resource footprint.

---

## Installation

Textube is cross-platform and runs on macOS, Linux, and Windows. It requires **Python 3** and **mpv** installed on your system.

### macOS

Install Textube via Homebrew:

```bash
brew tap Rismaonee/tap
brew install textube
```

### Linux (Ubuntu/Debian, Fedora, Arch)

1. **Install mpv** (required for playback):
   * Ubuntu/Debian: `sudo apt install mpv`
   * Fedora: `sudo dnf install mpv`
   * Arch Linux: `sudo pacman -S mpv`
2. **Install Textube**:
   Clone the repository and install dependencies:
   ```bash
   git clone https://github.com/Rismaonee/textube.git
   cd textube
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. **Run the player**:
   ```bash
   python3 app.py
   ```

### Windows

1. **Install mpv** (required for playback):
   Install via winget in PowerShell:
   ```powershell
   winget install mpv.mpv
   ```
   *(Ensure that the `mpv` executable is added to your system's PATH).*
2. **Install Textube**:
   Clone the repository and install dependencies:
   ```powershell
   git clone https://github.com/Rismaonee/textube.git
   cd textube
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. **Run the player**:
   ```powershell
   python app.py
   ```

---

## Usage

Start the player:
```bash
# On macOS (installed via brew)
textube

# On other OS (from inside the project directory)
python app.py
```

Press `?` in the application to view the list of keyboard shortcuts.
