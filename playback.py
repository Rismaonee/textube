import subprocess
import os
import socket
import json
import time
import signal
import shutil

SOCKET_PATH = "/tmp/mpv-socket"

class PlaybackManager:
    def __init__(self):
        self.process = None

    def start(self):
        """Starts the mpv daemon process in idle mode with IPC enabled."""
        if self.is_running():
            return True

        # Clean up any stale sockets
        if os.path.exists(SOCKET_PATH):
            try:
                os.remove(SOCKET_PATH)
            except Exception:
                pass

        # Find mpv executable
        mpv_path = shutil.which("mpv")
        if not mpv_path:
            # Fallback brew paths
            for p in ["/opt/homebrew/bin/mpv", "/usr/local/bin/mpv"]:
                if os.path.exists(p):
                    mpv_path = p
                    break
            
            if not mpv_path:
                raise FileNotFoundError("mpv executable not found. Make sure it is installed via brew.")

        # Construct arguments
        args = [
            mpv_path,
            "--no-video",
            "--idle",
            f"--input-ipc-server={SOCKET_PATH}",
            "--msg-level=all=no", # Quieten mpv output logs
        ]

        try:
            # Start process in background
            self.process = subprocess.Popen(
                args,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            # Give it a second to initialize and open the socket
            time.sleep(1.5)
            
            if self.process.poll() is not None:
                return False
                
            return True
        except Exception as e:
            raise e

    def stop(self):
        """Kills the mpv background process and cleans up socket."""
        if not self.process:
            return

        try:
            self.process.terminate()
            self.process.wait(timeout=2)
        except Exception:
            try:
                self.process.kill()
            except Exception:
                pass
        finally:
            self.process = None
            if os.path.exists(SOCKET_PATH):
                try:
                    os.remove(SOCKET_PATH)
                except Exception:
                    pass

    def is_running(self):
        """Checks if mpv process is active."""
        if self.process:
            return self.process.poll() is None
        return False

    def _send_ipc(self, command):
        """Sends a JSON IPC command to the mpv socket and returns the result."""
        if not os.path.exists(SOCKET_PATH):
            return {"error": "Socket not found"}

        client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            client.connect(SOCKET_PATH)
            payload = json.dumps({"command": command}) + "\n"
            client.sendall(payload.encode("utf-8"))
            
            # Read response
            buffer = b""
            while True:
                chunk = client.recv(4096)
                if not chunk:
                    break
                buffer += chunk
                if b"\n" in chunk:
                    break
            
            response = json.loads(buffer.decode("utf-8"))
            return response
        except Exception as e:
            return {"error": str(e)}
        finally:
            client.close()

    def play_track(self, video_id):
        """Loads a YouTube track using its videoId."""
        url = f"https://www.youtube.com/watch?v={video_id}"
        # loadfile is the mpv command to open a URL/file
        res = self._send_ipc(["loadfile", url])
        return res.get("error") == "success"

    def toggle_play(self):
        """Toggles play/pause state."""
        res = self._send_ipc(["cycle", "pause"])
        return res.get("error") == "success"

    def set_volume(self, volume):
        """Sets volume (0-100)."""
        res = self._send_ipc(["set_property", "volume", min(100, max(0, volume))])
        return res.get("error") == "success"

    def seek(self, seconds, relative=True):
        """Seeks forward or backward."""
        mode = "relative" if relative else "absolute"
        res = self._send_ipc(["seek", seconds, mode])
        return res.get("error") == "success"

    def set_eq(self, preset):
        """Sets the audio equalizer preset filter in mpv."""
        presets = {
            "flat": "",
            "balanced": "equalizer=f=60:width_type=h:w=100:g=5,equalizer=f=250:width_type=h:w=150:g=-2,equalizer=f=1500:width_type=h:w=500:g=3,equalizer=f=4000:width_type=h:w=1000:g=5,equalizer=f=10000:width_type=h:w=3000:g=3",
            "bass": "equalizer=f=60:width_type=h:w=200:g=10,equalizer=f=150:width_type=h:w=200:g=6",
            "vocals": "equalizer=f=1000:width_type=h:w=500:g=4,equalizer=f=3000:width_type=h:w=1000:g=6,equalizer=f=8000:width_type=h:w=2000:g=4",
            "lofi": "equalizer=f=100:width_type=h:w=150:g=4,equalizer=f=8000:width_type=h:w=2000:g=-10,equalizer=f=12000:width_type=h:w=3000:g=-15",
        }
        filter_str = presets.get(preset, "")
        # Set the audio filter (af) property in mpv
        res = self._send_ipc(["set_property", "af", filter_str])
        return res.get("error") == "success"

    def _send_ipc_multi(self, commands):
        """Sends multiple JSON IPC commands in a single connection and returns results."""
        if not os.path.exists(SOCKET_PATH):
            return [{"error": "Socket not found"} for _ in commands]

        client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            client.connect(SOCKET_PATH)
            payload = ""
            for cmd in commands:
                payload += json.dumps({"command": cmd}) + "\n"
            client.sendall(payload.encode("utf-8"))
            
            # Read responses
            responses = []
            buffer = ""
            while len(responses) < len(commands):
                chunk = client.recv(4096).decode("utf-8")
                if not chunk:
                    break
                buffer += chunk
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    if line.strip():
                        responses.append(json.loads(line))
            return responses
        except Exception as e:
            return [{"error": str(e)} for _ in commands]
        finally:
            client.close()

    def get_playback_state(self):
        """Fetches current playback status (time-pos, duration, pause state, volume, idle-active)."""
        info = {
            "title": "No Track Loaded",
            "progress_sec": 0,
            "duration_sec": 0,
            "is_playing": False,
            "volume": 100,
            "is_idle": True
        }

        if not self.is_running():
            return info

        try:
            # Query properties in a single roundtrip
            cmds = [
                ["get_property", "idle-active"],
                ["get_property", "pause"],
                ["get_property", "time-pos"],
                ["get_property", "duration"],
                ["get_property", "volume"]
            ]
            res = self._send_ipc_multi(cmds)
            
            if len(res) == len(cmds):
                idle_res, pause_res, time_res, dur_res, vol_res = res
                
                # Check idle state
                is_idle = idle_res.get("data", True) if "data" in idle_res else True
                info["is_idle"] = is_idle
                
                # Check pause state
                is_paused = pause_res.get("data", False) if "data" in pause_res else False
                
                # We are playing if we are not idle and not paused
                info["is_playing"] = (not is_idle) and (not is_paused)
                
                # Progress
                if "data" in time_res and time_res["data"] is not None:
                    info["progress_sec"] = int(time_res["data"])
                    info["title"] = "Streaming Audio"
                    
                # Duration
                if "data" in dur_res and dur_res["data"] is not None:
                    info["duration_sec"] = int(dur_res["data"])
                    
                # Volume
                if "data" in vol_res and vol_res["data"] is not None:
                    info["volume"] = int(vol_res["data"])
        except Exception:
            pass

        return info
