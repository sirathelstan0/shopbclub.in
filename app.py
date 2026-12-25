from flask import Flask, jsonify, request, render_template_string
import requests
import hashlib
import random
from concurrent.futures import ThreadPoolExecutor, as_completed

app = Flask(__name__)

# ============================================================
# CONFIG
# ============================================================
CC_GEN_API  = "https://cc-shop-data-api.onrender.com/gen/{bin}?count={count}"
ECOMM_API   = "https://json-db-api-w6g1.onrender.com"
ADMIN_PASS  = "jack"
PER_PAGE    = 10
TOTAL_DB_COUNT = 39920

# ============================================================
# HELPERS
# ============================================================
def bin_to_count(bin_number):
    h = int(hashlib.sha256(bin_number.encode()).hexdigest(), 16)
    return 30 + (h % 11)

def random_bin():
    return "4" + "".join(str(random.randint(0, 9)) for _ in range(5))

def fetch_cards(bin_number, count):
    url = CC_GEN_API.format(bin=bin_number, count=count)
    try:
        r = requests.get(url, timeout=60)
        if r.status_code != 200:
            return None
        data = r.json()
        if data.get("status") != "ok":
            return None
        return data
    except Exception:
        return None

def fetch_mixed_cards(num_bins=4):
    bins = []
    while len(bins) < num_bins:
        b = random_bin()
        if b not in bins:
            bins.append(b)
    all_cards = []
    with ThreadPoolExecutor(max_workers=num_bins) as ex:
        futures = {ex.submit(fetch_cards, b, random.randint(2, 3)): b for b in bins}
        for fut in as_completed(futures, timeout=70):
            try:
                data = fut.result()
                if data and data.get("cards"):
                    all_cards.extend(data["cards"])
            except Exception:
                continue
    random.shuffle(all_cards)
    return all_cards

# ============================================================
# DASHBOARD HTML
# ============================================================
DASHBOARD_HTML = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Bclub Shop — shopbclub.in</title>
<script src="https://cdn.tailwindcss.com"></script>
<script>
tailwind.config = { theme: { extend: { colors: {
  brand: {50:'#eef2ff',100:'#e0e7ff',200:'#c7d2fe',300:'#a5b4fc',400:'#818cf8',500:'#6366f1',600:'#4f46e5',700:'#4338ca',800:'#3730a3'},
  ink: {50:'#f8fafc',100:'#f1f5f9',200:'#e2e8f0',300:'#cbd5e1',400:'#94a3b8',500:'#64748b',600:'#475569',700:'#334155',800:'#1e293b',900:'#0f172a'}
}, boxShadow: {
  'soft': '0 1px 3px rgba(15,23,42,0.04), 0 4px 12px rgba(15,23,42,0.04)',
  'lift': '0 4px 12px rgba(15,23,42,0.08), 0 8px 24px rgba(15,23,42,0.06)',
}, animation: {
  'fade-in': 'fadeIn 0.3s ease-out',
  'slide-up': 'slideUp 0.3s ease-out',
  'slide-down': 'slideDown 0.25s ease-out',
  'scale-in': 'scaleIn 0.2s ease-out',
}, keyframes: {
  fadeIn: { '0%': { opacity: '0' }, '100%': { opacity: '1' } },
  slideUp: { '0%': { opacity: '0', transform: 'translateY(8px)' }, '100%': { opacity: '1', transform: 'translateY(0)' } },
  slideDown: { '0%': { opacity: '0', transform: 'translateY(-8px)' }, '100%': { opacity: '1', transform: 'translateY(0)' } },
  scaleIn: { '0%': { opacity: '0', transform: 'scale(0.96)' }, '100%': { opacity: '1', transform: 'scale(1)' } },
}}}}
</script>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
  body { font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; font-size: 13px; -webkit-font-smoothing: antialiased; }
  .card-table th, .card-table td { padding: 10px 12px; white-space: nowrap; }
  .scroll-x { overflow-x: auto; -webkit-overflow-scrolling: touch; }
  .scroll-x::-webkit-scrollbar { height: 6px; }
  .scroll-x::-webkit-scrollbar-track { background: transparent; }
  .scroll-x::-webkit-scrollbar-thumb { background: #cbd5e1; border-radius: 3px; }
  .nav-tab { transition: background-color 0.15s ease, color 0.15s ease; }
  .nav-tab:active { transform: scale(0.98); }
  .btn { transition: all 0.15s ease; }
  .btn:active { transform: scale(0.97); }
  .row-hover { transition: background-color 0.12s ease; }
  .tab-content { animation: fadeIn 0.25s ease-out; }
  @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
  @keyframes slideUp { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
  @keyframes scaleIn { from { opacity: 0; transform: scale(0.96); } to { opacity: 1; transform: scale(1); } }
  .auth-overlay-anim { animation: fadeIn 0.2s ease-out; }
  .auth-card-anim { animation: scaleIn 0.25s cubic-bezier(0.16, 1, 0.3, 1); }
  .toast-anim { animation: slideUp 0.3s ease-out; }
  @media (max-width: 767px) {
    .nav-scroll { overflow-x: auto; -webkit-overflow-scrolling: touch; }
    .nav-scroll::-webkit-scrollbar { display: none; }
    .nav-scroll ul { min-width: max-content; }
    .nav-scroll li { flex: 0 0 auto; min-width: 85px; padding: 12px 8px; }
  }
  .balance-value { font-variant-numeric: tabular-nums; letter-spacing: -0.02em; }
  .price-value { font-variant-numeric: tabular-nums; }
</style>
</head>
<body class="bg-ink-50 text-ink-800 min-h-screen">

<!-- AUTH OVERLAY -->
<div id="authOverlay" class="fixed inset-0 bg-ink-900/60 backdrop-blur-sm flex items-center justify-center z-50 hidden p-4">
  <div class="bg-white rounded-2xl shadow-2xl w-full max-w-sm p-6 auth-card-anim">
    <h2 class="text-lg font-bold text-ink-800 text-center mb-1" id="authTitle">Login</h2>
    <p class="text-[11px] text-ink-500 text-center mb-5" id="authSubtitle">Welcome back to SHOP BLCUB</p>

    <!-- Login/Signup Main Form -->
    <div id="authMainForm" class="flex flex-col gap-3">
      <div>
        <label class="text-[11px] text-ink-600 font-medium block mb-1">Username</label>
        <input id="authUser" type="text" class="w-full px-3 py-2.5 border border-ink-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-300 focus:border-brand-400 transition">
      </div>
      <div>
        <label class="text-[11px] text-ink-600 font-medium block mb-1">Password</label>
        <input id="authPass" type="password" class="w-full px-3 py-2.5 border border-ink-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-300 focus:border-brand-400 transition">
      </div>
      <div id="signupExtra" class="hidden">
        <label class="text-[11px] text-ink-600 font-medium block mb-1">Secondary Password (for recovery)</label>
        <input id="authSec" type="password" class="w-full px-3 py-2.5 border border-ink-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-300 focus:border-brand-400 transition">
      </div>

      <!-- MATH CAPTCHA -->
      <div>
        <label class="text-[11px] text-ink-600 font-medium block mb-1">Security Question (Captcha)</label>
        <div class="flex items-center gap-2">
          <span id="captchaQuestion" class="px-3 py-2.5 bg-ink-100 border border-ink-200 rounded-lg font-bold text-sm text-ink-800 select-none">5 + 2 = ?</span>
          <input id="captchaInput" type="number" placeholder="Answer" class="flex-1 px-3 py-2.5 border border-ink-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-300 focus:border-brand-400 transition">
          <button type="button" onclick="generateCaptcha()" class="px-2 py-2.5 bg-ink-100 border border-ink-200 rounded-lg text-xs hover:bg-ink-200 transition" title="Refresh captcha">↻</button>
        </div>
      </div>

      <div id="authError" class="hidden text-rose-500 text-[11px] text-center bg-rose-50 border border-rose-200 rounded-md py-1.5"></div>
      <button onclick="doAuth()" id="authBtn" class="btn w-full py-2.5 bg-brand-600 text-white rounded-lg text-sm font-semibold hover:bg-brand-700 shadow-sm">Login</button>
      
      <div class="flex justify-between items-center mt-1">
        <p class="text-[11px] text-ink-500">
          <span id="authSwitchText">Don't have an account?</span>
          <a href="#" onclick="toggleAuth(event)" id="authSwitchBtn" class="text-brand-600 font-semibold hover:underline">Signup</a>
        </p>
        <a href="#" onclick="showForgot(event)" class="text-[11px] text-amber-600 font-semibold hover:underline">Forgot password?</a>
      </div>
    </div>

    <!-- FORGOT PASSWORD FORM -->
    <div id="forgotForm" class="hidden flex-col gap-3">
      <div>
        <label class="text-[11px] text-ink-600 font-medium block mb-1">Username</label>
        <input id="forgotUser" type="text" class="w-full px-3 py-2.5 border border-ink-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-300 focus:border-brand-400 transition">
      </div>
      <div>
        <label class="text-[11px] text-ink-600 font-medium block mb-1">Secondary Password</label>
        <input id="forgotSec" type="password" class="w-full px-3 py-2.5 border border-ink-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-300 focus:border-brand-400 transition">
      </div>
      <div>
        <label class="text-[11px] text-ink-600 font-medium block mb-1">New Password</label>
        <input id="forgotNewPass" type="password" class="w-full px-3 py-2.5 border border-ink-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-300 focus:border-brand-400 transition">
      </div>
      <div id="forgotError" class="hidden text-rose-500 text-[11px] text-center bg-rose-50 border border-rose-200 rounded-md py-1.5"></div>
      <button onclick="doForgot()" id="forgotBtn" class="btn w-full py-2.5 bg-amber-600 text-white rounded-lg text-sm font-semibold hover:bg-amber-700 shadow-sm">Reset Password</button>
      <p class="text-center text-[11px] text-ink-500 mt-1">
        <a href="#" onclick="backToLogin(event)" class="text-brand-600 font-semibold hover:underline">← Back to Login</a>
      </p>
    </div>
  </div>
</div>

<!-- HEADER -->
<header class="bg-white border-b border-ink-200 sticky top-0 z-30 shadow-sm">
  <div class="max-w-7xl mx-auto px-4 sm:px-6 py-3 flex justify-between items-center gap-3">
    <div class="min-w-0">
      <h1 class="text-lg sm:text-xl font-bold text-ink-900 truncate">BCLUB SHOP</h1>
      <p class="text-[11px] sm:text-[12px] text-ink-500 mt-0.5 hidden sm:block">Shopbclub.in</p>
    </div>
    <div class="flex items-center gap-2 sm:gap-3 shrink-0">
      <button onclick="showTab('balance')" class="text-right px-2 sm:px-3 py-1.5 rounded-lg hover:bg-ink-50 transition btn">
        <p class="text-[10px] sm:text-[11px] text-ink-500 leading-tight">Balance</p>
        <p id="balanceBtn" class="text-base sm:text-lg font-bold text-emerald-600 balance-value">$0.00</p>
      </button>
      <!-- FIXED: Guest mode me Logout ki jagah Login dikhega -->
      <button id="headerAuthBtn" onclick="handleHeaderAuth()" class="px-3 sm:px-4 py-2 bg-white border border-ink-200 text-ink-600 rounded-lg text-xs font-medium hover:bg-ink-50 transition btn">Login</button>
    </div>
  </div>
</header>

<!-- NAV -->
<nav class="bg-white border-b border-ink-200 sticky top-[57px] sm:top-[65px] z-20">
  <div class="max-w-7xl mx-auto nav-scroll">
    <ul class="flex">
      <li onclick="showTab('home')" data-tab="home" class="nav-tab flex-1 py-3 text-center border-r border-ink-100 cursor-pointer text-xs sm:text-sm text-ink-600">Home</li>
      <li onclick="showTab('cart')" data-tab="cart" class="nav-tab flex-1 py-3 text-center border-r border-ink-100 cursor-pointer text-xs sm:text-sm text-ink-600">Cart <span id="cartCount" class="text-brand-600 font-semibold"></span></li>
      <li onclick="showTab('orders')" data-tab="orders" class="nav-tab flex-1 py-3 text-center border-r border-ink-100 cursor-pointer text-xs sm:text-sm text-ink-600">Orders</li>
      <li onclick="showTab('balance')" data-tab="balance" class="nav-tab flex-1 py-3 text-center border-r border-ink-100 cursor-pointer text-xs sm:text-sm text-ink-600">Add Money</li>
      <li onclick="showTab('rules')" data-tab="rules" class="nav-tab flex-1 py-3 text-center border-r border-ink-100 cursor-pointer text-xs sm:text-sm text-ink-600">Rules</li>
      <!-- NEW SETTINGS TAB -->
      <li onclick="showTab('settings')" data-tab="settings" class="nav-tab flex-1 py-3 text-center cursor-pointer text-xs sm:text-sm text-ink-600">Settings</li>
    </ul>
  </div>
</nav>

<!-- HOME -->
<div id="tab-home" class="tab-content">
  <div class="max-w-7xl mx-auto px-4 sm:px-6 py-5 sm:py-6">
    <div class="bg-white border border-ink-200 rounded-xl shadow-soft p-5 sm:p-6 mb-4 sm:mb-5">
      <h2 class="text-lg sm:text-xl font-bold text-ink-900">Hello, <span id="userName" class="text-brand-600">Guest</span></h2>
      <div class="grid grid-cols-2 md:grid-cols-4 gap-3 sm:gap-4 mt-4">
        <div class="bg-ink-50 rounded-lg p-3">
          <p class="text-[10px] sm:text-[11px] text-ink-500">Last visit</p>
          <p id="lastVisit" class="text-xs sm:text-sm font-semibold text-ink-700 mt-0.5 truncate">—</p>
        </div>
        <div class="bg-ink-50 rounded-lg p-3">
          <p class="text-[10px] sm:text-[11px] text-ink-500">Balance</p>
          <p id="balanceInfo" class="text-xs sm:text-sm font-semibold text-emerald-600 mt-0.5 balance-value">$0.00</p>
        </div>
        <div class="bg-ink-50 rounded-lg p-3">
          <p class="text-[10px] sm:text-[11px] text-ink-500">Current time</p>
          <p id="currentTime" class="text-xs sm:text-sm font-semibold text-ink-700 mt-0.5 truncate">—</p>
        </div>
        <div class="bg-ink-50 rounded-lg p-3">
          <p class="text-[10px] sm:text-[11px] text-ink-500">Session expires</p>
          <p id="logoutTimer" class="text-xs sm:text-sm font-semibold text-rose-600 mt-0.5">120 min</p>
        </div>
      </div>
    </div>

    <div class="bg-white border border-ink-200 rounded-xl shadow-soft p-4 sm:p-5 mb-4 sm:mb-5">
      <div class="flex flex-col sm:flex-row gap-2 sm:gap-3 items-stretch sm:items-center">
        <label class="text-xs sm:text-sm text-ink-600 font-medium shrink-0">Search BIN</label>
        <input id="binInput" type="text" placeholder="e.g. 521069" maxlength="6" class="flex-1 px-4 py-2.5 border border-ink-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-300 focus:border-brand-400 transition">
        <button onclick="searchBIN()" class="btn px-6 py-2.5 bg-brand-600 text-white rounded-lg text-sm font-semibold hover:bg-brand-700 shadow-sm">Search</button>
      </div>
    </div>

    <div id="statsBar" class="hidden mb-4 sm:mb-5 px-4 py-3 bg-brand-50 border border-brand-200 rounded-lg text-[11px] sm:text-[12px] text-brand-800 animate-slide-up"></div>

    <div class="bg-white border border-ink-200 rounded-xl shadow-soft overflow-hidden">
      <div class="scroll-x">
        <table class="w-full card-table text-[11px] sm:text-[12px]">
          <thead class="bg-ink-50 text-ink-500 font-semibold uppercase tracking-wide text-[10px]">
            <tr>
              <th class="text-left border-r border-ink-100">Bin</th>
              <th class="text-left border-r border-ink-100">Type</th>
              <th class="text-left border-r border-ink-100">Subtype</th>
              <th class="text-left border-r border-ink-100">Expiry</th>
              <th class="text-left border-r border-ink-100">Name</th>
              <th class="text-left border-r border-ink-100">Country</th>
              <th class="text-left border-r border-ink-100">Bank</th>
              <th class="text-left border-r border-ink-100">Price</th>
              <th class="text-left">Cart</th>
            </tr>
          </thead>
          <tbody id="cardsBody" class="text-ink-700">
            <tr><td colspan="9" class="text-center py-12 text-ink-400">Loading...</td></tr>
          </tbody>
        </table>
      </div>
      <div class="flex flex-col sm:flex-row justify-between items-center gap-2 px-4 sm:px-6 py-3 border-t border-ink-100 bg-ink-50">
        <div class="text-[11px] sm:text-[12px] text-ink-500" id="pageInfo">Page 1</div>
        <div class="flex gap-2">
          <button id="prevBtn" onclick="prevPage()" class="btn px-4 sm:px-5 py-2 bg-white border border-ink-200 rounded-lg text-[11px] sm:text-[12px] font-medium text-ink-600 hover:bg-ink-100 disabled:opacity-40 disabled:cursor-not-allowed">← Prev</button>
          <button id="nextBtn" onclick="nextPage()" class="btn px-4 sm:px-5 py-2 bg-brand-600 text-white rounded-lg text-[11px] sm:text-[12px] font-medium hover:bg-brand-700 disabled:opacity-40 disabled:cursor-not-allowed">Next →</button>
        </div>
      </div>
    </div>
  </div>
</div>

<!-- CART -->
<div id="tab-cart" class="tab-content hidden">
  <div class="max-w-7xl mx-auto px-4 sm:px-6 py-5 sm:py-6">
    <div class="bg-white border border-ink-200 rounded-xl shadow-soft overflow-hidden">
      <div class="px-4 sm:px-6 py-4 border-b border-ink-100 flex justify-between items-center">
        <h2 class="text-base sm:text-lg font-bold text-ink-900">Your Cart</h2>
        <button onclick="clearCart()" class="text-[11px] sm:text-[12px] text-rose-500 hover:underline font-medium">Clear all</button>
      </div>
      <div class="scroll-x">
        <table class="w-full card-table text-[11px] sm:text-[12px]">
          <thead class="bg-ink-50 text-ink-500 font-semibold uppercase text-[10px]">
            <tr>
              <th class="text-left border-r border-ink-100">Card (masked)</th>
              <th class="text-left border-r border-ink-100">Name</th>
              <th class="text-left border-r border-ink-100">Expiry</th>
              <th class="text-left border-r border-ink-100">Price</th>
              <th class="text-left">Remove</th>
            </tr>
          </thead>
          <tbody id="cartBody" class="text-ink-700">
            <tr><td colspan="5" class="text-center py-10 text-ink-400">Cart is empty</td></tr>
          </tbody>
        </table>
      </div>
      <div class="px-4 sm:px-6 py-4 border-t border-ink-100 bg-ink-50 flex flex-col sm:flex-row justify-between items-center gap-3">
        <div class="text-[13px] text-ink-600">Total: <span id="cartTotal" class="font-bold text-emerald-600 text-base price-value">$0.00</span></div>
        <button onclick="checkout()" class="btn w-full sm:w-auto px-6 py-2.5 bg-brand-600 text-white rounded-lg text-sm font-semibold hover:bg-brand-700 shadow-sm">Checkout</button>
      </div>
    </div>
  </div>
</div>

<!-- ORDERS -->
<div id="tab-orders" class="tab-content hidden">
  <div class="max-w-7xl mx-auto px-4 sm:px-6 py-5 sm:py-6">
    <div class="bg-white border border-ink-200 rounded-xl shadow-soft overflow-hidden">
      <div class="px-4 sm:px-6 py-4 border-b border-ink-100">
        <h2 class="text-base sm:text-lg font-bold text-ink-900">Order History</h2>
        <p class="text-[11px] text-ink-500 mt-1">Purchased cards with full details</p>
      </div>
      <div class="scroll-x">
        <table class="w-full card-table text-[11px] sm:text-[12px]">
          <thead class="bg-ink-50 text-ink-500 font-semibold uppercase text-[10px]">
            <tr>
              <th class="text-left border-r border-ink-100">Card</th>
              <th class="text-left border-r border-ink-100">Expiry</th>
              <th class="text-left border-r border-ink-100">CVV</th>
              <th class="text-left border-r border-ink-100">Name</th>
              <th class="text-left border-r border-ink-100">Type</th>
              <th class="text-left border-r border-ink-100">Country</th>
              <th class="text-left border-r border-ink-100">Bank</th>
              <th class="text-left border-r border-ink-100">Price</th>
              <th class="text-left">Date</th>
            </tr>
          </thead>
          <tbody id="ordersBody" class="text-ink-700">
            <tr><td colspan="9" class="text-center py-10 text-ink-400">No orders yet</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</div>

<!-- BALANCE / ADD MONEY -->
<div id="tab-balance" class="tab-content hidden">
  <div class="max-w-7xl mx-auto px-4 sm:px-6 py-5 sm:py-6">
    <div class="grid grid-cols-1 md:grid-cols-2 gap-4 sm:gap-5">
      <div class="bg-white border border-ink-200 rounded-xl shadow-soft p-5 sm:p-6">
        <div class="flex items-center gap-2 mb-4">
          <div class="w-9 h-9 rounded-lg bg-emerald-50 flex items-center justify-center text-emerald-600 font-bold">₹</div>
          <div>
            <h3 class="text-sm sm:text-base font-bold text-ink-900">Add via UPI</h3>
            <p class="text-[10px] sm:text-[11px] text-ink-500">Instant balance top-up</p>
          </div>
        </div>
        <div class="bg-ink-50 rounded-lg p-3 mb-4 text-[11px] sm:text-[12px] text-ink-600">
          Rate: <span class="font-semibold text-ink-800">100₹ = $1.00</span>
        </div>
        <label class="text-[11px] sm:text-[12px] text-ink-600 font-medium block mb-1">Amount (₹)</label>
        <input id="upiAmount" type="number" placeholder="Enter amount in ₹" class="w-full px-4 py-2.5 border border-ink-200 rounded-lg text-sm mb-2 focus:outline-none focus:ring-2 focus:ring-brand-300 focus:border-brand-400 transition">
        <p id="upiEquiv" class="text-[11px] sm:text-[12px] text-ink-500 mb-4">Equivalent: <span class="font-semibold text-emerald-600">$0.00</span></p>
        <button onclick="payUPI()" class="btn w-full py-2.5 bg-brand-600 text-white rounded-lg text-sm font-semibold hover:bg-brand-700 shadow-sm">Pay via UPI</button>
        <p id="upiMsg" class="text-[11px] sm:text-[12px] text-center mt-3"></p>
      </div>
      <div class="bg-white border border-ink-200 rounded-xl shadow-soft p-5 sm:p-6">
        <div class="flex items-center gap-2 mb-4">
          <div class="w-9 h-9 rounded-lg bg-amber-50 flex items-center justify-center text-amber-600 font-bold">₿</div>
          <div>
            <h3 class="text-sm sm:text-base font-bold text-ink-900">Add via Crypto</h3>
            <p class="text-[10px] sm:text-[11px] text-ink-500">BTC or USDT (TRC20)</p>
          </div>
        </div>
        <div class="mb-4">
          <p class="text-[11px] sm:text-[12px] font-semibold text-ink-700 mb-2">BTC Address</p>
          <div class="bg-ink-50 border border-ink-200 rounded-lg p-2.5 text-[10px] sm:text-[11px] font-mono break-all text-ink-600">bc1qefyxyntex05ratgjkcv8kq7crpc38h9gj8f8s7</div>
          <div class="w-36 h-36 sm:w-40 sm:h-40 bg-ink-100 rounded-lg mx-auto mt-3 flex items-center justify-center overflow-hidden">
            <img src="/static/crypto.png" alt="BTC QR" class="w-full h-full object-contain" onerror="this.style.display='none'; this.parentElement.innerHTML='<span class=&quot;text-ink-400 text-[10px]&quot;>crypto.png</span>'">
          </div>
        </div>
        <div>
          <p class="text-[11px] sm:text-[12px] font-semibold text-ink-700 mb-2">USDT (TRC20) Address</p>
          <div class="bg-ink-50 border border-ink-200 rounded-lg p-2.5 text-[10px] sm:text-[11px] font-mono break-all text-ink-600">0x6a656567FC13E44aa9933262ef3cE27Bc62b1473</div>
          <div class="w-36 h-36 sm:w-40 sm:h-40 bg-ink-100 rounded-lg mx-auto mt-3 flex items-center justify-center overflow-hidden">
            <img src="/static/usdt.png" alt="USDT QR" class="w-full h-full object-contain" onerror="this.style.display='none'; this.parentElement.innerHTML='<span class=&quot;text-ink-400 text-[10px]&quot;>usdt.png</span>'">
          </div>
        </div>
      </div>
    </div>
  </div>
</div>

<!-- RULES -->
<div id="tab-rules" class="tab-content hidden">
  <div class="max-w-4xl mx-auto px-4 sm:px-6 py-5 sm:py-6">
    <div class="bg-white border border-ink-200 rounded-xl shadow-soft p-6 sm:p-8">
      <h2 class="text-xl sm:text-2xl font-bold text-ink-900 mb-6">📜 Shop Rules & Disclaimer</h2>
      <div class="space-y-6 text-[12px] sm:text-[13px] text-ink-700 leading-relaxed">
        <div>
          <h3 class="text-sm sm:text-base font-bold text-rose-600 mb-2">Disclaimer</h3>
          <ol class="list-decimal pl-5 space-y-1.5">
            <li>When You Register in our Shop please READ the Fucking damn "RULES" if u Broke one of the rules u will lose your Balance and you will get banned too!</li>
            <li>If u have Registered in our Shop that means u have accepted all of our Rules!</li>
            <li>The Owners of this SHOP will take NO responsibility for the way you use the Informations on this SHOP</li>
            <li>Please if u do not accept one of our RULES just go fucking away...</li>
          </ol>
        </div>
        <div>
          <h3 class="text-sm sm:text-base font-bold text-rose-600 mb-2">Refunding Accounts / Stuff / Tutorials Rules</h3>
          <ol class="list-decimal pl-5 space-y-1.5">
            <li>We have Implement in our Shop "CHECKERS" that means u can Check Before buy example: Shell, cPanel and Mailer too.</li>
            <li>Please Check Before buy if u see INVALID do not buy it that means tool its DEAD! but if u see VALID that means Tool works 100%</li>
            <li>We do not refund if you Purchased Mailer / Smtp has stopped sending mails that means We have not specific how much can send but we guaranted for inbox or deliverd.</li>
            <li>We do not refund for cPanel if you dident reported in 10 Minutes</li>
            <li>We do not refund for Shells if you dident reported in 10 Minutes</li>
            <li>We do not refund for Mailer if you dident reported in 10 Minutes</li>
            <li>Most of the RDPS's in SHOP are Hacked so we dont Guaranted how much RDP it will last so we dont Guaranted any second from the moment you bought from us, we cant know when owners can detect someone using his RDP so he can catch you from time-to-time.</li>
            <li>We only Guaranted RDP-CARDED most of them are (USA) Country If u see in shop RDP-CARDED that means they work for 30 DAYS Guaranted and Price are UP! not Cheapest</li>
            <li>We do Not Refund if you Purchased Accounts in our Store have been restricted for the IP Address fault this is your mistake when u login to accounts!</li>
            <li>To Report a Bad Account/Stuff you must use the REPORT button within 10 Minutes which appears in the right of your bought tools</li>
          </ol>
        </div>
        <div>
          <h3 class="text-sm sm:text-base font-bold text-rose-600 mb-2">CreditCard Refunding Rules</h3>
          <ol class="list-decimal pl-5 space-y-1.5">
            <li>After u bought a Card u can "Check" in your Cards Page.</li>
            <li>You have only 10 minutes to use a checker, if u do not click Check after 10 minutes gone u cant get refund.</li>
            <li>Refunds for Cards are AUTOMATICLY so if u check it and get message "REFUNDS" that means u have been REFUNDED 100% AUTOMATICLY.</li>
            <li>To Check Card u will be charged with 0.30$.</li>
          </ol>
        </div>
        <div>
          <h3 class="text-sm sm:text-base font-bold text-rose-600 mb-2">Reseller Rules</h3>
          <ol class="list-decimal pl-5 space-y-1.5">
            <li>We do not Accept RDP that logins works but desktop its with locked password or RDP working but Chrome & Mozilla not opening</li>
            <li>We do not Accept Shells example "Shells upload/unzip" we automaticly delete or Refund you 100% What we Need its "SHELL WITH UPLOAD/UNZIP AND DELIVERD TOO"</li>
            <li>We do not Accept Mailers saying its VALIDDD check the HTTP but the deliverd to mail its we will refund client and u will loose your Reseller Access</li>
            <li>We do not Accept Uploading EMAIL-PASS OR LEADS OR RDP BULK OR SHELLS BULK WHATEVER with sendspace link or speedshare link JUST NOTEPAD.CC & SOME OTHERS LIKE NOTEPAD</li>
            <li>We do not Accept Resellers uploading their own tools with adverdsing his yahoo or icq in Mailers or Shells permenent banned i guaranted that.</li>
            <li>We preffer every tools to be specific not Duplicated u will get banned also we do not preffer Shells / Mailers / Ftp / cPanels Same Servers!</li>
          </ol>
          <p class="mt-2 font-semibold text-ink-800">Dear Resellers if u broke one of these Rules u will get banned!</p>
        </div>
        <div>
          <h3 class="text-sm sm:text-base font-bold text-rose-600 mb-2">Payment</h3>
          <ol class="list-decimal pl-5 space-y-1.5">
            <li>You must transfer exact amount while you are making payment or u will lose money and we will not receive any money from you!</li>
            <li>We do not re-charge anyone - So we only Refunds for your Bad Accounts/Stuff!</li>
            <li>Minimum to add balance its 10.00$</li>
          </ol>
        </div>
        <div>
          <h3 class="text-sm sm:text-base font-bold text-rose-600 mb-2">Support Rules</h3>
          <ol class="list-decimal pl-5 space-y-1.5">
            <li>Do not use Insulting words and do not use prejudicious words like "SCAM" RIP " YOU HAVE RIPPED ME bla bla bla</li>
            <li>Do not create multiply ticket for just 1 case wait 24 hours till Support fix that issue for you</li>
          </ol>
        </div>
        <div class="border-t border-ink-200 pt-4 mt-4">
          <p class="font-bold text-rose-600 text-center">IF ANYONE BROKE THESE RULES IT WILL GET PERMANENT BANNED I GUARANTED THAT! THINK TWICE BEFORE YOU DO SOMETHING</p>
        </div>
      </div>
    </div>
  </div>
</div>

<!-- SETTINGS (NEW) -->
<div id="tab-settings" class="tab-content hidden">
  <div class="max-w-2xl mx-auto px-4 sm:px-6 py-5 sm:py-6">
    <div class="bg-white border border-ink-200 rounded-xl shadow-soft p-5 sm:p-6">
      <h2 class="text-base sm:text-lg font-bold text-ink-900 mb-1">⚙️ Account Settings</h2>
      <p class="text-[11px] text-ink-500 mb-5">Change your password here.</p>
      
      <div class="flex flex-col gap-4">
        <div>
          <label class="text-[11px] text-ink-600 font-medium block mb-1">Current Password</label>
          <input id="settingsOldPass" type="password" placeholder="Enter current password" class="w-full px-4 py-2.5 border border-ink-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-300 focus:border-brand-400 transition">
        </div>
        <div>
          <label class="text-[11px] text-ink-600 font-medium block mb-1">New Password</label>
          <input id="settingsNewPass" type="password" placeholder="Enter new password" class="w-full px-4 py-2.5 border border-ink-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-300 focus:border-brand-400 transition">
        </div>
        <div>
          <label class="text-[11px] text-ink-600 font-medium block mb-1">Confirm New Password</label>
          <input id="settingsConfirmPass" type="password" placeholder="Confirm new password" class="w-full px-4 py-2.5 border border-ink-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-300 focus:border-brand-400 transition">
        </div>
        <div id="settingsMsg" class="hidden text-[11px] text-center rounded-md py-1.5"></div>
        <button onclick="changePassword()" class="btn w-full py-2.5 bg-brand-600 text-white rounded-lg text-sm font-semibold hover:bg-brand-700 shadow-sm">Update Password</button>
      </div>
    </div>
  </div>
</div>

<script>
// ============================================================
// STATE
// ============================================================
let TOKEN = localStorage.getItem('token') || '';
let USERNAME = localStorage.getItem('username') || '';
let USER_NAME = localStorage.getItem('user_name') || '';
let BALANCE = 0;
let CART = [];
let ORDERS = [];
let allCards = [];
let currentPage = 1;
let totalPages = 1;
let isLoadingMore = false;
const PER_PAGE = 10;
const TOTAL_DB_COUNT = {{ total_db_count }};
const ECOMM = "{{ ecomm_api }}";

// ============================================================
// CAPTCHA
// ============================================================
let captchaAnswer = 0;
function generateCaptcha() {
  const a = Math.floor(Math.random() * 10) + 1;
  const b = Math.floor(Math.random() * 10) + 1;
  captchaAnswer = a + b;
  const el = document.getElementById('captchaQuestion');
  if (el) el.textContent = `${a} + ${b} = ?`;
}

// ============================================================
// UTILS
// ============================================================
function fmtMoney(n) {
  const v = parseFloat(n);
  if (isNaN(v)) return '$0.00';
  return '$' + v.toFixed(2);
}
function priceNum(s) {
  if (typeof s === 'number') return s;
  return parseFloat(String(s || '0').replace(/[^0-9.\-]/g, '')) || 0;
}

// ============================================================
// CLOCK + TIMERS
// ============================================================
let logoutMinutes = 120;
function updateClock() {
  const now = new Date();
  const ct = document.getElementById('currentTime');
  if (ct) ct.textContent = now.toLocaleString();
}
setInterval(updateClock, 1000);
updateClock();

setInterval(() => {
  if (logoutMinutes > 0) {
    logoutMinutes--;
    const el = document.getElementById('logoutTimer');
    if (el) el.textContent = logoutMinutes + ' min';
    if (logoutMinutes === 0) logout();
  }
}, 60000);

// ============================================================
// AUTH
// ============================================================
let authMode = 'login';
function showAuth() {
  document.getElementById('authOverlay').classList.remove('hidden');
  generateCaptcha();
  document.getElementById('authMainForm').classList.remove('hidden');
  document.getElementById('authMainForm').classList.add('flex');
  document.getElementById('forgotForm').classList.add('hidden');
  document.getElementById('forgotForm').classList.remove('flex');
}
function hideAuth() { document.getElementById('authOverlay').classList.add('hidden'); }
function toggleAuth(e) {
  e.preventDefault();
  authMode = authMode === 'login' ? 'signup' : 'login';
  document.getElementById('authTitle').textContent = authMode === 'login' ? 'Login' : 'Signup';
  document.getElementById('authSubtitle').textContent = authMode === 'login' ? 'Welcome back to SHOP BCLUB' : 'Create your Shop Bclub account';
  document.getElementById('authBtn').textContent = authMode === 'login' ? 'Login' : 'Signup';
  document.getElementById('authSwitchText').textContent = authMode === 'login' ? "Don't have an account?" : "Already have an account?";
  document.getElementById('authSwitchBtn').textContent = authMode === 'login' ? 'Signup' : 'Login';
  document.getElementById('signupExtra').classList.toggle('hidden', authMode === 'login');
  document.getElementById('authError').classList.add('hidden');
  generateCaptcha();
}

async function doAuth() {
  const username = document.getElementById('authUser').value.trim();
  const password = document.getElementById('authPass').value.trim();
  const sec = document.getElementById('authSec').value.trim();
  const captchaInput = document.getElementById('captchaInput').value.trim();
  const errEl = document.getElementById('authError');
  errEl.classList.add('hidden');

  if (!username || !password) {
    errEl.textContent = 'Username and password required';
    errEl.classList.remove('hidden');
    return;
  }
  if (parseInt(captchaInput) !== captchaAnswer) {
    errEl.textContent = 'Incorrect captcha answer. Please try again.';
    errEl.classList.remove('hidden');
    generateCaptcha();
    return;
  }

  const url = authMode === 'login' ? ECOMM + '/auth/login' : ECOMM + '/auth/signup';
  const body = authMode === 'login' ? { username, password } : { username, password, secondary_password: sec, name: username };
  try {
    const res = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    const data = await res.json();
    if (data.status !== 'success') {
      errEl.textContent = data.message || 'Error';
      errEl.classList.remove('hidden');
      generateCaptcha();
      return;
    }
    TOKEN = data.token;
    USERNAME = data.user.username;
    USER_NAME = data.user.name || data.user.username;
    localStorage.setItem('token', TOKEN);
    localStorage.setItem('username', USERNAME);
    localStorage.setItem('user_name', USER_NAME);
    localStorage.setItem('last_visit', new Date().toISOString());
    hideAuth();
    initApp();
  } catch (e) {
    errEl.textContent = 'Network error: ' + e.message;
    errEl.classList.remove('hidden');
  }
}

// ============================================================
// FORGOT PASSWORD
// ============================================================
function showForgot(e) {
  e.preventDefault();
  document.getElementById('authMainForm').classList.add('hidden');
  document.getElementById('authMainForm').classList.remove('flex');
  const ff = document.getElementById('forgotForm');
  ff.classList.remove('hidden');
  ff.classList.add('flex');
  document.getElementById('authTitle').textContent = 'Reset Password';
  document.getElementById('authSubtitle').textContent = 'Verify your identity';
  document.getElementById('forgotError').classList.add('hidden');
}
function backToLogin(e) {
  e.preventDefault();
  document.getElementById('forgotForm').classList.add('hidden');
  document.getElementById('forgotForm').classList.remove('flex');
  document.getElementById('authMainForm').classList.remove('hidden');
  document.getElementById('authMainForm').classList.add('flex');
  document.getElementById('authTitle').textContent = authMode === 'login' ? 'Login' : 'Signup';
  document.getElementById('authSubtitle').textContent = authMode === 'login' ? 'Welcome back to SHOP BCLUB' : 'Create your Shop Bclub account';
  generateCaptcha();
}
async function doForgot() {
  const user = document.getElementById('forgotUser').value.trim();
  const sec = document.getElementById('forgotSec').value.trim();
  const newPass = document.getElementById('forgotNewPass').value.trim();
  const errEl = document.getElementById('forgotError');
  errEl.classList.add('hidden');
  if (!user || !sec || !newPass) {
    errEl.textContent = 'All fields are required';
    errEl.classList.remove('hidden');
    return;
  }
  try {
    const res = await fetch(ECOMM + '/auth/forgot-password', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: user, secondary_password: sec, new_password: newPass })
    });
    const data = await res.json();
    if (data.status !== 'success') {
      errEl.textContent = data.message || 'Reset failed';
      errEl.classList.remove('hidden');
      return;
    }
    alert('Password reset successful! You can now login with your new password.');
    backToLogin({ preventDefault: () => {} });
  } catch (e) {
    errEl.textContent = 'Network error: ' + e.message;
    errEl.classList.remove('hidden');
  }
}

// ============================================================
// HEADER AUTH BUTTON (FIX FOR GUEST MODE)
// ============================================================
function handleHeaderAuth() {
  if (TOKEN) {
    logout();
  } else {
    showAuth();
  }
}
function updateHeaderAuthBtn() {
  const btn = document.getElementById('headerAuthBtn');
  if (btn) btn.textContent = TOKEN ? 'Logout' : 'Login';
}

function logout() {
  TOKEN = ''; USERNAME = ''; USER_NAME = '';
  localStorage.removeItem('token');
  localStorage.removeItem('username');
  localStorage.removeItem('user_name');
  CART = []; ORDERS = [];
  document.getElementById('userName').textContent = 'Guest';
  document.getElementById('balanceBtn').textContent = '$0.00';
  document.getElementById('balanceInfo').textContent = '$0.00';
  updateHeaderAuthBtn();
  showAuth();
}

// ============================================================
// API HELPERS
// ============================================================
async function apiGet(path) {
  const res = await fetch(ECOMM + path, { headers: { 'Authorization': 'Bearer ' + TOKEN } });
  return res.json();
}
async function apiPost(path, body) {
  const res = await fetch(ECOMM + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + TOKEN },
    body: JSON.stringify(body)
  });
  return res.json();
}
async function adminPost(path, body) {
  const res = await fetch(ECOMM + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  });
  return res.json();
}

// ============================================================
// INIT
// ============================================================
async function initApp() {
  updateHeaderAuthBtn();
  document.getElementById('userName').textContent = USER_NAME || USERNAME || 'Guest';
  const lastVisit = localStorage.getItem('last_visit') || new Date().toISOString();
  document.getElementById('lastVisit').textContent = new Date(lastVisit).toLocaleString();
  localStorage.setItem('last_visit', new Date().toISOString());

  if (TOKEN) {
    await fetchBalance();
    await loadCart();
    await loadOrders();
  }
  loadMixedCards();
  showTab('home');
}

async function fetchBalance() {
  if (!TOKEN) return;
  try {
    const data = await apiGet('/balance');
    if (data.status === 'success') {
      BALANCE = parseFloat(data.balance) || 0;
      document.getElementById('balanceBtn').textContent = fmtMoney(BALANCE);
      document.getElementById('balanceInfo').textContent = fmtMoney(BALANCE);
    }
  } catch (e) {}
}

// ============================================================
// TABS
// ============================================================
function showTab(name) {
  if (!TOKEN && name !== 'home' && name !== 'rules') { showAuth(); return; }
  document.querySelectorAll('.tab-content').forEach(el => el.classList.add('hidden'));
  document.getElementById('tab-' + name).classList.remove('hidden');
  document.querySelectorAll('.nav-tab').forEach(el => {
    el.classList.remove('bg-brand-600', 'text-white', 'font-semibold');
    if (el.dataset.tab === name) el.classList.add('bg-brand-600', 'text-white', 'font-semibold');
  });
  if (name === 'balance') fetchBalance();
}

// ============================================================
// SETTINGS - CHANGE PASSWORD
// ============================================================
async function changePassword() {
  const oldPass = document.getElementById('settingsOldPass').value.trim();
  const newPass = document.getElementById('settingsNewPass').value.trim();
  const confirmPass = document.getElementById('settingsConfirmPass').value.trim();
  const msgEl = document.getElementById('settingsMsg');
  msgEl.classList.add('hidden');

  if (!oldPass || !newPass || !confirmPass) {
    msgEl.textContent = 'All fields are required';
    msgEl.className = 'text-[11px] text-center rounded-md py-1.5 bg-rose-50 text-rose-500 border border-rose-200';
    msgEl.classList.remove('hidden');
    return;
  }
  if (newPass !== confirmPass) {
    msgEl.textContent = 'New password and confirm password do not match';
    msgEl.className = 'text-[11px] text-center rounded-md py-1.5 bg-rose-50 text-rose-500 border border-rose-200';
    msgEl.classList.remove('hidden');
    return;
  }
  if (newPass.length < 4) {
    msgEl.textContent = 'Password must be at least 4 characters';
    msgEl.className = 'text-[11px] text-center rounded-md py-1.5 bg-rose-50 text-rose-500 border border-rose-200';
    msgEl.classList.remove('hidden');
    return;
  }

  try {
    const res = await fetch(ECOMM + '/auth/change-password', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + TOKEN },
      body: JSON.stringify({ old_password: oldPass, new_password: newPass })
    });
    const data = await res.json();
    if (data.status !== 'success') {
      msgEl.textContent = data.message || 'Password change failed';
      msgEl.className = 'text-[11px] text-center rounded-md py-1.5 bg-rose-50 text-rose-500 border border-rose-200';
      msgEl.classList.remove('hidden');
      return;
    }
    msgEl.textContent = 'Password changed successfully!';
    msgEl.className = 'text-[11px] text-center rounded-md py-1.5 bg-emerald-50 text-emerald-600 border border-emerald-200';
    msgEl.classList.remove('hidden');
    document.getElementById('settingsOldPass').value = '';
    document.getElementById('settingsNewPass').value = '';
    document.getElementById('settingsConfirmPass').value = '';
  } catch (e) {
    msgEl.textContent = 'Network error: ' + e.message;
    msgEl.className = 'text-[11px] text-center rounded-md py-1.5 bg-rose-50 text-rose-500 border border-rose-200';
    msgEl.classList.remove('hidden');
  }
}

// ============================================================
// CARDS
// ============================================================
function renderPage() {
  const body = document.getElementById('cardsBody');
  const start = (currentPage - 1) * PER_PAGE;
  const slice = allCards.slice(start, start + PER_PAGE);
  if (slice.length === 0) {
    body.innerHTML = '<tr><td colspan="9" class="text-center py-12 text-ink-400">No cards</td></tr>';
    return;
  }
  body.innerHTML = slice.map((c) => `
    <tr class="row-hover border-b border-ink-50 hover:bg-brand-50/40">
      <td class="border-r border-ink-50 font-mono text-[11px]">${escapeHtml(c.bin)}</td>
      <td class="border-r border-ink-50">${escapeHtml(c.type || '-')}</td>
      <td class="border-r border-ink-50">${escapeHtml(c.level || '-')}</td>
      <td class="border-r border-ink-50 font-mono">${escapeHtml(c.exp_month)}/${escapeHtml(c.exp_year)}</td>
      <td class="border-r border-ink-50 text-brand-700 font-semibold">${escapeHtml(c.name)}</td>
      <td class="border-r border-ink-50">${escapeHtml(c.country_name || c.country || '-')}</td>
      <td class="border-r border-ink-50 text-ink-500">${escapeHtml((c.bank || '-').substring(0, 18))}</td>
      <td class="border-r border-ink-50 font-bold text-emerald-600 price-value">${escapeHtml(c.price)}</td>
      <td><button onclick='addToCart(${JSON.stringify(JSON.stringify(c))})' class="btn px-3 py-1.5 bg-brand-500 text-white rounded-md text-[10px] font-medium hover:bg-brand-600">Add</button></td>
    </tr>
  `).join('');
  document.getElementById('pageInfo').textContent = `Page ${currentPage} of ${totalPages} · Showing ${slice.length} of ${TOTAL_DB_COUNT}`;
  document.getElementById('prevBtn').disabled = currentPage <= 1;

  const isExplore = !document.getElementById('binInput').value.trim();
  document.getElementById('nextBtn').disabled = isExplore ? false : (currentPage >= totalPages);
}

function nextPage() {
  if (currentPage >= totalPages) {
    const isExplore = !document.getElementById('binInput').value.trim();
    if (isExplore) { loadMoreCards(); return; }
    return;
  }
  currentPage++;
  renderPage();
}
function prevPage() { if (currentPage > 1) { currentPage--; renderPage(); } }

async function loadMoreCards() {
  if (isLoadingMore) return;
  isLoadingMore = true;
  const btn = document.getElementById('nextBtn');
  const orig = btn.innerHTML;
  btn.innerHTML = 'Loading...';
  btn.disabled = true;

  try {
    const res = await fetch('/api/explore');
    const data = await res.json();
    if (data.status === 'ok' && data.cards && data.cards.length > 0) {
      allCards = allCards.concat(data.cards);
      totalPages = Math.max(1, Math.ceil(allCards.length / PER_PAGE));
      currentPage++;
      renderPage();
      const sb = document.getElementById('statsBar');
      const ub = [...new Set(allCards.map(c => c.bin))];
      sb.innerHTML = `Mixed BINs: <b>${ub.length}</b> · ${ub.slice(0, 5).join(', ')}${ub.length > 5 ? '...' : ''} · Total: <b>${allCards.length}</b>`;
    } else {
      btn.innerHTML = orig;
      btn.disabled = false;
    }
  } catch (e) {
    btn.innerHTML = orig;
    btn.disabled = false;
  } finally {
    isLoadingMore = false;
    btn.innerHTML = orig;
    btn.disabled = false;
  }
}

async function loadCards(bin) {
  const body = document.getElementById('cardsBody');
  body.innerHTML = '<tr><td colspan="9" class="text-center py-12 text-ink-400">Loading...</td></tr>';
  try {
    const res = await fetch('/api/gen/' + bin);
    const data = await res.json();
    if (data.status !== 'ok' || !data.cards || data.cards.length === 0) {
      body.innerHTML = '<tr><td colspan="9" class="text-center py-10 text-rose-500">No cards found</td></tr>';
      return;
    }
    allCards = data.cards;
    currentPage = 1;
    totalPages = Math.max(1, Math.ceil(allCards.length / PER_PAGE));
    document.getElementById('binInput').value = data.bin || bin;
    const sb = document.getElementById('statsBar');
    sb.classList.remove('hidden');
    sb.innerHTML = `BIN <b>${escapeHtml(data.bin)}</b> · ${escapeHtml(data.bin_info?.brand || '')} · ${escapeHtml(data.bin_info?.bank || '')} · ${escapeHtml(data.bin_info?.country_name || '')} · Total: <b>${data.generated}</b>`;
    renderPage();
  } catch (e) {
    body.innerHTML = '<tr><td colspan="9" class="text-center py-10 text-rose-500">Error loading cards</td></tr>';
  }
}

async function loadMixedCards() {
  const body = document.getElementById('cardsBody');
  body.innerHTML = '<tr><td colspan="9" class="text-center py-12 text-ink-400">Loading cards...</td></tr>';
  try {
    const res = await fetch('/api/explore');
    const data = await res.json();
    if (data.status !== 'ok' || !data.cards || data.cards.length === 0) {
      body.innerHTML = '<tr><td colspan="9" class="text-center py-10 text-rose-500">Could not load cards</td></tr>';
      return;
    }
    allCards = data.cards;
    currentPage = 1;
    totalPages = Math.max(1, Math.ceil(allCards.length / PER_PAGE));
    document.getElementById('binInput').value = '';
    const sb = document.getElementById('statsBar');
    sb.classList.remove('hidden');
    const ub = [...new Set(allCards.map(c => c.bin))];
    sb.innerHTML = `Mixed BINs: <b>${ub.length}</b> · ${ub.slice(0, 5).join(', ')}${ub.length > 5 ? '...' : ''} · Total: <b>${allCards.length}</b>`;
    renderPage();
  } catch (e) {
    body.innerHTML = '<tr><td colspan="9" class="text-center py-10 text-rose-500">Error loading cards</td></tr>';
  }
}

async function searchBIN() {
  const bin = document.getElementById('binInput').value.trim();
  if (!/^\d{6}$/.test(bin)) { alert('BIN must be 6 digits'); return; }
  await loadCards(bin);
}

// ============================================================
// CART (API)
// ============================================================
async function loadCart() {
  if (!TOKEN) return;
  try {
    const data = await apiGet('/cart');
    if (data.status === 'success') {
      CART = data.cart || [];
      renderCart();
      updateCartCount();
    }
  } catch (e) {}
}

async function addToCart(cardStr) {
  if (!TOKEN) { showAuth(); return; }
  const card = JSON.parse(cardStr);

  const pid = card.card;
  const title = `${card.name}|${card.bin}|${card.brand || ''}|${card.country_name || ''}|${card.level || ''}|${card.cc_string || ''}`;

  const prodRes = await adminPost('/admin/product/add?pass=jack', {
    product_id: pid,
    title: title,
    price: parseFloat((card.price || '$0').replace('$', '')),
    description: card.cc_string || '',
    stock: 1
  });
  if (prodRes.status !== 'success') {
    alert('Product add failed: ' + (prodRes.message || 'Unknown'));
    return;
  }

  const res = await apiPost('/cart/add', { product_id: pid, quantity: 1 });
  if (res.status !== 'success') {
    alert('Cart add failed: ' + (res.message || 'Unknown'));
    return;
  }
  await loadCart();
}

function maskCard(num) {
  if (!num || num.length < 13) return num || '-';
  return num.slice(0, 6) + ' ' + '*'.repeat(num.length - 9) + ' ' + num.slice(-3);
}

function updateCartCount() {
  document.getElementById('cartCount').textContent = CART.length > 0 ? `(${CART.length})` : '';
}

function renderCart() {
  const body = document.getElementById('cartBody');
  if (!CART || CART.length === 0) {
    body.innerHTML = '<tr><td colspan="5" class="text-center py-10 text-ink-400">Cart is empty</td></tr>';
    document.getElementById('cartTotal').textContent = '$0.00';
    return;
  }
  let total = 0;
  body.innerHTML = CART.map(c => {
    const price = priceNum(c.price);
    total += price;
    const parts = (c.title || '').split('|');
    const cardName = parts[0] || c.product_id || '-';
    const masked = maskCard(c.product_id || '');
    return `
      <tr class="row-hover border-b border-ink-50">
        <td class="border-r border-ink-50 font-mono text-[11px]">${escapeHtml(masked)}</td>
        <td class="border-r border-ink-50 text-brand-700 font-semibold">${escapeHtml(cardName)}</td>
        <td class="border-r border-ink-50 font-mono">—</td>
        <td class="border-r border-ink-50 font-bold text-emerald-600 price-value">${fmtMoney(price)}</td>
        <td><button onclick="removeFromCart('${escapeHtml(c.product_id)}')" class="btn px-2.5 py-1 bg-rose-500 text-white rounded text-[10px] hover:bg-rose-600">Remove</button></td>
      </tr>
    `;
  }).join('');
  document.getElementById('cartTotal').textContent = fmtMoney(total);
}

async function removeFromCart(pid) {
  const res = await apiPost('/cart/remove', { product_id: pid });
  if (res.status === 'success') await loadCart();
}

async function clearCart() {
  if (!confirm('Clear cart?')) return;
  const res = await apiPost('/cart/clear', {});
  if (res.status === 'success') await loadCart();
}

// ============================================================
// CHECKOUT
// ============================================================
async function checkout() {
  if (!TOKEN) { showAuth(); return; }
  if (!CART || CART.length === 0) { alert('Cart is empty'); return; }
  const total = CART.reduce((s, c) => s + priceNum(c.price), 0);
  if (BALANCE < total) {
    alert(`Insufficient balance!\nBalance: ${fmtMoney(BALANCE)}\nNeeded: ${fmtMoney(total)}`);
    showTab('balance');
    return;
  }
  const res = await apiPost('/orders/checkout', { note: 'CC purchase' });
  if (res.status !== 'success') {
    alert('Checkout failed: ' + (res.message || 'Unknown'));
    return;
  }
  alert('Purchase successful! Check Orders tab for full card details.');
  await fetchBalance();
  await loadCart();
  await loadOrders();
  showTab('orders');
}

// ============================================================
// ORDERS
// ============================================================
async function loadOrders() {
  if (!TOKEN) return;
  try {
    const data = await apiGet('/orders');
    if (data.status === 'success') {
      ORDERS = data.orders || [];
      renderOrders();
    }
  } catch (e) {}
}

function parseCardString(title) {
  const parts = (title || '').split('|');
  if (parts.length >= 9) {
    return {
      name: parts[0] || '-',
      bin: parts[1] || '-',
      brand: parts[2] || '-',
      country: parts[3] || '-',
      level: parts[4] || '-',
      card: parts[5] || '-',
      exp: parts[6] && parts[7] ? `${parts[6]}/${parts[7]}` : '—',
      cvv: parts[8] || '—',
    };
  }
  if (parts.length >= 7) {
    return {
      name: '-', bin: parts[0] || '-', brand: parts[1] || '-',
      country: parts[2] || '-', level: '-',
      card: parts[3] || '-',
      exp: parts[4] && parts[5] ? `${parts[4]}/${parts[5]}` : '—',
      cvv: parts[6] || '—',
    };
  }
  return { name: '-', bin: '-', brand: '-', country: '-', level: '-', card: title || '-', exp: '—', cvv: '—' };
}

function renderOrders() {
  const body = document.getElementById('ordersBody');
  if (!ORDERS || ORDERS.length === 0) {
    body.innerHTML = '<tr><td colspan="9" class="text-center py-10 text-ink-400">No orders yet</td></tr>';
    return;
  }
  let rows = [];
  ORDERS.forEach(o => {
    (o.items || []).forEach(it => {
      const d = parseCardString(it.title || '');
      rows.push(`
        <tr class="row-hover border-b border-ink-50 hover:bg-emerald-50/30">
          <td class="border-r border-ink-50 font-mono text-emerald-600 font-semibold text-[11px]">${escapeHtml(d.card)}</td>
          <td class="border-r border-ink-50 font-mono">${escapeHtml(d.exp)}</td>
          <td class="border-r border-ink-50 font-mono text-rose-600 font-semibold">${escapeHtml(d.cvv)}</td>
          <td class="border-r border-ink-50 text-brand-700 font-semibold">${escapeHtml(d.name)}</td>
          <td class="border-r border-ink-50">${escapeHtml(d.level)}</td>
          <td class="border-r border-ink-50">${escapeHtml(d.country)}</td>
          <td class="border-r border-ink-50 text-ink-500">${escapeHtml(d.brand)}</td>
          <td class="border-r border-ink-50 font-bold text-emerald-600 price-value">${fmtMoney(it.price)}</td>
          <td class="text-ink-500 text-[11px]">${new Date(o.created_at).toLocaleString()}</td>
        </tr>
      `);
    });
  });
  body.innerHTML = rows.join('');
}

// ============================================================
// BALANCE / ADD MONEY
// ============================================================
document.addEventListener('input', (e) => {
  if (e.target.id === 'upiAmount') {
    const amt = parseFloat(e.target.value) || 0;
    const usd = amt / 100;
    const el = document.getElementById('upiEquiv');
    if (el) el.innerHTML = `Equivalent: <span class="font-semibold text-emerald-600">${fmtMoney(usd)}</span>`;
  }
});

function payUPI() {
  const amount = document.getElementById('upiAmount').value;
  const msg = document.getElementById('upiMsg');
  if (!amount || amount <= 0) {
    msg.textContent = 'Enter valid amount';
    msg.className = 'text-[11px] sm:text-[12px] text-center mt-3 text-rose-500';
    return;
  }
  const usd = parseFloat(amount) / 100;
  msg.textContent = `₹${amount} UPI initiated (= ${fmtMoney(usd)}). API placeholder — will be live soon.`;
  msg.className = 'text-[11px] sm:text-[12px] text-center mt-3 text-emerald-600';
}

// ============================================================
// HELPERS
// ============================================================
function escapeHtml(s) {
  if (s === null || s === undefined) return '-';
  return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

// ============================================================
// BOOT
// ============================================================
document.getElementById('binInput').addEventListener('keypress', e => { if (e.key === 'Enter') searchBIN(); });

document.addEventListener('DOMContentLoaded', () => {
  generateCaptcha();
  initApp();
});
</script>
</body>
</html>
"""

# ============================================================
# ROUTES
# ============================================================
@app.route("/", methods=["GET"])
def index():
    html = DASHBOARD_HTML.replace("{{ total_db_count }}", str(TOTAL_DB_COUNT))
    html = html.replace("{{ ecomm_api }}", ECOMM_API)
    return render_template_string(html)

@app.route("/api/gen/<bin_number>", methods=["GET"])
def api_gen(bin_number):
    if not bin_number.isdigit() or len(bin_number) != 6:
        return jsonify({"status": "error", "message": "BIN must be 6 digits"}), 400
    count = bin_to_count(bin_number)
    data = fetch_cards(bin_number, count)
    if not data:
        return jsonify({"status": "error", "message": "API failed"}), 502
    return jsonify(data)

@app.route("/api/explore", methods=["GET"])
def api_explore():
    cards = fetch_mixed_cards(num_bins=4)
    return jsonify({"status": "ok", "count": len(cards), "cards": cards})

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "per_page": PER_PAGE})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
