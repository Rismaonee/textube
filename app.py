import sys
import threading
import time
from datetime import timedelta

# Textual imports
from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal, Vertical
from textual.widgets import Header, Footer, Label, Input, ListItem, ListView, Button, Static
from textual.reactive import reactive

# Project imports
from playback import PlaybackManager
from ytmusicapi import YTMusic

class TextubeApp(App):
    """The main TUI Application representing the YouTube Music Player."""
    
    CSS = """
    Screen {
        background: #121212;
    }

    #main-layout {
        height: 100%;
        width: 100%;
    }

    #sidebar {
        width: 25%;
        height: 100%;
        background: #181818;
        border-right: solid #282828;
        padding: 1;
    }

    #content-area {
        width: 75%;
        height: 100%;
        padding: 1;
    }

    .section-title {
        color: #FF0000; /* YouTube Red color theme */
        text-style: bold;
        margin-bottom: 1;
    }

    #player-bar {
        height: 6;
        background: #181818;
        border-top: solid #282828;
        dock: bottom;
        padding: 1;
    }

    #track-info {
        width: 50%;
    }

    #track-title {
        text-style: bold;
        color: white;
    }

    #track-artist {
        color: #b3b3b3;
    }

    #controls-container {
        width: 50%;
        align: right middle;
    }

    #progress-label {
        color: #b3b3b3;
        margin-top: 1;
    }
    
    ListView {
        background: #121212;
        border: none;
    }
    
    #tracks-list {
        height: 1fr;
    }
    
    #playlists-list {
        height: 1fr;
    }
    
    #eq-list {
        height: 1fr;
    }
    
    ListItem {
        padding: 0 1;
        background: #181818;
        margin-bottom: 0;
    }
    
    ListItem:hover {
        background: #282828;
    }

    ListItem.-active {
        background: #FF0000;
        color: white;
        text-style: bold;
    }

    #eq-section-title {
        margin-top: 2;
    }
    """

    BINDINGS = [
        ("space", "toggle_play", "Play/Pause"),
        ("left", "seek_backward", "Seek -10s"),
        ("right", "seek_forward", "Seek +10s"),
        ("up", "volume_up", "Vol Up"),
        ("down", "volume_down", "Vol Down"),
        ("slash", "focus_search", "Search"),
        ("q", "quit", "Quit"),
    ]

    # Reactive variables for UI updates
    track_title = reactive("No Song Loaded")
    track_artist = reactive("Search for a track above")
    track_progress = reactive("00:00 / 00:00")
    playback_status = reactive("Volume: 100% | Idle")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.ytm = None
        self.playback_mgr = PlaybackManager()
        self.current_volume = 100
        self.active_song = None
        self.loading_song = False

        # Register signal handlers for clean exit when terminal closes
        import signal
        import sys

        def clean_exit_handler(signum, frame):
            self.playback_mgr.stop()
            sys.exit(0)

        signal.signal(signal.SIGTERM, clean_exit_handler)
        signal.signal(signal.SIGHUP, clean_exit_handler)

    def on_mount(self) -> None:
        """Runs when the app mounts."""
        self.notify("Starting Audio Engine...", severity="information")
        threading.Thread(target=self._initialize_backend, daemon=True).start()

    def _initialize_backend(self):
        max_retries = 3
        delay = 1.0
        for attempt in range(max_retries):
            try:
                # Initialize YouTube Music client (anonymous API wrapper)
                self.ytm = YTMusic()
                break
            except Exception as e:
                if attempt == max_retries - 1:
                    self.notify(f"Engine Startup Error (API): {e}", severity="error")
                    return
                time.sleep(delay)
                delay *= 2

        try:
            # Start background audio player
            self.playback_mgr.start()
            
            # Populate Sidebar
            self.call_from_thread(self._populate_sidebar)
            
            # Start polling playback status (run via main loop to prevent no-loop error)
            self.call_from_thread(self.set_interval, 1.0, self.update_playback_state)
            
            self.notify("Audio Engine Connected! Ready to search.", severity="success")
        except Exception as e:
            self.notify(f"Engine Startup Error: {e}", severity="error")

    def _populate_sidebar(self):
        # 1. Populate category items
        list_view = self.query_one("#playlists-list", ListView)
        list_view.clear()
        
        categories = [
            ("🔥 Trending Hits", "trending"),
            ("🌎 Global Charts", "charts"),
            ("🎸 Rock & Indie", "rock"),
            ("☕ Lofi & Study", "lofi"),
            ("🕺 Dance & Pop", "dance"),
        ]
        
        for name, category_id in categories:
            item = ListItem(Label(name))
            item.item_type = "category"
            item.category_type = category_id
            list_view.append(item)

        # 2. Populate EQ items
        eq_list = self.query_one("#eq-list", ListView)
        eq_list.clear()
        
        eq_presets = [
            ("🔊 Flat (Off)", "flat"),
            ("🔊 Balanced 🎧", "balanced"),
            ("🔊 Bass Boost 🥁", "bass"),
            ("🔊 Clear Vocals 🎙️", "vocals"),
            ("🔊 Lofi / Warm ☕", "lofi"),
        ]
        
        for name, preset_id in eq_presets:
            item = ListItem(Label(name))
            item.item_type = "eq"
            item.preset_type = preset_id
            eq_list.append(item)

    def compose(self) -> ComposeResult:
        """Defines the layouts grid."""
        yield Header(show_clock=True)
        
        yield Horizontal(
            # Sidebar: Categories navigation
            Vertical(
                Label("BROWSE", classes="section-title"),
                ListView(id="playlists-list"),
                Label("EQUALIZER", classes="section-title", id="eq-section-title"),
                ListView(id="eq-list"),
                id="sidebar"
            ),
            # Content Area: Search and tracks listings
            Vertical(
                Label("SEARCH & STREAM", classes="section-title"),
                Input(placeholder="Type song title or artist and press Enter...", id="search-input"),
                ListView(id="tracks-list"),
                id="content-area"
            ),
            id="main-layout"
        )
        
        # Footer Player Bar
        yield Horizontal(
            Vertical(
                Label(self.track_title, id="track-title"),
                Label(self.track_artist, id="track-artist"),
                id="track-info"
            ),
            Vertical(
                Label(self.playback_status, id="device-label"),
                Label(self.track_progress, id="progress-label"),
                id="controls-container"
            ),
            id="player-bar"
        )
        yield Footer()

    def update_playback_state(self) -> None:
        """Polls backend player status and updates TUI widgets."""
        if not self.playback_mgr.is_running():
            return

        try:
            state = self.playback_mgr.get_playback_state()
            
            # Skip checking auto-next while a new song is buffering
            if self.loading_song:
                if not state.get("is_idle") and (state.get("progress_sec", 0) > 0 or state.get("is_playing")):
                    self.loading_song = False
                return

            if self.active_song:
                # If mpv finished playing (returned to idle), load the next song
                if state.get("is_idle"):
                    self.call_from_thread(self.play_next_song)
                    return

                self.track_title = self.active_song.get("title", "Unknown Track")
                self.track_artist = self.active_song.get("artist", "Unknown Artist")
                
                # Format progress
                progress_sec = state.get("progress_sec", 0)
                duration_sec = state.get("duration_sec", 0)
                
                # Use duration from search metadata if mpv reports 0
                if duration_sec == 0:
                    duration_sec = self.active_song.get("duration_sec", 180)
                
                prog_str = str(timedelta(seconds=progress_sec))[2:7]
                dur_str = str(timedelta(seconds=duration_sec))[2:7]
                
                self.track_progress = f"{prog_str} / {dur_str}"
                
                # Update status
                self.current_volume = state.get("volume", 100)
                play_state = "Playing" if state.get("is_playing") else "Paused"
                self.playback_status = f"Volume: {self.current_volume}% | {play_state}"
            else:
                self.track_title = "No Track Loaded"
                self.track_artist = "Search and select a song above"
                self.track_progress = "00:00 / 00:00"
                self.playback_status = "Volume: 100% | Idle"
        except Exception:
            pass

    # --- WATCHERS ---
    def watch_track_title(self, val: str) -> None:
        try:
            self.query_one("#track-title", Label).update(val)
        except Exception:
            pass

    def watch_track_artist(self, val: str) -> None:
        try:
            self.query_one("#track-artist", Label).update(val)
        except Exception:
            pass

    def watch_track_progress(self, val: str) -> None:
        try:
            self.query_one("#progress-label", Label).update(val)
        except Exception:
            pass

    def watch_playback_status(self, val: str) -> None:
        try:
            self.query_one("#device-label", Label).update(val)
        except Exception:
            pass

    # --- EVENT HANDLERS ---
    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Trigger search when Enter is pressed."""
        if event.input.id == "search-input" and self.ytm:
            query = event.value.strip()
            if not query:
                return

            threading.Thread(target=self._search_music, args=(query,), daemon=True).start()

    def _search_music(self, query):
        max_retries = 3
        delay = 1.0
        for attempt in range(max_retries):
            try:
                # Query both official songs and videos/covers to get a rich mix of playable audio
                songs = self.ytm.search(query, filter="songs", limit=20)
                videos = self.ytm.search(query, filter="videos", limit=20)
                
                # Interleave songs and videos to show a good mix of official audio and covers
                results = []
                for i in range(max(len(songs), len(videos))):
                    if i < len(songs):
                        results.append(songs[i])
                    if i < len(videos):
                        results.append(videos[i])
                        
                # Filter to keep only items containing a videoId
                playable_results = [r for r in results if r.get("videoId")]
                self.call_from_thread(self._populate_search_results, playable_results)
                return  # Success
            except Exception as e:
                if attempt == max_retries - 1:
                    self.call_from_thread(self.notify, f"Search failed: {e}", severity="error")
                else:
                    time.sleep(delay)
                    delay *= 2

    def _populate_search_results(self, results):
        list_view = self.query_one("#tracks-list", ListView)
        list_view.clear()
        
        for r in results:
            # Format artists or fallback to uploader/channel name for covers/videos
            artists_list = r.get("artists", [])
            if artists_list:
                artists = ", ".join([a["name"] for a in artists_list if a.get("name")])
            else:
                artists = r.get("author", "Unknown Artist")
                
            duration = r.get("duration", "3:00") or "3:00"
            
            label = Label(f"🎶 {r['title']} - {artists} ({duration})")
            item = ListItem(label)
            item.item_type = "track"
            
            # Convert duration string "MM:SS" to seconds
            duration_sec = 180
            try:
                parts = duration.split(":")
                if len(parts) == 2:
                    duration_sec = int(parts[0]) * 60 + int(parts[1])
            except Exception:
                pass
                
            item.song_metadata = {
                "title": r["title"],
                "artist": artists,
                "videoId": r["videoId"],
                "duration_sec": duration_sec
            }
            list_view.append(item)

        # Reset scroll and select first item to prevent blank space
        if results:
            def reset_list():
                list_view.index = 0
                list_view.scroll_to(y=0, animate=False)
            self.call_after_refresh(reset_list)

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handles selecting list items."""
        item = event.item
        if not item:
            return

        item_type = getattr(item, "item_type", None)
        
        if item_type == "track":
            # Play the selected track!
            meta = getattr(item, "song_metadata", None)
            if meta:
                self.active_song = meta
                self.loading_song = True
                threading.Thread(target=self._play_song, args=(meta["videoId"],), daemon=True).start()
        elif item_type == "category":
            # Load browse category
            cat_type = getattr(item, "category_type", None)
            if cat_type:
                threading.Thread(target=self._load_category, args=(cat_type,), daemon=True).start()
        elif item_type == "eq":
            # Set equalizer preset
            preset_type = getattr(item, "preset_type", None)
            if preset_type:
                threading.Thread(target=self._set_eq, args=(preset_type,), daemon=True).start()

    def _play_song(self, video_id):
        try:
            self.notify(f"Loading stream: {self.active_song['title']}...", severity="information")
            success = self.playback_mgr.play_track(video_id)
            if success:
                self.notify("Playing!", severity="success")
                time.sleep(0.5)
                self.update_playback_state()
            else:
                self.notify("Failed to start playback in mpv.", severity="error")
        except Exception as e:
            self.notify(f"Playback Error: {e}", severity="error")

    def play_next_song(self):
        """Finds the next track in the ListView and starts playing it automatically."""
        if not self.active_song:
            return

        list_view = self.query_one("#tracks-list", ListView)
        items = list(list_view.query(ListItem))
        
        current_index = -1
        for i, item in enumerate(items):
            meta = getattr(item, "song_metadata", None)
            if meta and meta.get("videoId") == self.active_song.get("videoId"):
                current_index = i
                break
                
        if current_index != -1 and current_index + 1 < len(items):
            # Highlight and play the next track
            list_view.index = current_index + 1
            next_item = items[current_index + 1]
            meta = getattr(next_item, "song_metadata", None)
            if meta:
                self.active_song = meta
                self.loading_song = True
                threading.Thread(target=self._play_song, args=(meta["videoId"],), daemon=True).start()
        else:
            # End of queue
            self.active_song = None
            self.notify("End of playback queue.", severity="information")

    def _set_eq(self, preset_type):
        try:
            if self.playback_mgr.is_running():
                success = self.playback_mgr.set_eq(preset_type)
                if success:
                    self.notify(f"Equalizer: {preset_type.upper()}", severity="success")
                else:
                    self.notify("Failed to apply equalizer.", severity="error")
        except Exception as e:
            self.notify(f"Equalizer Error: {e}", severity="error")

    def _load_category(self, cat_type):
        queries = {
            "trending": "trending billboard hot 100",
            "charts": "top global music hits charts",
            "rock": "indie rock alternative hits",
            "lofi": "lofi chill hip hop study beats",
            "dance": "dance electro pop party hits"
        }
        query = queries.get(cat_type, "top hits")
        self._search_music(query)

    # --- ACTIONS (Key Bindings) ---
    def action_toggle_play(self) -> None:
        if not self.active_song:
            self.notify("No song selected. Use '/' to search and select a song first!", severity="warning")
            return
        if self.playback_mgr.is_running():
            self.playback_mgr.toggle_play()
            self.update_playback_state()

    def action_seek_forward(self) -> None:
        if not self.active_song:
            self.notify("No song selected", severity="warning")
            return
        if self.playback_mgr.is_running():
            self.playback_mgr.seek(10)
            self.notify("Skipped +10s", severity="information")

    def action_seek_backward(self) -> None:
        if not self.active_song:
            self.notify("No song selected", severity="warning")
            return
        if self.playback_mgr.is_running():
            self.playback_mgr.seek(-10)
            self.notify("Skipped -10s", severity="information")

    def action_volume_up(self) -> None:
        if self.playback_mgr.is_running():
            self.current_volume = min(100, self.current_volume + 10)
            self.playback_mgr.set_volume(self.current_volume)
            self.update_playback_state()

    def action_volume_down(self) -> None:
        if self.playback_mgr.is_running():
            self.current_volume = max(0, self.current_volume - 10)
            self.playback_mgr.set_volume(self.current_volume)
            self.update_playback_state()

    def action_focus_search(self) -> None:
        try:
            self.query_one("#search-input", Input).focus()
        except Exception:
            pass

    def on_unmount(self) -> None:
        """Stop backend processes when quitting."""
        self.playback_mgr.stop()


if __name__ == "__main__":
    app = TextubeApp()
    app.run()
