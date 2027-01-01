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
# LOGIN / SIGNUP LANDING PAGE
# ============================================================
INDEX_HTML = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Sign in — Bclub Shop</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
  *, *::before, *::after { box-sizing: border-box; }
  html, body { margin: 0; padding: 0; }
  body {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    background: #f6f7f9;
    color: #1f2937;
    font-size: 13px;
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
    min-height: 100vh;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 24px 16px;
  }
  .wrap { width: 100%; max-width: 400px; }
  .brand { text-align: center; margin-bottom: 28px; }
  .brand h1 {
    font-size: 22px; font-weight: 700; letter-spacing: -0.01em;
    margin: 0; color: #0f172a;
  }
  .brand p { margin: 4px 0 0; color: #64748b; font-size: 12px; }
  .card {
    background: #fff;
    border: 1px solid #e5e7eb;
    border-radius: 10px;
    padding: 28px 24px 24px;
    box-shadow: 0 1px 2px rgba(15,23,42,.04), 0 4px 12px rgba(15,23,42,.04);
  }
  .card h2 {
    font-size: 15px; font-weight: 600; margin: 0 0 4px; color: #0f172a;
  }
  .card .sub { font-size: 12px; color: #64748b; margin: 0 0 20px; }
  .field { margin-bottom: 14px; }
  .field label {
    display: block; font-size: 12px; font-weight: 500;
    color: #374151; margin-bottom: 5px;
  }
  .field input {
    width: 100%; padding: 9px 11px;
    border: 1px solid #d1d5db; border-radius: 6px;
    font-size: 13px; font-family: inherit; color: #0f172a;
    background: #fff; transition: border-color .15s, box-shadow .15s;
  }
  .field input:focus {
    outline: none; border-color: #6366f1;
    box-shadow: 0 0 0 3px rgba(99,102,241,.12);
  }
  .captcha-row { display: flex; gap: 8px; align-items: stretch; }
  .captcha-q {
    padding: 9px 12px; background: #f3f4f6;
    border: 1px solid #d1d5db; border-radius: 6px;
    font-weight: 600; font-size: 13px; color: #0f172a;
    display: flex; align-items: center; white-space: nowrap;
    user-select: none;
  }
  .captcha-row input { flex: 1; }
  .captcha-refresh {
    padding: 0 10px; background: #f3f4f6;
    border: 1px solid #d1d5db; border-radius: 6px;
    font-size: 13px; cursor: pointer; color: #475569;
    font-family: inherit;
  }
  .captcha-refresh:hover { background: #e5e7eb; }
  .error {
    display: none; font-size: 12px; color: #b91c1c;
    background: #fef2f2; border: 1px solid #fecaca;
    border-radius: 6px; padding: 7px 10px; margin-bottom: 12px;
  }
  .error.show { display: block; }
  .btn {
    width: 100%; padding: 9px 14px; border-radius: 6px;
    font-size: 13px; font-weight: 600; font-family: inherit;
    cursor: pointer; transition: background .15s, border-color .15s;
  }
  .btn-primary {
    background: #4f46e5; color: #fff; border: 1px solid #4f46e5;
  }
  .btn-primary:hover { background: #4338ca; border-color: #4338ca; }
  .btn-ghost {
    background: #fff; color: #374151; border: 1px solid #d1d5db;
  }
  .btn-ghost:hover { background: #f9fafb; }
  .row-between {
    display: flex; justify-content: space-between; align-items: center;
    margin-top: 12px; font-size: 12px;
  }
  .link { color: #4f46e5; text-decoration: none; font-weight: 500; }
  .link:hover { text-decoration: underline; }
  .link-muted { color: #b45309; text-decoration: none; font-weight: 500; }
  .link-muted:hover { text-decoration: underline; }
  .divider {
    position: relative; text-align: center; margin: 18px 0 14px;
  }
  .divider::before {
    content: ""; position: absolute; left: 0; right: 0; top: 50%;
    border-top: 1px solid #e5e7eb;
  }
  .divider span {
    position: relative; background: #fff; padding: 0 8px;
    font-size: 11px; color: #9ca3af; text-transform: uppercase;
    letter-spacing: .04em;
  }
  .footer-note {
    text-align: center; font-size: 11px; color: #9ca3af;
    margin-top: 18px;
  }
  .hidden { display: none !important; }
</style>
</head>
<body>
<div class="wrap">
  <div class="brand">
    <h1>Bclub Shop</h1>
    <p>shopbclub.in</p>
  </div>

  <div class="card">
    <h2 id="authTitle">Sign in</h2>
    <p class="sub" id="authSubtitle">Welcome back</p>

    <!-- Main form -->
    <div id="authMainForm">
      <div class="field">
        <label>Username</label>
        <input id="authUser" type="text" autocomplete="username">
      </div>
      <div class="field">
        <label>Password</label>
        <input id="authPass" type="password" autocomplete="current-password">
      </div>
      <div class="field hidden" id="signupExtra">
        <label>Secondary password (recovery)</label>
        <input id="authSec" type="password" autocomplete="new-password">
      </div>

      <div class="field">
        <label>Security check</label>
        <div class="captcha-row">
          <span class="captcha-q" id="captchaQuestion">5 + 2 = ?</span>
          <input id="captchaInput" type="number" placeholder="Answer">
          <button type="button" class="captcha-refresh" onclick="generateCaptcha()" title="New question">↻</button>
        </div>
      </div>

      <div id="authError" class="error"></div>
      <button onclick="doAuth()" id="authBtn" class="btn btn-primary">Sign in</button>

      <div class="row-between">
        <span style="color:#64748b;">
          <span id="authSwitchText">New here?</span>
          <a href="#" onclick="toggleAuth(event)" id="authSwitchBtn" class="link">Create account</a>
        </span>
        <a href="#" onclick="showForgot(event)" class="link-muted">Forgot password</a>
      </div>

      <div class="divider"><span>or</span></div>
      <button onclick="skipLogin()" class="btn btn-ghost">Continue without signup</button>
    </div>

    <!-- Forgot -->
    <div id="forgotForm" class="hidden">
      <div class="field">
        <label>Username</label>
        <input id="forgotUser" type="text">
      </div>
      <div class="field">
        <label>Secondary password</label>
        <input id="forgotSec" type="password">
      </div>
      <div class="field">
        <label>New password</label>
        <input id="forgotNewPass" type="password">
      </div>
      <div id="forgotError" class="error"></div>
      <button onclick="doForgot()" class="btn btn-primary" style="background:#b45309;border-color:#b45309;">Reset password</button>
      <div style="text-align:center;margin-top:12px;">
        <a href="#" onclick="backToLogin(event)" class="link">← Back to sign in</a>
      </div>
    </div>
  </div>

  <p class="footer-note">By continuing you agree to the shop rules.</p>
</div>

<script>
const ECOMM = "{{ ecomm_api }}";

let captchaAnswer = 0;
function generateCaptcha() {
  const a = Math.floor(Math.random() * 10) + 1;
  const b = Math.floor(Math.random() * 10) + 1;
  captchaAnswer = a + b;
  document.getElementById('captchaQuestion').textContent = a + ' + ' + b + ' = ?';
}

function skipLogin() {
  localStorage.setItem('guest_mode', '1');
  window.location.href = '/shop';
}

let authMode = 'login';
function toggleAuth(e) {
  e.preventDefault();
  authMode = authMode === 'login' ? 'signup' : 'login';
  const isLogin = authMode === 'login';
  document.getElementById('authTitle').textContent = isLogin ? 'Sign in' : 'Create account';
  document.getElementById('authSubtitle').textContent = isLogin ? 'Welcome back' : 'Create your account';
  document.getElementById('authBtn').textContent = isLogin ? 'Sign in' : 'Create account';
  document.getElementById('authSwitchText').textContent = isLogin ? 'New here?' : 'Already registered?';
  document.getElementById('authSwitchBtn').textContent = isLogin ? 'Create account' : 'Sign in';
  document.getElementById('signupExtra').classList.toggle('hidden', isLogin);
  document.getElementById('authError').classList.remove('show');
  generateCaptcha();
}

async function doAuth() {
  const username = document.getElementById('authUser').value.trim();
  const password = document.getElementById('authPass').value.trim();
  const sec = document.getElementById('authSec').value.trim();
  const captchaInput = document.getElementById('captchaInput').value.trim();
  const errEl = document.getElementById('authError');
  errEl.classList.remove('show');

  if (!username || !password) {
    errEl.textContent = 'Username and password are required.';
    errEl.classList.add('show');
    return;
  }
  if (parseInt(captchaInput) !== captchaAnswer) {
    errEl.textContent = 'Incorrect security answer. Try again.';
    errEl.classList.add('show');
    generateCaptcha();
    return;
  }

  const url = authMode === 'login' ? ECOMM + '/auth/login' : ECOMM + '/auth/signup';
  const body = authMode === 'login'
    ? { username, password }
    : { username, password, secondary_password: sec, name: username };

  try {
    const res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    });
    const data = await res.json();
    if (data.status !== 'success') {
      errEl.textContent = data.message || 'Something went wrong.';
      errEl.classList.add('show');
      generateCaptcha();
      return;
    }
    localStorage.setItem('token', data.token);
    localStorage.setItem('username', data.user.username);
    localStorage.setItem('user_name', data.user.name || data.user.username);
    localStorage.setItem('last_visit', new Date().toISOString());
    localStorage.removeItem('guest_mode');
    window.location.href = '/shop';
  } catch (e) {
    errEl.textContent = 'Network error. Please try again.';
    errEl.classList.add('show');
  }
}

function showForgot(e) {
  e.preventDefault();
  document.getElementById('authMainForm').classList.add('hidden');
  document.getElementById('forgotForm').classList.remove('hidden');
  document.getElementById('authTitle').textContent = 'Reset password';
  document.getElementById('authSubtitle').textContent = 'Verify your identity';
  document.getElementById('forgotError').classList.remove('show');
}

function backToLogin(e) {
  e.preventDefault();
  document.getElementById('forgotForm').classList.add('hidden');
  document.getElementById('authMainForm').classList.remove('hidden');
  const isLogin = authMode === 'login';
  document.getElementById('authTitle').textContent = isLogin ? 'Sign in' : 'Create account';
  document.getElementById('authSubtitle').textContent = isLogin ? 'Welcome back' : 'Create your account';
  generateCaptcha();
}

async function doForgot() {
  const user = document.getElementById('forgotUser').value.trim();
  const sec = document.getElementById('forgotSec').value.trim();
  const newPass = document.getElementById('forgotNewPass').value.trim();
  const errEl = document.getElementById('forgotError');
  errEl.classList.remove('show');

  if (!user || !sec || !newPass) {
    errEl.textContent = 'All fields are required.';
    errEl.classList.add('show');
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
      errEl.textContent = data.message || 'Reset failed.';
      errEl.classList.add('show');
      return;
    }
    alert('Password reset successful. You can now sign in.');
    backToLogin({ preventDefault: () => {} });
  } catch (e) {
    errEl.textContent = 'Network error. Please try again.';
    errEl.classList.add('show');
  }
}

document.addEventListener('DOMContentLoaded', () => {
  generateCaptcha();
  if (localStorage.getItem('token')) window.location.href = '/shop';
});
</script>
</body>
</html>
"""

# ============================================================
# DASHBOARD HTML
# ============================================================
DASHBOARD_HTML = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Bclub Shop</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
  *, *::before, *::after { box-sizing: border-box; }
  html, body { margin: 0; padding: 0; }
  body {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    background: #f6f7f9;
    color: #1f2937;
    font-size: 13px;
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
    min-height: 100vh;
  }
  .mono { font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; }
  .hidden { display: none !important; }

  /* Header */
  header {
    background: #fff;
    border-bottom: 1px solid #e5e7eb;
    position: sticky; top: 0; z-index: 30;
  }
  .header-inner {
    max-width: 1160px; margin: 0 auto;
    padding: 14px 20px;
    display: flex; align-items: center; justify-content: space-between;
    gap: 16px;
  }
  .brand h1 {
    font-size: 16px; font-weight: 700; margin: 0;
    color: #0f172a; letter-spacing: -0.01em;
  }
  .brand p { font-size: 11px; color: #64748b; margin: 2px 0 0; }
  .header-right { display: flex; align-items: center; gap: 10px; }
  .balance-chip {
    display: flex; flex-direction: column; align-items: flex-end;
    padding: 6px 12px; background: #f9fafb; border: 1px solid #e5e7eb;
    border-radius: 8px; cursor: pointer; transition: background .15s;
    font-family: inherit;
  }
  .balance-chip:hover { background: #f3f4f6; }
  .balance-chip .lbl { font-size: 10px; color: #64748b; text-transform: uppercase; letter-spacing: .04em; }
  .balance-chip .val { font-size: 15px; font-weight: 700; color: #059669; font-variant-numeric: tabular-nums; }
  .auth-btn {
    padding: 8px 14px; border-radius: 6px;
    background: #fff; border: 1px solid #d1d5db;
    font-size: 12px; font-weight: 500; color: #374151;
    cursor: pointer; font-family: inherit;
    transition: background .15s;
  }
  .auth-btn:hover { background: #f9fafb; }

  /* Nav */
  nav {
    background: #fff;
    border-bottom: 1px solid #e5e7eb;
    position: sticky; top: 57px; z-index: 20;
  }
  .nav-inner {
    max-width: 1160px; margin: 0 auto; padding: 0 20px;
    display: flex; gap: 4px; overflow-x: auto;
  }
  .nav-inner::-webkit-scrollbar { display: none; }
  .nav-tab {
    padding: 12px 14px;
    font-size: 13px; font-weight: 500;
    color: #64748b;
    border-bottom: 2px solid transparent;
    cursor: pointer;
    white-space: nowrap;
    transition: color .15s, border-color .15s;
    background: transparent; border-top: none; border-left: none; border-right: none;
    font-family: inherit;
  }
  .nav-tab:hover { color: #0f172a; }
  .nav-tab.active { color: #4f46e5; border-bottom-color: #4f46e5; }

  /* Main */
  main {
    max-width: 1160px; margin: 0 auto;
    padding: 24px 20px 48px;
  }
  .page { display: block; }
  .page.hidden { display: none; }

  /* Cards */
  .card {
    background: #fff;
    border: 1px solid #e5e7eb;
    border-radius: 10px;
    overflow: hidden;
  }
  .card + .card { margin-top: 16px; }
  .card-head {
    padding: 16px 20px;
    border-bottom: 1px solid #f1f5f9;
    display: flex; align-items: center; justify-content: space-between;
    gap: 12px;
  }
  .card-head h2 {
    font-size: 14px; font-weight: 600; margin: 0; color: #0f172a;
  }
  .card-head p { font-size: 12px; color: #64748b; margin: 2px 0 0; }
  .card-body { padding: 16px 20px; }
  .card-body.tight { padding: 0; }

  /* Stats row */
  .stats-grid {
    display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px;
  }
  .stat {
    background: #f9fafb; border: 1px solid #f1f5f9;
    border-radius: 8px; padding: 12px 14px;
  }
  .stat .lbl { font-size: 11px; color: #64748b; text-transform: uppercase; letter-spacing: .03em; }
  .stat .val { font-size: 14px; font-weight: 600; color: #0f172a; margin-top: 3px; font-variant-numeric: tabular-nums; }
  .stat .val.green { color: #059669; }
  .stat .val.red { color: #dc2626; }

  /* Form row */
  .form-row {
    display: flex; gap: 10px; align-items: stretch;
  }
  .form-row input {
    flex: 1; padding: 9px 12px;
    border: 1px solid #d1d5db; border-radius: 6px;
    font-size: 13px; font-family: inherit; color: #0f172a;
    background: #fff; transition: border-color .15s, box-shadow .15s;
  }
  .form-row input:focus {
    outline: none; border-color: #6366f1;
    box-shadow: 0 0 0 3px rgba(99,102,241,.12);
  }
  .btn {
    padding: 9px 16px; border-radius: 6px;
    font-size: 13px; font-weight: 500; font-family: inherit;
    cursor: pointer; transition: background .15s, border-color .15s;
    white-space: nowrap;
  }
  .btn-primary {
    background: #4f46e5; color: #fff; border: 1px solid #4f46e5;
  }
  .btn-primary:hover { background: #4338ca; border-color: #4338ca; }
  .btn-ghost {
    background: #fff; color: #374151; border: 1px solid #d1d5db;
  }
  .btn-ghost:hover { background: #f9fafb; }
  .btn-danger {
    background: #fff; color: #dc2626; border: 1px solid #fecaca;
  }
  .btn-danger:hover { background: #fef2f2; }
  .btn-sm { padding: 5px 10px; font-size: 12px; }
  .btn:disabled { opacity: .45; cursor: not-allowed; }

  /* Table */
  .table-wrap { overflow-x: auto; }
  table {
    width: 100%; border-collapse: collapse;
    font-size: 12px;
  }
  thead th {
    text-align: left; padding: 10px 16px;
    background: #f9fafb;
    font-weight: 600; font-size: 11px;
    color: #64748b; text-transform: uppercase; letter-spacing: .03em;
    border-bottom: 1px solid #e5e7eb;
    white-space: nowrap;
  }
  tbody td {
    padding: 11px 16px;
    border-bottom: 1px solid #f1f5f9;
    color: #374151;
    white-space: nowrap;
  }
  tbody tr:last-child td { border-bottom: none; }
  tbody tr:hover { background: #fafbfc; }
  .cell-mono { font-family: 'JetBrains Mono', ui-monospace, monospace; font-size: 12px; }
  .cell-name { color: #4f46e5; font-weight: 500; }
  .cell-price { color: #059669; font-weight: 600; font-variant-numeric: tabular-nums; }
  .cell-muted { color: #94a3b8; }
  .cell-green { color: #059669; font-weight: 600; }
  .cell-red { color: #dc2626; font-weight: 600; }
  .empty {
    text-align: center; padding: 40px 16px;
    color: #94a3b8; font-size: 12px;
  }

  /* Pagination */
  .pagination {
    display: flex; justify-content: space-between; align-items: center;
    padding: 12px 20px; border-top: 1px solid #f1f5f9;
    background: #f9fafb;
  }
  .pagination .info { font-size: 12px; color: #64748b; }
  .pagination .btns { display: flex; gap: 6px; }

  /* Stats bar */
  .banner {
    background: #eef2ff; border: 1px solid #e0e7ff;
    border-radius: 8px; padding: 10px 14px;
    font-size: 12px; color: #3730a3;
    margin-bottom: 16px;
  }
  .banner b { color: #312e81; }

  /* Grids */
  .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }

  /* Balance cards */
  .pay-card {
    background: #fff; border: 1px solid #e5e7eb; border-radius: 10px;
    padding: 20px;
  }
  .pay-card h3 {
    font-size: 14px; font-weight: 600; margin: 0 0 4px; color: #0f172a;
  }
  .pay-card .desc { font-size: 12px; color: #64748b; margin: 0 0 16px; }
  .pay-card .rate {
    background: #f9fafb; border: 1px solid #f1f5f9;
    padding: 8px 12px; border-radius: 6px;
    font-size: 12px; color: #475569; margin-bottom: 14px;
  }
  .pay-card .rate b { color: #0f172a; }
  .pay-card label { font-size: 12px; color: #374151; font-weight: 500; display: block; margin-bottom: 5px; }
  .pay-card input {
    width: 100%; padding: 9px 12px;
    border: 1px solid #d1d5db; border-radius: 6px;
    font-size: 13px; font-family: inherit; color: #0f172a;
    background: #fff; margin-bottom: 8px;
    transition: border-color .15s, box-shadow .15s;
  }
  .pay-card input:focus {
    outline: none; border-color: #6366f1;
    box-shadow: 0 0 0 3px rgba(99,102,241,.12);
  }
  .pay-card .equiv { font-size: 12px; color: #64748b; margin: 0 0 14px; }
  .pay-card .equiv b { color: #059669; }
  .pay-card .msg { font-size: 12px; text-align: center; margin-top: 12px; }
  .pay-card .msg.ok { color: #059669; }
  .pay-card .msg.err { color: #dc2626; }
  .addr {
    background: #f9fafb; border: 1px solid #f1f5f9;
    border-radius: 6px; padding: 9px 12px;
    font-family: 'JetBrains Mono', ui-monospace, monospace;
    font-size: 11px; color: #475569;
    word-break: break-all;
  }
  .addr-lbl { font-size: 12px; font-weight: 500; color: #374151; margin: 14px 0 6px; }
  .qr {
    width: 140px; height: 140px; margin: 12px auto 0;
    background: #f9fafb; border: 1px solid #f1f5f9; border-radius: 6px;
    display: flex; align-items: center; justify-content: center;
    overflow: hidden;
  }
  .qr img { width: 100%; height: 100%; object-fit: contain; }
  .qr .fallback { font-size: 11px; color: #94a3b8; }

  /* Rules */
  .rules-wrap { max-width: 820px; margin: 0 auto; }
  .rules-section { margin-bottom: 24px; }
  .rules-section h3 {
    font-size: 13px; font-weight: 600; color: #b91c1c; margin: 0 0 8px;
  }
  .rules-section ol {
    margin: 0; padding-left: 20px; color: #374151;
    font-size: 13px; line-height: 1.7;
  }
  .rules-section li { margin-bottom: 4px; }
  .rules-foot {
    text-align: center; font-size: 12px; font-weight: 600;
    color: #b91c1c; padding-top: 16px; border-top: 1px solid #f1f5f9;
  }

  /* Settings */
  .settings-wrap { max-width: 420px; }
  .settings-wrap .field { margin-bottom: 14px; }
  .settings-wrap label { font-size: 12px; color: #374151; font-weight: 500; display: block; margin-bottom: 5px; }
  .settings-wrap input {
    width: 100%; padding: 9px 12px;
    border: 1px solid #d1d5db; border-radius: 6px;
    font-size: 13px; font-family: inherit; color: #0f172a;
    background: #fff; transition: border-color .15s, box-shadow .15s;
  }
  .settings-wrap input:focus {
    outline: none; border-color: #6366f1;
    box-shadow: 0 0 0 3px rgba(99,102,241,.12);
  }
  .msg { display: none; font-size: 12px; text-align: center; padding: 8px 10px; border-radius: 6px; margin-bottom: 12px; }
  .msg.show { display: block; }
  .msg.ok { background: #ecfdf5; color: #047857; border: 1px solid #a7f3d0; }
  .msg.err { background: #fef2f2; color: #b91c1c; border: 1px solid #fecaca; }

  @media (max-width: 820px) {
    .stats-grid { grid-template-columns: repeat(2, 1fr); }
    .grid-2 { grid-template-columns: 1fr; }
    .header-inner { padding: 12px 16px; }
    .nav-inner { padding: 0 16px; }
    main { padding: 16px 16px 40px; }
    .card-head { padding: 14px 16px; }
    .card-body { padding: 14px 16px; }
    thead th, tbody td { padding: 9px 12px; }
  }
  @media (max-width: 480px) {
    .form-row { flex-direction: column; }
    .form-row .btn { width: 100%; }
    .brand p { display: none; }
  }
</style>
</head>
<body>

<header>
  <div class="header-inner">
    <div class="brand">
      <h1>Bclub Shop</h1>
      <p>shopbclub.in</p>
    </div>
    <div class="header-right">
      <button class="balance-chip" onclick="showTab('balance')">
        <span class="lbl">Balance</span>
        <span class="val" id="balanceBtn">$0.00</span>
      </button>
      <button id="headerAuthBtn" class="auth-btn" onclick="handleHeaderAuth()">Sign in</button>
    </div>
  </div>
</header>

<nav>
  <div class="nav-inner">
    <button class="nav-tab" data-tab="home" onclick="showTab('home')">Home</button>
    <button class="nav-tab" data-tab="cart" onclick="showTab('cart')">Cart <span id="cartCount" style="color:#4f46e5;font-weight:600;"></span></button>
    <button class="nav-tab" data-tab="orders" onclick="showTab('orders')">Orders</button>
    <button class="nav-tab" data-tab="balance" onclick="showTab('balance')">Add money</button>
    <button class="nav-tab" data-tab="rules" onclick="showTab('rules')">Rules</button>
    <button class="nav-tab" data-tab="settings" onclick="showTab('settings')">Settings</button>
  </div>
</nav>

<main>

  <!-- HOME -->
  <section id="page-home" class="page">
    <div class="card">
      <div class="card-body">
        <div class="stats-grid">
          <div class="stat">
            <div class="lbl">Account</div>
            <div class="val" id="userName">Guest</div>
          </div>
          <div class="stat">
            <div class="lbl">Balance</div>
            <div class="val green" id="balanceInfo">$0.00</div>
          </div>
          <div class="stat">
            <div class="lbl">Last visit</div>
            <div class="val" id="lastVisit" style="font-size:12px;font-weight:500;">—</div>
          </div>
          <div class="stat">
            <div class="lbl">Session</div>
            <div class="val red" id="logoutTimer">120 min</div>
          </div>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-body">
        <div class="form-row">
          <input id="binInput" type="text" placeholder="Enter 6-digit BIN (e.g. 521069)" maxlength="6">
          <button class="btn btn-primary" onclick="searchBIN()">Search</button>
        </div>
      </div>
    </div>

    <div id="statsBar" class="banner hidden"></div>

    <div class="card">
      <div class="card-body tight">
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>BIN</th>
                <th>Type</th>
                <th>Subtype</th>
                <th>Expiry</th>
                <th>Name</th>
                <th>Country</th>
                <th>Bank</th>
                <th>Price</th>
                <th></th>
              </tr>
            </thead>
            <tbody id="cardsBody">
              <tr><td colspan="9" class="empty">Loading cards…</td></tr>
            </tbody>
          </table>
        </div>
        <div class="pagination">
          <div class="info" id="pageInfo">Page 1</div>
          <div class="btns">
            <button id="prevBtn" class="btn btn-ghost btn-sm" onclick="prevPage()">Previous</button>
            <button id="nextBtn" class="btn btn-primary btn-sm" onclick="nextPage()">Next</button>
          </div>
        </div>
      </div>
    </div>
  </section>

  <!-- CART -->
  <section id="page-cart" class="page hidden">
    <div class="card">
      <div class="card-head">
        <div>
          <h2>Cart</h2>
          <p>Cards you've selected for purchase</p>
        </div>
        <button class="btn btn-danger btn-sm" onclick="clearCart()">Clear all</button>
      </div>
      <div class="card-body tight">
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Card</th>
                <th>Name</th>
                <th>Price</th>
                <th></th>
              </tr>
            </thead>
            <tbody id="cartBody">
              <tr><td colspan="4" class="empty">Your cart is empty.</td></tr>
            </tbody>
          </table>
        </div>
        <div class="pagination">
          <div class="info">Total: <b id="cartTotal" style="color:#059669;">$0.00</b></div>
          <div class="btns">
            <button class="btn btn-primary" onclick="checkout()">Checkout</button>
          </div>
        </div>
      </div>
    </div>
  </section>

  <!-- ORDERS -->
  <section id="page-orders" class="page hidden">
    <div class="card">
      <div class="card-head">
        <div>
          <h2>Orders</h2>
          <p>Your purchased cards with full details</p>
        </div>
      </div>
      <div class="card-body tight">
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Card</th>
                <th>Expiry</th>
                <th>CVV</th>
                <th>Name</th>
                <th>Type</th>
                <th>Country</th>
                <th>Bank</th>
                <th>Price</th>
                <th>Date</th>
              </tr>
            </thead>
            <tbody id="ordersBody">
              <tr><td colspan="9" class="empty">No orders yet.</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </section>

  <!-- BALANCE -->
  <section id="page-balance" class="page hidden">
    <div class="grid-2">
      <div class="pay-card">
        <h3>Add via UPI</h3>
        <p class="desc">Instant balance top-up</p>
        <div class="rate">Rate: <b>100₹ = $1.00</b></div>
        <label>Amount (₹)</label>
        <input id="upiAmount" type="number" placeholder="Enter amount in ₹">
        <p class="equiv">Equivalent: <b id="upiEquiv">$0.00</b></p>
        <button class="btn btn-primary" style="width:100%;" onclick="payUPI()">Pay via UPI</button>
        <p id="upiMsg" class="msg"></p>
      </div>
      <div class="pay-card">
        <h3>Add via Crypto</h3>
        <p class="desc">BTC or USDT (TRC20)</p>
        <div class="addr-lbl">BTC address</div>
        <div class="addr">bc1qefyxyntex05ratgjkcv8kq7crpc38h9gj8f8s7</div>
        <div class="qr">
          <img src="/static/crypto.png" alt="BTC QR" onerror="this.style.display='none'; this.parentElement.innerHTML='<span class=&quot;fallback&quot;>QR not available</span>'">
        </div>
        <div class="addr-lbl">USDT (TRC20) address</div>
        <div class="addr">0x6a656567FC13E44aa9933262ef3cE27Bc62b1473</div>
        <div class="qr">
          <img src="/static/usdt.png" alt="USDT QR" onerror="this.style.display='none'; this.parentElement.innerHTML='<span class=&quot;fallback&quot;>QR not available</span>'">
        </div>
      </div>
    </div>
  </section>

  <!-- RULES -->
  <section id="page-rules" class="page hidden">
    <div class="card rules-wrap">
      <div class="card-body">
        <h2 style="font-size:16px;margin:0 0 20px;color:#0f172a;">Shop Rules &amp; Disclaimer</h2>

        <div class="rules-section">
          <h3>Disclaimer</h3>
          <ol>
            <li>When You Register in our Shop please READ the Fucking damn "RULES" if u Broke one of the rules u will lose your Balance and you will get banned too!</li>
            <li>If u have Registered in our Shop that means u have accepted all of our Rules!</li>
            <li>The Owners of this SHOP will take NO responsibility for the way you use the Informations on this SHOP</li>
            <li>Please if u do not accept one of our RULES just go fucking away...</li>
          </ol>
        </div>
        <div class="rules-section">
          <h3>Refunding Accounts / Stuff / Tutorials Rules</h3>
          <ol>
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
        <div class="rules-section">
          <h3>CreditCard Refunding Rules</h3>
          <ol>
            <li>After u bought a Card u can "Check" in your Cards Page.</li>
            <li>You have only 10 minutes to use a checker, if u do not click Check after 10 minutes gone u cant get refund.</li>
            <li>Refunds for Cards are AUTOMATICLY so if u check it and get message "REFUNDS" that means u have been REFUNDED 100% AUTOMATICLY.</li>
            <li>To Check Card u will be charged with 0.30$.</li>
          </ol>
        </div>
        <div class="rules-section">
          <h3>Reseller Rules</h3>
          <ol>
            <li>We do not Accept RDP that logins works but desktop its with locked password or RDP working but Chrome &amp; Mozilla not opening</li>
            <li>We do not Accept Shells example "Shells upload/unzip" we automaticly delete or Refund you 100% What we Need its "SHELL WITH UPLOAD/UNZIP AND DELIVERD TOO"</li>
            <li>We do not Accept Mailers saying its VALIDDD check the HTTP but the deliverd to mail its we will refund client and u will loose your Reseller Access</li>
            <li>We do not Accept Uploading EMAIL-PASS OR LEADS OR RDP BULK OR SHELLS BULK WHATEVER with sendspace link or speedshare link JUST NOTEPAD.CC &amp; SOME OTHERS LIKE NOTEPAD</li>
            <li>We do not Accept Resellers uploading their own tools with adverdsing his yahoo or icq in Mailers or Shells permenent banned i guaranted that.</li>
            <li>We preffer every tools to be specific not Duplicated u will get banned also we do not preffer Shells / Mailers / Ftp / cPanels Same Servers!</li>
          </ol>
          <p style="margin-top:8px;font-weight:600;color:#1f2937;">Dear Resellers if u broke one of these Rules u will get banned!</p>
        </div>
        <div class="rules-section">
          <h3>Payment</h3>
          <ol>
            <li>You must transfer exact amount while you are making payment or u will lose money and we will not receive any money from you!</li>
            <li>We do not re-charge anyone - So we only Refunds for your Bad Accounts/Stuff!</li>
            <li>Minimum to add balance its 10.00$</li>
          </ol>
        </div>
        <div class="rules-section">
          <h3>Support Rules</h3>
          <ol>
            <li>Do not use Insulting words and do not use prejudicious words like "SCAM" RIP " YOU HAVE RIPPED ME bla bla bla</li>
            <li>Do not create multiply ticket for just 1 case wait 24 hours till Support fix that issue for you</li>
          </ol>
        </div>
        <div class="rules-foot">IF ANYONE BROKE THESE RULES IT WILL GET PERMANENT BANNED I GUARANTED THAT! THINK TWICE BEFORE YOU DO SOMETHING</div>
      </div>
    </div>
  </section>

  <!-- SETTINGS -->
  <section id="page-settings" class="page hidden">
    <div class="card settings-wrap">
      <div class="card-head">
        <div>
          <h2>Account settings</h2>
          <p>Update your password</p>
        </div>
      </div>
      <div class="card-body">
        <div id="settingsMsg" class="msg"></div>
        <div class="field">
          <label>Current password</label>
          <input id="settingsOldPass" type="password" placeholder="Enter current password">
        </div>
        <div class="field">
          <label>New password</label>
          <input id="settingsNewPass" type="password" placeholder="Enter new password">
        </div>
        <div class="field">
          <label>Confirm new password</label>
          <input id="settingsConfirmPass" type="password" placeholder="Confirm new password">
        </div>
        <button class="btn btn-primary" style="width:100%;" onclick="changePassword()">Update password</button>
      </div>
    </div>
  </section>

</main>

<script>
// ============================================================
// STATE
// ============================================================
let TOKEN = localStorage.getItem('token') || '';
let GUEST = localStorage.getItem('guest_mode') === '1';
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
function escapeHtml(s) {
  if (s === null || s === undefined) return '-';
  return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

// ============================================================
// SESSION TIMER
// ============================================================
let logoutMinutes = 120;
function updateTimerDisplay() {
  const el = document.getElementById('logoutTimer');
  if (el) el.textContent = logoutMinutes + ' min';
}
updateTimerDisplay();
setInterval(() => {
  if (logoutMinutes > 0) {
    logoutMinutes--;
    updateTimerDisplay();
    if (logoutMinutes === 0 && TOKEN) logout();
  }
}, 60000);

// ============================================================
// HEADER AUTH
// ============================================================
function handleHeaderAuth() {
  if (TOKEN) logout();
  else window.location.href = '/';
}
function updateHeaderAuthBtn() {
  const btn = document.getElementById('headerAuthBtn');
  if (btn) btn.textContent = TOKEN ? 'Sign out' : 'Sign in';
}
function logout() {
  TOKEN = ''; USERNAME = ''; USER_NAME = ''; GUEST = false;
  localStorage.removeItem('token');
  localStorage.removeItem('username');
  localStorage.removeItem('user_name');
  localStorage.removeItem('guest_mode');
  CART = []; ORDERS = [];
  window.location.href = '/';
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
  if (!TOKEN && !GUEST) {
    window.location.href = '/';
    return;
  }
  updateHeaderAuthBtn();
  document.getElementById('userName').textContent = TOKEN ? (USER_NAME || USERNAME || 'User') : 'Guest';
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
  if (!TOKEN && name !== 'home' && name !== 'rules') {
    window.location.href = '/';
    return;
  }
  document.querySelectorAll('.page').forEach(el => el.classList.add('hidden'));
  const target = document.getElementById('page-' + name);
  if (target) target.classList.remove('hidden');
  document.querySelectorAll('.nav-tab').forEach(el => {
    el.classList.toggle('active', el.dataset.tab === name);
  });
  if (name === 'balance') fetchBalance();
}

// ============================================================
// SETTINGS
// ============================================================
async function changePassword() {
  const oldPass = document.getElementById('settingsOldPass').value.trim();
  const newPass = document.getElementById('settingsNewPass').value.trim();
  const confirmPass = document.getElementById('settingsConfirmPass').value.trim();
  const msgEl = document.getElementById('settingsMsg');
  msgEl.className = 'msg';
  msgEl.textContent = '';

  if (!oldPass || !newPass || !confirmPass) {
    msgEl.textContent = 'All fields are required.';
    msgEl.classList.add('show', 'err');
    return;
  }
  if (newPass !== confirmPass) {
    msgEl.textContent = 'New password and confirmation do not match.';
    msgEl.classList.add('show', 'err');
    return;
  }
  if (newPass.length < 4) {
    msgEl.textContent = 'Password must be at least 4 characters.';
    msgEl.classList.add('show', 'err');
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
      msgEl.textContent = data.message || 'Password change failed.';
      msgEl.classList.add('show', 'err');
      return;
    }
    msgEl.textContent = 'Password updated successfully.';
    msgEl.classList.add('show', 'ok');
    document.getElementById('settingsOldPass').value = '';
    document.getElementById('settingsNewPass').value = '';
    document.getElementById('settingsConfirmPass').value = '';
  } catch (e) {
    msgEl.textContent = 'Network error. Please try again.';
    msgEl.classList.add('show', 'err');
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
    body.innerHTML = '<tr><td colspan="9" class="empty">No cards found.</td></tr>';
    return;
  }
  body.innerHTML = slice.map(c => `
    <tr>
      <td class="cell-mono">${escapeHtml(c.bin)}</td>
      <td>${escapeHtml(c.type || '-')}</td>
      <td>${escapeHtml(c.level || '-')}</td>
      <td class="cell-mono">${escapeHtml(c.exp_month)}/${escapeHtml(c.exp_year)}</td>
      <td class="cell-name">${escapeHtml(c.name)}</td>
      <td>${escapeHtml(c.country_name || c.country || '-')}</td>
      <td class="cell-muted">${escapeHtml((c.bank || '-').substring(0, 18))}</td>
      <td class="cell-price">${escapeHtml(c.price)}</td>
      <td><button class="btn btn-ghost btn-sm" onclick='addToCart(${JSON.stringify(JSON.stringify(c))})'>Add</button></td>
    </tr>
  `).join('');
  document.getElementById('pageInfo').textContent = `Page ${currentPage} of ${totalPages}`;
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
function prevPage() {
  if (currentPage > 1) { currentPage--; renderPage(); }
}

async function loadMoreCards() {
  if (isLoadingMore) return;
  isLoadingMore = true;
  const btn = document.getElementById('nextBtn');
  const orig = btn.textContent;
  btn.textContent = 'Loading…';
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
      sb.innerHTML = `BINs: <b>${ub.length}</b> · ${ub.slice(0, 5).join(', ')}${ub.length > 5 ? '…' : ''} · Total: <b>${allCards.length}</b>`;
    }
  } catch (e) {} finally {
    isLoadingMore = false;
    btn.textContent = orig;
    btn.disabled = false;
  }
}

async function loadCards(bin) {
  const body = document.getElementById('cardsBody');
  body.innerHTML = '<tr><td colspan="9" class="empty">Loading cards…</td></tr>';
  try {
    const res = await fetch('/api/gen/' + bin);
    const data = await res.json();
    if (data.status !== 'ok' || !data.cards || data.cards.length === 0) {
      body.innerHTML = '<tr><td colspan="9" class="empty">No cards found for this BIN.</td></tr>';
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
    body.innerHTML = '<tr><td colspan="9" class="empty">Failed to load cards.</td></tr>';
  }
}

async function loadMixedCards() {
  const body = document.getElementById('cardsBody');
  body.innerHTML = '<tr><td colspan="9" class="empty">Loading cards…</td></tr>';
  try {
    const res = await fetch('/api/explore');
    const data = await res.json();
    if (data.status !== 'ok' || !data.cards || data.cards.length === 0) {
      body.innerHTML = '<tr><td colspan="9" class="empty">Could not load cards.</td></tr>';
      return;
    }
    allCards = data.cards;
    currentPage = 1;
    totalPages = Math.max(1, Math.ceil(allCards.length / PER_PAGE));
    document.getElementById('binInput').value = '';
    const sb = document.getElementById('statsBar');
    sb.classList.remove('hidden');
    const ub = [...new Set(allCards.map(c => c.bin))];
    sb.innerHTML = `BINs: <b>${ub.length}</b> · ${ub.slice(0, 5).join(', ')}${ub.length > 5 ? '…' : ''} · Total: <b>${allCards.length}</b>`;
    renderPage();
  } catch (e) {
    body.innerHTML = '<tr><td colspan="9" class="empty">Failed to load cards.</td></tr>';
  }
}

async function searchBIN() {
  const bin = document.getElementById('binInput').value.trim();
  if (!/^\d{6}$/.test(bin)) { alert('BIN must be 6 digits.'); return; }
  await loadCards(bin);
}

// ============================================================
// CART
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
  if (!TOKEN) { window.location.href = '/'; return; }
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
  const el = document.getElementById('cartCount');
  if (el) el.textContent = CART.length > 0 ? '(' + CART.length + ')' : '';
}
function renderCart() {
  const body = document.getElementById('cartBody');
  if (!CART || CART.length === 0) {
    body.innerHTML = '<tr><td colspan="4" class="empty">Your cart is empty.</td></tr>';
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
      <tr>
        <td class="cell-mono">${escapeHtml(masked)}</td>
        <td class="cell-name">${escapeHtml(cardName)}</td>
        <td class="cell-price">${fmtMoney(price)}</td>
        <td><button class="btn btn-danger btn-sm" onclick="removeFromCart('${escapeHtml(c.product_id)}')">Remove</button></td>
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
  if (!confirm('Clear your cart?')) return;
  const res = await apiPost('/cart/clear', {});
  if (res.status === 'success') await loadCart();
}

// ============================================================
// CHECKOUT
// ============================================================
async function checkout() {
  if (!TOKEN) { window.location.href = '/'; return; }
  if (!CART || CART.length === 0) { alert('Your cart is empty.'); return; }
  const total = CART.reduce((s, c) => s + priceNum(c.price), 0);
  if (BALANCE < total) {
    alert(`Insufficient balance.\nBalance: ${fmtMoney(BALANCE)}\nNeeded: ${fmtMoney(total)}`);
    showTab('balance');
    return;
  }
  const res = await apiPost('/orders/checkout', { note: 'CC purchase' });
  if (res.status !== 'success') {
    alert('Checkout failed: ' + (res.message || 'Unknown'));
    return;
  }
  alert('Purchase successful. See Orders tab for full card details.');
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
      name: parts[0] || '-', bin: parts[1] || '-', brand: parts[2] || '-',
      country: parts[3] || '-', level: parts[4] || '-', card: parts[5] || '-',
      exp: parts[6] && parts[7] ? `${parts[6]}/${parts[7]}` : '—',
      cvv: parts[8] || '—'
    };
  }
  if (parts.length >= 7) {
    return {
      name: '-', bin: parts[0] || '-', brand: parts[1] || '-',
      country: parts[2] || '-', level: '-', card: parts[3] || '-',
      exp: parts[4] && parts[5] ? `${parts[4]}/${parts[5]}` : '—',
      cvv: parts[6] || '—'
    };
  }
  return { name: '-', bin: '-', brand: '-', country: '-', level: '-', card: title || '-', exp: '—', cvv: '—' };
}
function renderOrders() {
  const body = document.getElementById('ordersBody');
  if (!ORDERS || ORDERS.length === 0) {
    body.innerHTML = '<tr><td colspan="9" class="empty">No orders yet.</td></tr>';
    return;
  }
  let rows = [];
  ORDERS.forEach(o => {
    (o.items || []).forEach(it => {
      const d = parseCardString(it.title || '');
      rows.push(`
        <tr>
          <td class="cell-mono cell-green">${escapeHtml(d.card)}</td>
          <td class="cell-mono">${escapeHtml(d.exp)}</td>
          <td class="cell-mono cell-red">${escapeHtml(d.cvv)}</td>
          <td class="cell-name">${escapeHtml(d.name)}</td>
          <td>${escapeHtml(d.level)}</td>
          <td>${escapeHtml(d.country)}</td>
          <td class="cell-muted">${escapeHtml(d.brand)}</td>
          <td class="cell-price">${fmtMoney(it.price)}</td>
          <td class="cell-muted">${new Date(o.created_at).toLocaleString()}</td>
        </tr>
      `);
    });
  });
  body.innerHTML = rows.join('');
}

// ============================================================
// BALANCE
// ============================================================
document.addEventListener('input', (e) => {
  if (e.target.id === 'upiAmount') {
    const amt = parseFloat(e.target.value) || 0;
    const usd = amt / 100;
    const el = document.getElementById('upiEquiv');
    if (el) el.textContent = fmtMoney(usd);
  }
});

function payUPI() {
  if (!TOKEN) { window.location.href = '/'; return; }
  const amount = document.getElementById('upiAmount').value;
  const msg = document.getElementById('upiMsg');
  msg.className = 'msg';
  msg.textContent = '';
  if (!amount || amount <= 0) {
    msg.textContent = 'Enter a valid amount.';
    msg.classList.add('show', 'err');
    return;
  }
  const usd = parseFloat(amount) / 100;
  msg.textContent = `₹${amount} UPI initiated (= ${fmtMoney(usd)}). Payment API will be live soon.`;
  msg.classList.add('show', 'ok');
}

// ============================================================
// BOOT
// ============================================================
document.getElementById('binInput').addEventListener('keypress', e => {
  if (e.key === 'Enter') searchBIN();
});

document.addEventListener('DOMContentLoaded', initApp);
</script>
</body>
</html>
"""

# ============================================================
# ROUTES
# ============================================================

@app.route("/", methods=["GET"])
def landing():
    html = INDEX_HTML.replace("{{ ecomm_api }}", ECOMM_API)
    return render_template_string(html)


@app.route("/shop", methods=["GET"])
def shop_home():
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
