#!/usr/bin/env python3
"""
FortiVPN GUI Launcher
A simple GUI for managing openfortivpn connections with secure password storage.
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, simpledialog
import subprocess
import threading
import keyring
import os
import configparser

class VPNLauncher:
    def __init__(self, root):
        self.root = root
        self.root.title("FortiVPN Launcher")
        self.root.geometry("520x620")
        self.root.resizable(False, False)

        self.vpn_process = None
        self.is_connected = False
        self.config_path = "/etc/openfortivpn/config"
        self.helper_script = "/usr/local/bin/vpn-config-helper"
        self.keyring_service = "openfortivpn"
        self.admin_authenticated = False  # pkexec-authenticated this session
        self.current_config = {}

        self.create_widgets()
        self.load_config()
        
        # If no config exists, authenticate and show admin panel immediately
        if not self.current_config or not self.current_config.get('host'):
            self.authenticate_admin(callback=self.show_admin_panel)
        else:
            self.show_main_panel()

    def create_widgets(self):
        # Containers
        self.main_frame = ttk.Frame(self.root, padding="10")
        self.admin_frame = ttk.Frame(self.root, padding="10")

        # ===== Main Panel =====
        # Credentials frame
        creds_frame = ttk.LabelFrame(self.main_frame, text="VPN Credentials", padding="10")
        creds_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Label(creds_frame, text="Username:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        self.main_username_entry = ttk.Entry(creds_frame, width=30)
        self.main_username_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5, pady=2)
        
        ttk.Label(creds_frame, text="Password:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=2)
        self.main_password_entry = ttk.Entry(creds_frame, width=30, show="*")
        self.main_password_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=5, pady=2)
        
        creds_frame.columnconfigure(1, weight=1)

        # Buttons row
        button_frame = ttk.Frame(self.main_frame)
        button_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=5)

        self.connect_btn = ttk.Button(button_frame, text="Connect", command=self.connect_vpn, width=15)
        self.connect_btn.grid(row=0, column=0, padx=5, pady=5)

        self.disconnect_btn = ttk.Button(button_frame, text="Disconnect", command=self.disconnect_vpn, width=15, state=tk.DISABLED)
        self.disconnect_btn.grid(row=0, column=1, padx=5, pady=5)

        self.admin_btn = ttk.Button(button_frame, text="Settings…", command=self.toggle_admin_panel, width=15)
        self.admin_btn.grid(row=0, column=2, padx=5, pady=5)

        # Status frame
        status_frame = ttk.LabelFrame(self.main_frame, text="Status", padding="10")
        status_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=5)

        self.status_label = ttk.Label(status_frame, text="Disconnected", foreground="red")
        self.status_label.grid(row=0, column=0, sticky=tk.W)

        # Log output
        log_frame = ttk.LabelFrame(self.main_frame, text="Connection Log", padding="10")
        log_frame.grid(row=3, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)

        self.log_text = scrolledtext.ScrolledText(log_frame, height=20, width=60, state=tk.DISABLED)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Grid weights for main
        self.main_frame.columnconfigure(0, weight=1)
        self.main_frame.rowconfigure(3, weight=1)

        # ===== Admin Panel =====
        header = ttk.Label(self.admin_frame, text="Admin Settings (root unlock required)", font=("TkDefaultFont", 10, "bold"))
        header.grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=(0, 8))

        ttk.Label(self.admin_frame, text="Gateway").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.gateway_entry = ttk.Entry(self.admin_frame, width=40)
        self.gateway_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=2)

        ttk.Label(self.admin_frame, text="Port").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.port_entry = ttk.Entry(self.admin_frame, width=40)
        self.port_entry.grid(row=2, column=1, sticky=(tk.W, tk.E), pady=2)

        ttk.Label(self.admin_frame, text="Username").grid(row=3, column=0, sticky=tk.W, pady=2)
        self.username_entry = ttk.Entry(self.admin_frame, width=40)
        self.username_entry.grid(row=3, column=1, sticky=(tk.W, tk.E), pady=2)

        ttk.Label(self.admin_frame, text="Trusted Cert").grid(row=4, column=0, sticky=tk.W, pady=2)
        self.cert_entry = ttk.Entry(self.admin_frame, width=40)
        self.cert_entry.grid(row=4, column=1, sticky=(tk.W, tk.E), pady=2)

        # Separator
        ttk.Separator(self.admin_frame).grid(row=5, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=8)

        # Password update section
        ttk.Label(self.admin_frame, text="Update VPN Password (requires current)").grid(row=6, column=0, columnspan=2, sticky=tk.W)

        ttk.Label(self.admin_frame, text="Current Password").grid(row=7, column=0, sticky=tk.W, pady=2)
        self.current_pwd_entry = ttk.Entry(self.admin_frame, width=40, show='*')
        self.current_pwd_entry.grid(row=7, column=1, sticky=(tk.W, tk.E), pady=2)

        ttk.Label(self.admin_frame, text="New Password").grid(row=8, column=0, sticky=tk.W, pady=2)
        self.new_pwd_entry = ttk.Entry(self.admin_frame, width=40, show='*')
        self.new_pwd_entry.grid(row=8, column=1, sticky=(tk.W, tk.E), pady=2)

        ttk.Label(self.admin_frame, text="Confirm New Password").grid(row=9, column=0, sticky=tk.W, pady=2)
        self.confirm_pwd_entry = ttk.Entry(self.admin_frame, width=40, show='*')
        self.confirm_pwd_entry.grid(row=9, column=1, sticky=(tk.W, tk.E), pady=2)

        # Admin buttons
        admin_btns = ttk.Frame(self.admin_frame)
        admin_btns.grid(row=10, column=0, columnspan=2, pady=10)

        self.save_config_btn = ttk.Button(admin_btns, text="Save Config", command=self.save_config, width=15)
        self.save_config_btn.grid(row=0, column=0, padx=5)

        self.save_pwd_btn = ttk.Button(admin_btns, text="Save Password", command=self.save_password, width=15)
        self.save_pwd_btn.grid(row=0, column=1, padx=5)

        self.back_btn = ttk.Button(admin_btns, text="Back", command=self.show_main_panel, width=15)
        self.back_btn.grid(row=0, column=2, padx=5)

        # Grid weights for admin
        self.admin_frame.columnconfigure(1, weight=1)

        # Root grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

    # ---- Panel toggling and auth ----
    def show_main_panel(self):
        # Auto-populate username and password from config/keyring
        username = self.current_config.get('username', '')
        
        self.main_username_entry.delete(0, tk.END)
        self.main_username_entry.insert(0, username)
        
        if username:
            stored_pwd = keyring.get_password(self.keyring_service, username)
            if stored_pwd:
                self.main_password_entry.delete(0, tk.END)
                self.main_password_entry.insert(0, stored_pwd)
        
        self.admin_frame.grid_forget()
        self.main_frame.grid(row=0, column=0, sticky=(tk.N, tk.S, tk.E, tk.W))

    def show_admin_panel(self):
        # Load config with privileges once when entering admin panel
        if self.admin_authenticated:
            self.load_config_with_privileges()

        # Populate fields from current_config
        self.gateway_entry.delete(0, tk.END)
        self.port_entry.delete(0, tk.END)
        self.username_entry.delete(0, tk.END)
        self.cert_entry.delete(0, tk.END)

        self.gateway_entry.insert(0, self.current_config.get('host', ''))
        self.port_entry.insert(0, self.current_config.get('port', '443'))
        self.username_entry.insert(0, self.current_config.get('username', ''))
        self.cert_entry.insert(0, self.current_config.get('trusted-cert', ''))

        # Clear password fields
        for e in (self.current_pwd_entry, self.new_pwd_entry, self.confirm_pwd_entry):
            e.delete(0, tk.END)

        self.main_frame.grid_forget()
        self.admin_frame.grid(row=0, column=0, sticky=(tk.N, tk.S, tk.E, tk.W))

    def toggle_admin_panel(self):
        if not self.admin_authenticated:
            self.authenticate_admin(callback=self.show_admin_panel)
        else:
            self.show_admin_panel()

    def authenticate_admin(self, callback=None):
        # Authenticate and load config in one shot to avoid multiple prompts
        def worker():
            try:
                # Use helper script to read config with single pkexec prompt
                proc = subprocess.run(
                    ['pkexec', self.helper_script, 'read'],
                    capture_output=True,
                    text=True
                )
                if proc.returncode == 0:
                    self.admin_authenticated = True
                    # Parse the config that was just read
                    if proc.stdout:
                        self.current_config = self._parse_config_text(proc.stdout)
                    if callback:
                        self.root.after(0, callback)
                else:
                    self.root.after(0, lambda: messagebox.showerror("Authentication failed", "Admin unlock was not granted."))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error", f"Admin unlock failed: {e}"))
        threading.Thread(target=worker, daemon=True).start()

    # ---- Config I/O ----
    def _parse_config_text(self, text: str):
        cfg = {}
        for raw in text.splitlines():
            line = raw.strip()
            if not line or line.startswith('#'):
                continue
            if '=' in line:
                key, value = line.split('=', 1)
                cfg[key.strip()] = value.strip()
        return cfg

    def load_config(self):
        # Best-effort read without privileges
        try:
            self.current_config = {}
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r') as f:
                    self.current_config = self._parse_config_text(f.read())
        except Exception as e:
            self.log_message(f"Info: could not read {self.config_path} without privileges: {e}")

    def load_config_with_privileges(self):
        # Use helper script to read config (should already be loaded during auth)
        try:
            proc = subprocess.run(
                ['pkexec', self.helper_script, 'read'],
                capture_output=True,
                text=True
            )
            if proc.returncode == 0:
                self.current_config = self._parse_config_text(proc.stdout)
            else:
                messagebox.showerror("Error", f"Failed to read config with privileges: {proc.stderr}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to read config with privileges: {e}")

    def save_config(self):
        if not self.admin_authenticated:
            messagebox.showerror("Locked", "Unlock Admin to save configuration.")
            return

        gateway = self.gateway_entry.get().strip()
        port = self.port_entry.get().strip() or '443'
        username = self.username_entry.get().strip()
        cert = self.cert_entry.get().strip()

        if not gateway or not username:
            messagebox.showerror("Error", "Gateway and Username are required!")
            return

        config_lines = [
            "# OpenFortiVPN Configuration",
            f"host = {gateway}",
            f"port = {port}",
            f"username = {username}",
        ]
        if cert:
            config_lines.append(f"trusted-cert = {cert}")
        config_content = "\n".join(config_lines) + "\n"

        try:
            # Use helper script to write config
            process = subprocess.Popen(
                ['pkexec', self.helper_script, 'write'],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            _, stderr = process.communicate(input=config_content)
            if process.returncode == 0:
                self.current_config.update({'host': gateway, 'port': port, 'username': username})
                if cert:
                    self.current_config['trusted-cert'] = cert
                else:
                    self.current_config.pop('trusted-cert', None)
                messagebox.showinfo("Success", "Configuration saved.")
            else:
                messagebox.showerror("Error", f"Failed to save config: {stderr}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save config: {str(e)}")

    def save_password(self):
        if not self.admin_authenticated:
            messagebox.showerror("Locked", "Unlock Admin to update password.")
            return
        username = self.username_entry.get().strip() or self.current_config.get('username', '')
        if not username:
            messagebox.showerror("Error", "Username is required to update password.")
            return

        current = self.current_pwd_entry.get()
        new = self.new_pwd_entry.get()
        confirm = self.confirm_pwd_entry.get()

        if not new:
            messagebox.showerror("Error", "New password cannot be empty.")
            return
        if new != confirm:
            messagebox.showerror("Error", "New password and confirmation do not match.")
            return

        stored = keyring.get_password(self.keyring_service, username)
        if stored is not None and current != stored:
            messagebox.showerror("Error", "Current password is incorrect.")
            return

        try:
            keyring.set_password(self.keyring_service, username, new)
            messagebox.showinfo("Success", "Password updated in keyring.")
            # Clear entries
            for e in (self.current_pwd_entry, self.new_pwd_entry, self.confirm_pwd_entry):
                e.delete(0, tk.END)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save password: {e}")

    # ---- Connection ----
    def log_message(self, message):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def connect_vpn(self):
        # Get credentials from main panel
        username = self.main_username_entry.get().strip()
        password = self.main_password_entry.get()
        
        if not username:
            messagebox.showerror("Username Required", "Please enter your VPN username.")
            return
        
        if not password:
            messagebox.showerror("Password Required", "Please enter your VPN password.")
            return
        
        # Check if gateway is configured
        if not self.current_config.get('host'):
            messagebox.showerror("Not configured", "Please configure gateway in Settings.")
            return

        self.log_message("Connecting to VPN…")
        self.connect_btn.config(state=tk.DISABLED)
        self.status_label.config(text="Connecting…", foreground="orange")

        thread = threading.Thread(target=self._connect_vpn_thread, args=(password,))
        thread.daemon = True
        thread.start()

    def _connect_vpn_thread(self, password):
        try:
            # Run openfortivpn with sudo (requires sudo config or will prompt in terminal)
            # Using sudo instead of pkexec since we don't want GUI prompt here
            self.vpn_process = subprocess.Popen(
                ['sudo', 'openfortivpn'],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1
            )
            # Send password to openfortivpn when it prompts
            try:
                self.vpn_process.stdin.write(password + "\n")
                self.vpn_process.stdin.flush()
            except Exception:
                pass

            self.is_connected = True
            self.root.after(0, self._update_connected_state)

            for line in self.vpn_process.stdout:
                self.root.after(0, self.log_message, line.rstrip())
        except Exception as e:
            self.root.after(0, self.log_message, f"Error: {str(e)}")
            self.root.after(0, self._update_disconnected_state)
        # Ensure state reset when process exits
        self.root.after(0, self._update_disconnected_state)

    def disconnect_vpn(self):
        if self.vpn_process:
            try:
                # Kill the entire process group to ensure sudo openfortivpn is terminated
                # First try graceful termination
                subprocess.run(['sudo', 'pkill', '-TERM', 'openfortivpn'], timeout=2)
                self.vpn_process.terminate()
                self.vpn_process.wait(timeout=3)
            except (subprocess.TimeoutExpired, Exception):
                # Force kill if graceful termination fails
                try:
                    subprocess.run(['sudo', 'pkill', '-KILL', 'openfortivpn'], timeout=2)
                    self.vpn_process.kill()
                except Exception:
                    pass
            self.vpn_process = None
        self.is_connected = False
        self.log_message("Disconnected from VPN")
        self._update_disconnected_state()

    def _update_connected_state(self):
        self.status_label.config(text="Connected", foreground="green")
        self.connect_btn.config(state=tk.DISABLED)
        self.disconnect_btn.config(state=tk.NORMAL)

    def _update_disconnected_state(self):
        self.status_label.config(text="Disconnected", foreground="red")
        self.connect_btn.config(state=tk.NORMAL)
        self.disconnect_btn.config(state=tk.DISABLED)


def main():
    root = tk.Tk()
    app = VPNLauncher(root)
    root.mainloop()

if __name__ == "__main__":
    main()
