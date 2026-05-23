# Textube

A terminal-based YouTube Music (YTM) player with a beautiful Textual user interface.

## Features
- **YouTube Music Catalog**: Stream directly from the official YouTube Music API.
- **TUI Dashboard**: Built with Textual, featuring full search capability, playlists, dynamic queues, and terminal-friendly navigation.
- **Audio Effects / EQ**: Includes equalizer presets (balanced, bass boost, vocals, lofi) powered by mpv.
- **Continuous Playback**: Handles audio streaming in the background using a Unix socket IPC daemon.
- **Lightweight**: Minimum resource footprint.

## Requirements
- macOS 14.0 or newer
- **mpv**: Required for audio playback.

## Installation

Install Textube via Homebrew:

```bash
brew tap Rismaonee/tap
brew install textube
```

## Usage

Start the player by running:
```bash
textube
```

Press `?` in the application to view the list of keyboard shortcuts.
