#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Network Security Tool - Hide Your IP Address
Fixed version with SOCKS support
"""

import sys
import subprocess
import os

# بررسی و نصب خودکار پیش‌نیازها
def install_requirements():
    """نصب خودکار پیش‌نیازها"""
    required_packages = ['requests', 'socks']
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            print(f"✅ {package} already installed")
        except ImportError:
            print(f"📦 Installing {package}...")
            try:
                # تلاش برای نصب با pip user
                subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--user', package])
                print(f"✅ {package} installed successfully")
            except:
                try:
                    # تلاش با pip معمولی
                    subprocess.check_call([sys.executable, '-m', 'pip', 'install', package])
                except:
                    print(f"❌ Failed to install {package}")
                    return False
    return True

# نصب پیش‌نیازها قبل از ادامه
if not install_requirements():
    print("❌ Failed to install requirements. Please install manually:")
    print("   pip install --user requests pysocks")
    sys.exit(1)

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import requests
import threading
import time
import random
import socket
import subprocess
from datetime import datetime

# تلاش برای ایمپورت SOCKS
try:
    import socks
    import socket
    SOCKS_AVAILABLE = True
except ImportError:
    SOCKS_AVAILABLE = False
    print("⚠️ SOCKS support not available. Installing...")
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--user', 'pysocks'])
    import socks
    import socket
    SOCKS_AVAILABLE = True

# List of common User-Agents
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (iPhone; CPU iPhone OS 17_1_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Mobile/15E148 Safari/604.1'
]

class TorBrowser:
    """Tor Browser Class for Anonymous Browsing"""
    
    def __init__(self, tor_port=9050):
        self.tor_port = tor_port
        self.session = None
        self.current_ip = "Unknown"
        self.is_connected = False
        self.setup_session()
    
    def setup_session(self):
        """Setup requests session with Tor proxy"""
        self.session = requests.Session()
        
        # تنظیم پروکسی برای Tor
        self.session.proxies = {
            'http': f'socks5h://127.0.0.1:{self.tor_port}',
            'https': f'socks5h://127.0.0.1:{self.tor_port}'
        }
        
        # تنظیم هدرها
        self.session.headers.update({
            'User-Agent': random.choice(USER_AGENTS),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
    
    def update_user_agent(self):
        """Update random User-Agent"""
        self.session.headers.update({
            'User-Agent': random.choice(USER_AGENTS)
        })
    
    def get_current_ip(self):
        """Get current IP address"""
        ip_services = [
            'https://api.ipify.org',
            'https://icanhazip.com',
            'https://checkip.amazonaws.com',
            'https://ifconfig.me/ip'
        ]
        
        for service in ip_services:
            try:
                response = self.session.get(service, timeout=10)
                if response.status_code == 200:
                    self.current_ip = response.text.strip()
                    self.is_connected = True
                    return self.current_ip
            except requests.exceptions.ConnectionError as e:
                print(f"Connection error for {service}: {e}")
                continue
            except Exception as e:
                print(f"Error for {service}: {e}")
                continue
        
        self.is_connected = False
        return "Failed to get IP"
    
    def check_tor_connection(self):
        """Check if connected through Tor"""
        try:
            response = self.session.get('https://check.torproject.org', timeout=10)
            if 'Congratulations' in response.text:
                return True, "✅ Connected through Tor"
            else:
                return False, "⚠️ Not using Tor"
        except requests.exceptions.ConnectionError:
            return False, "❌ Tor connection failed (Connection Error)"
        except Exception as e:
            return False, f"❌ Tor connection failed: {str(e)[:50]}"
    
    def visit_website(self, url):
        """Visit a website anonymously"""
        try:
            self.update_user_agent()
            start_time = time.time()
            
            # اضافه کردن تایم اوت و تلاش مجدد
            for attempt in range(3):
                try:
                    response = self.session.get(url, timeout=15)
                    load_time = round(time.time() - start_time, 2)
                    
                    return {
                        'success': True,
                        'url': url,
                        'status': response.status_code,
                        'size': len(response.text),
                        'time': load_time
                    }
                except requests.exceptions.RequestException as e:
                    if attempt == 2:  # آخرین تلاش
                        raise e
                    time.sleep(1)  # صبر قبل از تلاش مجدد
                    
        except Exception as e:
            return {
                'success': False,
                'url': url,
                'error': str(e)
            }

class NetworkSecurityGUI:
    """Main GUI Application Class"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Network Security Tool - Hide Your IP")
        self.root.geometry("900x700")
        self.root.configure(bg='#2b2b2b')
        
        # Initialize Tor browser
        self.tor_browser = None
        self.is_tor_running = False
        
        # Create GUI
        self.create_widgets()
        
        # Check Tor status on startup
        self.root.after(1000, self.initial_check)
    
    def create_widgets(self):
        """Create all GUI widgets"""
        
        # Style configuration
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('TLabel', background='#2b2b2b', foreground='white', font=('Arial', 10))
        style.configure('TButton', font=('Arial', 10, 'bold'), padding=5)
        style.configure('TFrame', background='#2b2b2b')
        style.configure('Header.TLabel', font=('Arial', 16, 'bold'), foreground='#00ff00')
        
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Header
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill=tk.X, pady=(0, 10))
        
        header_label = ttk.Label(header_frame, text="🔐 Network Security Tool - Hide Your IP", style='Header.TLabel')
        header_label.pack()
        
        subtitle_label = ttk.Label(header_frame, text="Browse the web anonymously using Tor network", font=('Arial', 10))
        subtitle_label.pack()
        
        # Status Frame
        status_frame = ttk.LabelFrame(main_frame, text="Connection Status", padding="10")
        status_frame.pack(fill=tk.X, pady=5)
        
        # Tor Status
        tor_status_frame = ttk.Frame(status_frame)
        tor_status_frame.pack(fill=tk.X, pady=2)
        
        ttk.Label(tor_status_frame, text="Tor Service:", width=15).pack(side=tk.LEFT)
        self.tor_status_label = ttk.Label(tor_status_frame, text="Checking...", foreground='yellow')
        self.tor_status_label.pack(side=tk.LEFT)
        
        # IP Address
        ip_frame = ttk.Frame(status_frame)
        ip_frame.pack(fill=tk.X, pady=2)
        
        ttk.Label(ip_frame, text="Your IP:", width=15).pack(side=tk.LEFT)
        self.ip_label = ttk.Label(ip_frame, text="Unknown", font=('Arial', 11, 'bold'), foreground='cyan')
        self.ip_label.pack(side=tk.LEFT)
        
        # Connection Type
        conn_frame = ttk.Frame(status_frame)
        conn_frame.pack(fill=tk.X, pady=2)
        
        ttk.Label(conn_frame, text="Connection:", width=15).pack(side=tk.LEFT)
        self.conn_label = ttk.Label(conn_frame, text="Not connected", foreground='red')
        self.conn_label.pack(side=tk.LEFT)
        
        # Control Buttons Frame
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(fill=tk.X, pady=10)
        
        self.start_tor_btn = ttk.Button(control_frame, text="🚀 Start Tor", command=self.start_tor_thread)
        self.start_tor_btn.pack(side=tk.LEFT, padx=5)
        
        self.check_ip_btn = ttk.Button(control_frame, text="🔄 Check IP", command=self.check_ip_thread, state='disabled')
        self.check_ip_btn.pack(side=tk.LEFT, padx=5)
        
        self.test_btn = ttk.Button(control_frame, text="🌐 Test Websites", command=self.test_websites_thread, state='disabled')
        self.test_btn.pack(side=tk.LEFT, padx=5)
        
        self.clear_btn = ttk.Button(control_frame, text="🗑️ Clear Log", command=self.clear_log)
        self.clear_btn.pack(side=tk.LEFT, padx=5)
        
        # URL Entry Frame
        url_frame = ttk.LabelFrame(main_frame, text="Custom URL", padding="10")
        url_frame.pack(fill=tk.X, pady=5)
        
        url_entry_frame = ttk.Frame(url_frame)
        url_entry_frame.pack(fill=tk.X)
        
        self.url_var = tk.StringVar(value="https://www.google.com")
        url_entry = ttk.Entry(url_entry_frame, textvariable=self.url_var, font=('Arial', 10))
        url_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        self.visit_btn = ttk.Button(url_entry_frame, text="Visit", command=self.visit_url_thread, state='disabled', width=10)
        self.visit_btn.pack(side=tk.RIGHT)
        
        # Log Frame
        log_frame = ttk.LabelFrame(main_frame, text="Activity Log", padding="10")
        log_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Create scrolled text widget for logs
        self.log_text = scrolledtext.ScrolledText(
            log_frame, 
            wrap=tk.WORD, 
            width=80, 
            height=15,
            bg='#1e1e1e',
            fg='#00ff00',
            font=('Consolas', 9)
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # Configure tags for colored text
        self.log_text.tag_config('success', foreground='#00ff00')
        self.log_text.tag_config('error', foreground='#ff5555')
        self.log_text.tag_config('info', foreground='#ffff55')
        self.log_text.tag_config('warning', foreground='#ffaa00')
        
        # Status bar
        status_bar = ttk.Frame(main_frame)
        status_bar.pack(fill=tk.X, pady=(5, 0))
        
        self.status_label = ttk.Label(status_bar, text="Ready", foreground='#888888')
        self.status_label.pack(side=tk.LEFT)
        
        self.time_label = ttk.Label(status_bar, text=datetime.now().strftime("%H:%M:%S"), foreground='#888888')
        self.time_label.pack(side=tk.RIGHT)
        
        # Update time every second
        self.update_time()
    
    def update_time(self):
        """Update time in status bar"""
        self.time_label.config(text=datetime.now().strftime("%H:%M:%S"))
        self.root.after(1000, self.update_time)
    
    def log_message(self, message, tag=None):
        """Add message to log with timestamp"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_entry = f"[{timestamp}] {message}\n"
        
        self.log_text.insert(tk.END, log_entry, tag)
        self.log_text.see(tk.END)
        self.root.update_idletasks()
    
    def initial_check(self):
        """Initial check for Tor service"""
        self.log_message("🔍 Checking Tor service...", 'info')
        if self.check_tor_service():
            self.tor_status_label.config(text="Running", foreground='green')
            self.log_message("✅ Tor service is running", 'success')
            self.initialize_tor()
        else:
            self.tor_status_label.config(text="Not Running", foreground='red')
            self.log_message("⚠️ Tor service is not running", 'warning')
            self.log_message("💡 Click 'Start Tor' to start the service", 'info')
    
    def check_tor_service(self):
        """Check if Tor service is running"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2)
            result = sock.connect_ex(('127.0.0.1', 9050))
            sock.close()
            return result == 0
        except:
            return False
    
    def initialize_tor(self):
        """Initialize Tor browser"""
        try:
            self.tor_browser = TorBrowser()
            self.is_tor_running = True
            
            # Enable buttons
            self.check_ip_btn.config(state='normal')
            self.test_btn.config(state='normal')
            self.visit_btn.config(state='normal')
            
            # Get current IP
            self.check_ip()
            
        except Exception as e:
            self.log_message(f"❌ Error initializing Tor: {e}", 'error')
    
    def start_tor_thread(self):
        """Start Tor in a separate thread"""
        thread = threading.Thread(target=self.start_tor, daemon=True)
        thread.start()
    
    def start_tor(self):
        """Start Tor service"""
        self.start_tor_btn.config(state='disabled')
        self.log_message("🔄 Starting Tor service...", 'info')
        
        try:
            # Try different methods to start Tor
            methods = [
                ['sudo', 'service', 'tor', 'start'],
                ['sudo', 'systemctl', 'start', 'tor'],
                ['tor']
            ]
            
            for method in methods:
                try:
                    result = subprocess.run(method, capture_output=True, text=True, timeout=10)
                    if result.returncode == 0:
                        self.log_message("✅ Tor service started successfully", 'success')
                        time.sleep(3)  # Wait for Tor to initialize
                        
                        if self.check_tor_service():
                            self.root.after(0, lambda: self.tor_status_label.config(text="Running", foreground='green'))
                            self.root.after(0, self.initialize_tor)
                        break
                except:
                    continue
            else:
                self.log_message("❌ Failed to start Tor. Please start it manually:", 'error')
                self.log_message("   sudo service tor start", 'info')
                self.start_tor_btn.config(state='normal')
                
        except Exception as e:
            self.log_message(f"❌ Error: {e}", 'error')
            self.start_tor_btn.config(state='normal')
    
    def check_ip_thread(self):
        """Check IP in separate thread"""
        thread = threading.Thread(target=self.check_ip, daemon=True)
        thread.start()
    
    def check_ip(self):
        """Check current IP"""
        self.log_message("🔄 Getting current IP...", 'info')
        
        if self.tor_browser:
            ip = self.tor_browser.get_current_ip()
            self.root.after(0, lambda: self.ip_label.config(text=ip))
            
            tor_status, message = self.tor_browser.check_tor_connection()
            if tor_status:
                self.root.after(0, lambda: self.conn_label.config(text=message, foreground='green'))
                self.log_message(f"✅ Current IP: {ip}", 'success')
                self.log_message(f"✅ {message}", 'success')
            else:
                self.root.after(0, lambda: self.conn_label.config(text=message, foreground='red'))
                self.log_message(f"⚠️ {message}", 'warning')
    
    def test_websites_thread(self):
        """Test websites in separate thread"""
        thread = threading.Thread(target=self.test_websites, daemon=True)
        thread.start()
    
    def test_websites(self):
        """Test multiple websites"""
        websites = [
            'https://www.google.com',
            'https://www.github.com',
            'https://check.torproject.org',
            'https://www.duckduckgo.com'
        ]
        
        self.log_message("🌐 Testing websites...", 'info')
        
        for url in websites:
            if self.tor_browser:
                result = self.tor_browser.visit_website(url)
                
                if result['success']:
                    self.log_message(
                        f"✅ {url} - Status: {result['status']} - "
                        f"Size: {result['size']} bytes - Time: {result['time']}s",
                        'success'
                    )
                else:
                    self.log_message(f"❌ {url} - Error: {result['error']}", 'error')
                
                time.sleep(1)
    
    def visit_url_thread(self):
        """Visit custom URL in separate thread"""
        thread = threading.Thread(target=self.visit_url, daemon=True)
        thread.start()
    
    def visit_url(self):
        """Visit custom URL"""
        url = self.url_var.get().strip()
        
        if not url.startswith('http'):
            url = 'https://' + url
        
        self.log_message(f"🌐 Visiting: {url}", 'info')
        
        if self.tor_browser:
            result = self.tor_browser.visit_website(url)
            
            if result['success']:
                self.log_message(
                    f"✅ Success - Status: {result['status']} - "
                    f"Time: {result['time']}s",
                    'success'
                )
            else:
                self.log_message(f"❌ Failed - Error: {result['error']}", 'error')
    
    def clear_log(self):
        """Clear log text"""
        self.log_text.delete(1.0, tk.END)
        self.log_message("📋 Log cleared", 'info')

def main():
    """Main function"""
    root = tk.Tk()
    app = NetworkSecurityGUI(root)
    
    # Handle window close
    def on_closing():
        if messagebox.askokcancel("Quit", "Do you want to quit?"):
            root.destroy()
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()
