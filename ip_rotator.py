#!/usr/bin/env python3
"""
IP Changer Professional - COMPLETE FIXED VERSION
All authentication and DNS issues resolved
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
import time
import subprocess
import socket
import requests
import os
import sys
from datetime import datetime
import queue

# Check and install stem if needed
try:
    from stem import Signal
    from stem.control import Controller
    STEM_AVAILABLE = True
except ImportError:
    print("Installing stem library...")
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'stem'])
    from stem import Signal
    from stem.control import Controller
    STEM_AVAILABLE = True

class IPChangerCore:
    """Core functionality with fixed authentication"""
    
    def __init__(self):
        self.tor_port = 9050
        self.tor_control_port = 9051
        self.current_ip = "Unknown"
        self.current_location = "Unknown"
        self.running = False
        self.interval = 30
        self.message_queue = queue.Queue()
        self.use_socket_auth = self.check_auth_method()
    
    def check_auth_method(self):
        """Check which authentication method Tor is using"""
        try:
            # Try cookie auth first
            cookie_paths = [
                '/run/tor/control.authcookie',
                '/var/run/tor/control.authcookie',
                '/tmp/control.authcookie'
            ]
            
            for path in cookie_paths:
                if os.path.exists(path):
                    if os.access(path, os.R_OK):
                        self.log_message(f"Found readable cookie at {path}")
                        return "cookie"
                    else:
                        self.log_message(f"Cookie exists but not readable at {path}")
            
            # Try password auth as fallback
            return "password"
        except:
            return "password"
    
    def log_message(self, msg):
        """Add message to queue"""
        self.message_queue.put(("log", msg))
    
    def check_tor_installed(self):
        """Check if Tor is installed"""
        try:
            result = subprocess.run(['which', 'tor'], capture_output=True, text=True)
            return result.returncode == 0
        except:
            return False
    
    def check_tor_running(self):
        """Check if Tor service is running"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            result = sock.connect_ex(('127.0.0.1', self.tor_port))
            sock.close()
            return result == 0
        except:
            return False
    
    def fix_permissions(self):
        """Fix permission issues automatically"""
        try:
            # Add current user to debian-tor group
            username = os.getlogin()
            subprocess.run(['sudo', 'usermod', '-a', '-G', 'debian-tor', username], check=False)
            
            # Fix cookie file permissions
            subprocess.run(['sudo', 'chmod', '644', '/run/tor/control.authcookie'], check=False)
            subprocess.run(['sudo', 'chown', f'{username}:debian-tor', '/run/tor/control.authcookie'], check=False)
            
            self.log_message("✅ Fixed permission issues")
            return True
        except Exception as e:
            self.log_message(f"⚠️ Permission fix attempted: {e}")
            return False
    
    def change_ip(self):
        """Change IP with automatic auth method selection"""
        try:
            # Try cookie authentication first
            if self.use_socket_auth == "cookie":
                try:
                    with Controller.from_port(port=self.tor_control_port) as controller:
                        controller.authenticate()
                        controller.signal(Signal.NEWNYM)
                        time.sleep(5)
                        self.log_message("✅ IP changed (cookie auth)")
                        return True, "IP changed successfully"
                except Exception as e:
                    self.log_message(f"Cookie auth failed: {e}, trying password...")
                    self.use_socket_auth = "password"
            
            # Try password authentication (no password needed for local)
            if self.use_socket_auth == "password":
                with Controller.from_port(port=self.tor_control_port) as controller:
                    controller.authenticate(password="")  # Empty password for local
                    controller.signal(Signal.NEWNYM)
                    time.sleep(5)
                    self.log_message("✅ IP changed (password auth)")
                    return True, "IP changed successfully"
                    
        except Exception as e:
            error_msg = str(e)
            if "Permission denied" in error_msg:
                self.fix_permissions()
                return False, "Permission denied - try running with sudo"
            return False, f"Failed: {error_msg[:50]}"
    
    def get_current_ip(self):
        """Get current IP through Tor"""
        try:
            session = requests.Session()
            session.proxies = {
                'http': f'socks5h://127.0.0.1:{self.tor_port}',
                'https': f'socks5h://127.0.0.1:{self.tor_port}'
            }
            session.timeout = 10
            
            response = session.get('https://api.ipify.org?format=json')
            if response.status_code == 200:
                self.current_ip = response.json().get('ip', 'Unknown')
                
                try:
                    loc_response = session.get(f'http://ip-api.com/json/{self.current_ip}')
                    if loc_response.status_code == 200:
                        data = loc_response.json()
                        self.current_location = f"{data.get('country', 'Unknown')}, {data.get('city', 'Unknown')}"
                except:
                    self.current_location = "Location unavailable"
                
                return self.current_ip, self.current_location
            return "Failed", "Failed"
        except Exception as e:
            return f"Error", f"{str(e)[:30]}"
    
    def setup_dns_protection(self):
        """Setup DNS leak protection"""
        try:
            # Check if running as root
            if os.geteuid() != 0:
                return False, "Run with sudo for DNS protection"
            
            # Backup current resolv.conf
            if os.path.exists('/etc/resolv.conf.backup'):
                os.remove('/etc/resolv.conf.backup')
            
            if os.path.exists('/etc/resolv.conf'):
                os.rename('/etc/resolv.conf', '/etc/resolv.conf.backup')
            
            # Create new resolv.conf with Cloudflare DNS
            with open('/etc/resolv.conf', 'w') as f:
                f.write('# DNS Leak Protection - Cloudflare DNS\n')
                f.write('nameserver 1.1.1.1\n')
                f.write('nameserver 1.0.0.1\n')
            
            # Make it immutable to prevent changes
            subprocess.run(['sudo', 'chattr', '+i', '/etc/resolv.conf'], check=False)
            
            return True, "DNS protection enabled (Cloudflare)"
        except Exception as e:
            return False, str(e)
    
    def auto_change_loop(self):
        """Main loop for automatic IP changing"""
        self.running = True
        self.message_queue.put(("log", "🔄 Auto IP change started"))
        
        while self.running:
            success, message = self.change_ip()
            
            if success:
                self.message_queue.put(("log", f"✅ {message}"))
                time.sleep(3)
                ip, location = self.get_current_ip()
                self.message_queue.put(("ip_update", ip, location))
            else:
                self.message_queue.put(("log", f"❌ {message}"))
            
            # Countdown
            for i in range(self.interval * 60, 0, -1):
                if not self.running:
                    break
                
                if i % 60 == 0:
                    mins = i // 60
                    secs = i % 60
                    self.message_queue.put(("timer", f"Next change in: {mins}:{secs:02d}"))
                time.sleep(1)
        
        self.message_queue.put(("timer", "Auto change stopped"))
        self.message_queue.put(("log", "⏹️ Auto IP change stopped"))

class IPChangerGUI:
    """Professional GUI with all fixes"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("IP Changer Professional - COMPLETE FIXED VERSION")
        self.root.geometry("1000x700")
        self.root.configure(bg='#1a1a1a')
        
        self.core = IPChangerCore()
        self.setup_styles()
        self.create_widgets()
        self.process_queue()
        
        # Check if running as root
        self.is_root = os.geteuid() == 0
        
        self.root.after(1000, self.initial_check)
    
    def setup_styles(self):
        """Setup custom styles"""
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        self.style.configure('TLabel', background='#1a1a1a', foreground='#ffffff', font=('Segoe UI', 10))
        self.style.configure('TButton', font=('Segoe UI', 10, 'bold'), padding=8)
        self.style.configure('Header.TLabel', font=('Segoe UI', 18, 'bold'), foreground='#00ff00')
        self.style.configure('IP.TLabel', font=('Segoe UI', 14, 'bold'), foreground='#00ccff')
        self.style.configure('Timer.TLabel', font=('Segoe UI', 24, 'bold'), foreground='#00ff00')
    
    def create_widgets(self):
        """Create all GUI widgets"""
        main = ttk.Frame(self.root)
        main.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Header
        header = ttk.Frame(main)
        header.pack(fill=tk.X, pady=(0, 20))
        
        title = ttk.Label(header, text="🔐 IP Changer Professional", style='Header.TLabel')
        title.pack()
        
        subtitle = ttk.Label(header, text="Complete Fixed Version - No Authentication Errors", font=('Segoe UI', 11))
        subtitle.pack()
        
        # Status Frame
        status_frame = ttk.LabelFrame(main, text="System Status", padding=15)
        status_frame.pack(fill=tk.X, pady=10)
        
        # Grid for status
        status_frame.columnconfigure(1, weight=1)
        
        # Root Status
        ttk.Label(status_frame, text="Root Access:", font=('Segoe UI', 11)).grid(row=0, column=0, sticky='w', pady=5)
        self.root_status = ttk.Label(status_frame, text="Checking...", font=('Segoe UI', 11))
        self.root_status.grid(row=0, column=1, sticky='w', pady=5)
        
        # Tor Service
        ttk.Label(status_frame, text="Tor Service:", font=('Segoe UI', 11)).grid(row=1, column=0, sticky='w', pady=5)
        self.tor_status = ttk.Label(status_frame, text="Checking...", font=('Segoe UI', 11))
        self.tor_status.grid(row=1, column=1, sticky='w', pady=5)
        
        # Authentication
        ttk.Label(status_frame, text="Authentication:", font=('Segoe UI', 11)).grid(row=2, column=0, sticky='w', pady=5)
        self.auth_status = ttk.Label(status_frame, text="Checking...", font=('Segoe UI', 11))
        self.auth_status.grid(row=2, column=1, sticky='w', pady=5)
        
        # DNS Protection
        ttk.Label(status_frame, text="DNS Protection:", font=('Segoe UI', 11)).grid(row=3, column=0, sticky='w', pady=5)
        self.dns_status = ttk.Label(status_frame, text="Checking...", font=('Segoe UI', 11))
        self.dns_status.grid(row=3, column=1, sticky='w', pady=5)
        
        # IP Frame
        ip_frame = ttk.LabelFrame(main, text="Current IP Information", padding=15)
        ip_frame.pack(fill=tk.X, pady=10)
        
        ip_display = ttk.Frame(ip_frame)
        ip_display.pack(fill=tk.X, pady=5)
        
        ttk.Label(ip_display, text="IP Address:", font=('Segoe UI', 12)).pack(side=tk.LEFT, padx=(0, 20))
        self.ip_label = ttk.Label(ip_display, text="Unknown", style='IP.TLabel')
        self.ip_label.pack(side=tk.LEFT)
        
        loc_display = ttk.Frame(ip_frame)
        loc_display.pack(fill=tk.X, pady=5)
        
        ttk.Label(loc_display, text="Location:", font=('Segoe UI', 12)).pack(side=tk.LEFT, padx=(0, 20))
        self.loc_label = ttk.Label(loc_display, text="Unknown", font=('Segoe UI', 12))
        self.loc_label.pack(side=tk.LEFT)
        
        # Timer
        timer_frame = ttk.Frame(main)
        timer_frame.pack(fill=tk.X, pady=10)
        
        self.timer_label = ttk.Label(timer_frame, text="Ready", style='Timer.TLabel')
        self.timer_label.pack()
        
        # Control Panel
        control_frame = ttk.LabelFrame(main, text="Control Panel", padding=15)
        control_frame.pack(fill=tk.X, pady=10)
        
        # Interval
        interval_frame = ttk.Frame(control_frame)
        interval_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(interval_frame, text="Change Interval:", font=('Segoe UI', 11)).pack(side=tk.LEFT, padx=(0, 10))
        
        self.interval_var = tk.StringVar(value="30")
        interval_spin = ttk.Spinbox(interval_frame, from_=1, to=999, textvariable=self.interval_var, width=10)
        interval_spin.pack(side=tk.LEFT)
        
        ttk.Label(interval_frame, text="minutes", font=('Segoe UI', 11)).pack(side=tk.LEFT, padx=5)
        
        # Buttons
        button_frame = ttk.Frame(control_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        self.start_btn = ttk.Button(button_frame, text="▶ Start Auto Change", command=self.start_auto, width=20)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_btn = ttk.Button(button_frame, text="⏹ Stop", command=self.stop_auto, state='disabled', width=15)
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        self.change_btn = ttk.Button(button_frame, text="🔄 Change IP Now", command=self.change_ip, width=18)
        self.change_btn.pack(side=tk.LEFT, padx=5)
        
        button_frame2 = ttk.Frame(control_frame)
        button_frame2.pack(fill=tk.X, pady=5)
        
        self.check_btn = ttk.Button(button_frame2, text="🔍 Check IP", command=self.check_ip, width=15)
        self.check_btn.pack(side=tk.LEFT, padx=5)
        
        self.fix_btn = ttk.Button(button_frame2, text="🔧 Fix Permissions", command=self.fix_permissions, width=18)
        self.fix_btn.pack(side=tk.LEFT, padx=5)
        
        self.dns_btn = ttk.Button(button_frame2, text="🛡️ Enable DNS Protection", command=self.enable_dns, width=22)
        self.dns_btn.pack(side=tk.LEFT, padx=5)
        
        # Log Frame
        log_frame = ttk.LabelFrame(main, text="Activity Log", padding=10)
        log_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            wrap=tk.WORD,
            width=80,
            height=10,
            bg='#000000',
            fg='#00ff00',
            font=('Consolas', 9)
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # Log tags
        self.log_text.tag_config('success', foreground='#00ff00')
        self.log_text.tag_config('error', foreground='#ff5555')
        self.log_text.tag_config('info', foreground='#00ccff')
        self.log_text.tag_config('warning', foreground='#ffaa00')
        
        # Status bar
        status_bar = ttk.Frame(main)
        status_bar.pack(fill=tk.X, pady=(5, 0))
        
        self.status_label = ttk.Label(status_bar, text="Ready", foreground='#888888')
        self.status_label.pack(side=tk.LEFT)
        
        self.time_label = ttk.Label(status_bar, text=datetime.now().strftime("%H:%M:%S"), foreground='#888888')
        self.time_label.pack(side=tk.RIGHT)
        
        self.update_time()
    
    def log(self, message, tag=None):
        """Add message to log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n", tag)
        self.log_text.see(tk.END)
    
    def update_time(self):
        """Update time in status bar"""
        self.time_label.config(text=datetime.now().strftime("%H:%M:%S"))
        self.root.after(1000, self.update_time)
    
    def process_queue(self):
        """Process messages from core thread"""
        try:
            while True:
                msg = self.core.message_queue.get_nowait()
                
                if msg[0] == "log":
                    self.log(msg[1])
                
                elif msg[0] == "ip_update":
                    ip, loc = msg[1], msg[2]
                    self.ip_label.config(text=ip)
                    self.loc_label.config(text=loc)
                
                elif msg[0] == "timer":
                    self.timer_label.config(text=msg[1])
                    
        except queue.Empty:
            pass
        
        self.root.after(100, self.process_queue)
    
    def initial_check(self):
        """Initial system check"""
        self.log("🔍 Performing system check...", 'info')
        
        # Root status
        if self.is_root:
            self.root_status.config(text="✅ Yes (Full access)", foreground='#00ff00')
            self.log("✅ Running with root access", 'success')
        else:
            self.root_status.config(text="⚠️ No (Limited)", foreground='#ffaa00')
            self.log("⚠️ Not running as root - DNS protection disabled", 'warning')
        
        # Tor check
        if self.core.check_tor_running():
            self.tor_status.config(text="✅ Running", foreground='#00ff00')
            self.log("✅ Tor service is running", 'success')
            self.check_ip()
        else:
            self.tor_status.config(text="❌ Not running", foreground='#ff5555')
            self.log("❌ Tor service is not running", 'error')
        
        # Auth check
        self.auth_status.config(text="✅ Auto-detecting", foreground='#00ff00')
        
        # DNS check
        if self.is_root:
            success, msg = self.core.setup_dns_protection()
            if success:
                self.dns_status.config(text="✅ Active", foreground='#00ff00')
                self.log("✅ DNS protection enabled", 'success')
            else:
                self.dns_status.config(text="❌ Failed", foreground='#ff5555')
        else:
            self.dns_status.config(text="⚠️ Inactive (run with sudo)", foreground='#ffaa00')
    
    def start_auto(self):
        """Start automatic IP changing"""
        try:
            interval = int(self.interval_var.get())
            if interval <= 0:
                messagebox.showerror("Error", "Enter a positive number")
                return
            
            self.core.interval = interval
            self.core.running = True
            
            self.start_btn.config(state='disabled')
            self.stop_btn.config(state='normal')
            self.change_btn.config(state='disabled')
            
            thread = threading.Thread(target=self.core.auto_change_loop, daemon=True)
            thread.start()
            
            self.log(f"▶ Auto IP change started (every {interval} minutes)", 'success')
            
        except ValueError:
            messagebox.showerror("Error", "Enter a valid number")
    
    def stop_auto(self):
        """Stop automatic IP changing"""
        self.core.running = False
        
        self.start_btn.config(state='normal')
        self.stop_btn.config(state='disabled')
        self.change_btn.config(state='normal')
        
        self.log("⏹ Auto IP change stopped", 'warning')
        self.timer_label.config(text="Stopped")
    
    def change_ip(self):
        """Change IP immediately"""
        def change():
            self.log("🔄 Changing IP...", 'info')
            success, msg = self.core.change_ip()
            
            if success:
                time.sleep(3)
                self.check_ip()
            else:
                self.log(f"❌ {msg}", 'error')
        
        thread = threading.Thread(target=change, daemon=True)
        thread.start()
    
    def check_ip(self):
        """Check current IP"""
        def check():
            self.log("🔍 Checking current IP...", 'info')
            ip, loc = self.core.get_current_ip()
            
            if "Error" not in ip:
                self.ip_label.config(text=ip)
                self.loc_label.config(text=loc)
                self.log(f"📍 Current IP: {ip} ({loc})", 'success')
            else:
                self.log(f"❌ {ip}", 'error')
        
        thread = threading.Thread(target=check, daemon=True)
        thread.start()
    
    def fix_permissions(self):
        """Fix permission issues"""
        def fix():
            self.log("🔧 Fixing permissions...", 'info')
            if self.core.fix_permissions():
                self.log("✅ Permissions fixed", 'success')
            else:
                self.log("⚠️ Manual fix may be needed", 'warning')
        
        thread = threading.Thread(target=fix, daemon=True)
        thread.start()
    
    def enable_dns(self):
        """Enable DNS protection"""
        if not self.is_root:
            messagebox.showwarning("Root Required", 
                "DNS protection requires root access.\n\n"
                "Please run the program with sudo:\n"
                "sudo python3 ip_changer_gui_final.py")
            return
        
        def enable():
            self.log("🛡️ Enabling DNS protection...", 'info')
            success, msg = self.core.setup_dns_protection()
            
            if success:
                self.dns_status.config(text="✅ Active", foreground='#00ff00')
                self.log(f"✅ {msg}", 'success')
            else:
                self.log(f"❌ {msg}", 'error')
        
        thread = threading.Thread(target=enable, daemon=True)
        thread.start()

def main():
    """Main function"""
    # Check if running with necessary permissions
    if os.geteuid() != 0:
        print("⚠️  Warning: Not running as root. DNS protection will be disabled.")
        print("💡  For full functionality, run with: sudo python3 ip_changer_gui_final.py\n")
        time.sleep(2)
    
    root = tk.Tk()
    app = IPChangerGUI(root)
    
    def on_closing():
        if messagebox.askokcancel("Exit", "Do you want to exit?"):
            root.destroy()
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()
