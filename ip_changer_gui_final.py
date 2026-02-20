#!/usr/bin/env python3
"""
IP Changer - Professional Version
Run with: sudo python3 ip_changer_final.py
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

# Check if stem is available without auto-install
try:
    from stem import Signal
    from stem.control import Controller
    STEM_AVAILABLE = True
except ImportError:
    print("="*60)
    print("ERROR: Stem library is not installed!")
    print("="*60)
    print("\nPlease install it manually with one of these commands:\n")
    print("Option 1 (Ubuntu/Debian):")
    print("  sudo apt update")
    print("  sudo apt install python3-stem\n")
    print("Option 2 (pip with override):")
    print("  sudo pip install stem --break-system-packages\n")
    print("Option 3 (virtual env as root):")
    print("  sudo python3 -m venv /opt/tor_env")
    print("  sudo /opt/tor_env/bin/pip install stem requests")
    print("  sudo /opt/tor_env/bin/python ip_changer_final.py\n")
    sys.exit(1)

class IPChanger:
    """Core IP changer functionality"""
    
    def __init__(self):
        self.tor_port = 9050
        self.tor_control_port = 9051
        self.current_ip = "Unknown"
        self.current_location = "Unknown"
        self.running = False
        self.interval = 30
        self.message_queue = queue.Queue()
        self.is_root = os.geteuid() == 0
    
    def check_tor_running(self):
        """Check if Tor is running"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            result = sock.connect_ex(('127.0.0.1', self.tor_port))
            sock.close()
            return result == 0
        except:
            return False
    
    def start_tor_service(self):
        """Start Tor service"""
        try:
            subprocess.run(['sudo', 'service', 'tor', 'start'], check=True, timeout=10)
            time.sleep(3)
            return True, "Tor started"
        except:
            try:
                subprocess.run(['sudo', 'systemctl', 'start', 'tor'], check=True, timeout=10)
                time.sleep(3)
                return True, "Tor started"
            except Exception as e:
                return False, str(e)
    
    def change_ip(self):
        """Change IP address"""
        try:
            with Controller.from_port(port=self.tor_control_port) as controller:
                controller.authenticate()
                controller.signal(Signal.NEWNYM)
                time.sleep(5)
                return True, "IP changed successfully"
        except Exception as e:
            error_msg = str(e)
            if "Permission denied" in error_msg:
                return False, "Permission denied - run with sudo"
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
            return "Connection Error", "Tor not running"
    
    def setup_dns_protection(self):
        """Setup DNS leak protection (requires root)"""
        if not self.is_root:
            return False, "Root access required"
        
        try:
            # Backup current resolv.conf
            if os.path.exists('/etc/resolv.conf.backup'):
                os.remove('/etc/resolv.conf.backup')
            
            if os.path.exists('/etc/resolv.conf'):
                os.rename('/etc/resolv.conf', '/etc/resolv.conf.backup')
            
            # Create new resolv.conf
            with open('/etc/resolv.conf', 'w') as f:
                f.write('# DNS Leak Protection - Cloudflare DNS\n')
                f.write('nameserver 1.1.1.1\n')
                f.write('nameserver 1.0.0.1\n')
            
            return True, "DNS protection enabled"
        except Exception as e:
            return False, str(e)
    
    def auto_change_loop(self):
        """Automatic IP change loop"""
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
                    self.message_queue.put(("timer", f"Next: {mins}:{secs:02d}"))
                time.sleep(1)
        
        self.message_queue.put(("timer", "Stopped"))

class IPChangerGUI:
    """Professional GUI"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("IP Changer Professional")
        self.root.geometry("900x700")
        self.root.configure(bg='#1a1a1a')
        
        self.core = IPChanger()
        self.create_widgets()
        self.process_queue()
        
        self.root.after(1000, self.initial_check)
    
    def create_widgets(self):
        """Create GUI"""
        main = ttk.Frame(self.root)
        main.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Header
        header = ttk.Label(main, text="🔐 IP Changer Professional", 
                          font=('Segoe UI', 18, 'bold'), foreground='#00ff00')
        header.pack(pady=10)
        
        # Status Frame
        status_frame = ttk.LabelFrame(main, text="System Status", padding=10)
        status_frame.pack(fill=tk.X, pady=10)
        
        # Root status
        ttk.Label(status_frame, text="Root Access:").grid(row=0, column=0, sticky='w', pady=5)
        self.root_status = ttk.Label(status_frame, text="Checking...")
        self.root_status.grid(row=0, column=1, sticky='w', pady=5)
        
        # Tor status
        ttk.Label(status_frame, text="Tor Service:").grid(row=1, column=0, sticky='w', pady=5)
        self.tor_status = ttk.Label(status_frame, text="Checking...")
        self.tor_status.grid(row=1, column=1, sticky='w', pady=5)
        
        # Stem status
        ttk.Label(status_frame, text="Stem Library:").grid(row=2, column=0, sticky='w', pady=5)
        self.stem_status = ttk.Label(status_frame, text="✅ Installed", foreground='#00ff00')
        self.stem_status.grid(row=2, column=1, sticky='w', pady=5)
        
        # IP Display
        ip_frame = ttk.LabelFrame(main, text="Current IP", padding=10)
        ip_frame.pack(fill=tk.X, pady=10)
        
        self.ip_label = ttk.Label(ip_frame, text="Unknown", font=('Segoe UI', 14, 'bold'), foreground='#00ccff')
        self.ip_label.pack()
        
        self.loc_label = ttk.Label(ip_frame, text="Unknown", font=('Segoe UI', 11))
        self.loc_label.pack()
        
        # Timer
        self.timer_label = ttk.Label(main, text="Ready", font=('Segoe UI', 20, 'bold'), foreground='#00ff00')
        self.timer_label.pack(pady=10)
        
        # Controls
        control_frame = ttk.LabelFrame(main, text="Controls", padding=10)
        control_frame.pack(fill=tk.X, pady=10)
        
        # Interval
        interval_frame = ttk.Frame(control_frame)
        interval_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(interval_frame, text="Interval (minutes):").pack(side=tk.LEFT, padx=5)
        self.interval_var = tk.StringVar(value="30")
        ttk.Spinbox(interval_frame, from_=1, to=999, textvariable=self.interval_var, width=10).pack(side=tk.LEFT, padx=5)
        
        # Buttons
        button_frame = ttk.Frame(control_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        self.start_btn = ttk.Button(button_frame, text="▶ Start Auto", command=self.start_auto, width=15)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_btn = ttk.Button(button_frame, text="⏹ Stop", command=self.stop_auto, state='disabled', width=15)
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        self.change_btn = ttk.Button(button_frame, text="🔄 Change Now", command=self.change_ip, width=15)
        self.change_btn.pack(side=tk.LEFT, padx=5)
        
        self.check_btn = ttk.Button(button_frame, text="🔍 Check IP", command=self.check_ip, width=15)
        self.check_btn.pack(side=tk.LEFT, padx=5)
        
        # DNS button (only if root)
        if self.core.is_root:
            self.dns_btn = ttk.Button(button_frame, text="🛡️ Enable DNS", command=self.enable_dns, width=15)
            self.dns_btn.pack(side=tk.LEFT, padx=5)
        
        # Log
        log_frame = ttk.LabelFrame(main, text="Activity Log", padding=10)
        log_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            wrap=tk.WORD,
            height=12,
            bg='#000000',
            fg='#00ff00',
            font=('Consolas', 9)
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        self.log_text.tag_config('success', foreground='#00ff00')
        self.log_text.tag_config('error', foreground='#ff5555')
        self.log_text.tag_config('info', foreground='#00ccff')
        self.log_text.tag_config('warning', foreground='#ffaa00')
    
    def log(self, message, tag=None):
        """Log message"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n", tag)
        self.log_text.see(tk.END)
    
    def process_queue(self):
        """Process message queue"""
        try:
            while True:
                msg = self.core.message_queue.get_nowait()
                
                if msg[0] == "log":
                    self.log(msg[1])
                elif msg[0] == "ip_update":
                    self.ip_label.config(text=msg[1])
                    self.loc_label.config(text=msg[2])
                elif msg[0] == "timer":
                    self.timer_label.config(text=msg[1])
        except queue.Empty:
            pass
        
        self.root.after(100, self.process_queue)
    
    def initial_check(self):
        """Initial system check"""
        # Root status
        if self.core.is_root:
            self.root_status.config(text="✅ Yes (Full access)", foreground='#00ff00')
            self.log("✅ Running with root access", 'success')
        else:
            self.root_status.config(text="⚠️ No (Limited)", foreground='#ffaa00')
            self.log("⚠️ Not running as root - DNS protection disabled", 'warning')
        
        # Tor status
        if self.core.check_tor_running():
            self.tor_status.config(text="✅ Running", foreground='#00ff00')
            self.log("✅ Tor is running", 'success')
            self.check_ip()
        else:
            self.tor_status.config(text="❌ Not running", foreground='#ff5555')
            self.log("❌ Tor is not running", 'error')
            self.log("💡 Start Tor with: sudo service tor start", 'info')
    
    def start_auto(self):
        """Start auto change"""
        try:
            interval = int(self.interval_var.get())
            self.core.interval = interval
            self.core.running = True
            
            self.start_btn.config(state='disabled')
            self.stop_btn.config(state='normal')
            self.change_btn.config(state='disabled')
            
            thread = threading.Thread(target=self.core.auto_change_loop, daemon=True)
            thread.start()
            
            self.log(f"▶ Auto change started (every {interval} minutes)", 'success')
        except ValueError:
            messagebox.showerror("Error", "Enter a valid number")
    
    def stop_auto(self):
        """Stop auto change"""
        self.core.running = False
        self.start_btn.config(state='normal')
        self.stop_btn.config(state='disabled')
        self.change_btn.config(state='normal')
        self.log("⏹ Auto change stopped", 'warning')
        self.timer_label.config(text="Stopped")
    
    def change_ip(self):
        """Change IP now"""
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
            self.log("🔍 Checking IP...", 'info')
            ip, loc = self.core.get_current_ip()
            self.ip_label.config(text=ip)
            self.loc_label.config(text=loc)
            self.log(f"📍 IP: {ip} ({loc})", 'success')
        
        thread = threading.Thread(target=check, daemon=True)
        thread.start()
    
    def enable_dns(self):
        """Enable DNS protection"""
        def enable():
            self.log("🛡️ Enabling DNS protection...", 'info')
            success, msg = self.core.setup_dns_protection()
            if success:
                self.log(f"✅ {msg}", 'success')
            else:
                self.log(f"❌ {msg}", 'error')
        
        thread = threading.Thread(target=enable, daemon=True)
        thread.start()

def main():
    """Main function"""
    # Check if stem is available
    if not STEM_AVAILABLE:
        print("❌ Stem library is required. Please install it first.")
        sys.exit(1)
    
    root = tk.Tk()
    app = IPChangerGUI(root)
    
    def on_closing():
        if messagebox.askokcancel("Exit", "Exit program?"):
            root.destroy()
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()
