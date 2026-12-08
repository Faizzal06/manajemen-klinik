"""Tema visual dan komponen HTML reusable untuk antarmuka klinik."""

from __future__ import annotations

import html
from datetime import date

import streamlit as st

_NAMA_BULAN = (
    "Januari",
    "Februari",
    "Maret",
    "April",
    "Mei",
    "Juni",
    "Juli",
    "Agustus",
    "September",
    "Oktober",
    "November",
    "Desember",
)

_NAMA_BULAN_PENDEK = (
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "Mei",
    "Jun",
    "Jul",
    "Agu",
    "Sep",
    "Okt",
    "Nov",
    "Des",
)

_NAMA_HARI = (
    "Senin",
    "Selasa",
    "Rabu",
    "Kamis",
    "Jumat",
    "Sabtu",
    "Minggu",
)

_TONES = {
    "teal": ("#0f766e", "#d9f7ef"),
    "blue": ("#1d4ed8", "#e0eaff"),
    "amber": ("#b45309", "#fef3c7"),
    "rose": ("#be123c", "#ffe4e6"),
    "violet": ("#6d28d9", "#ede9fe"),
}

_STATUS_TONE = {
    "Terjadwal": "scheduled",
    "Selesai": "done",
    "Dibatalkan": "cancelled",
}

_ICONS = {
    "activity": (
        '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>'
    ),
    "alert": (
        '<circle cx="12" cy="12" r="10"/><line x1="12" x2="12" y1="8" '
        'y2="12"/><line x1="12" x2="12.01" y1="16" y2="16"/>'
    ),
    "calendar": (
        '<rect width="18" height="18" x="3" y="4" rx="2"/>'
        '<path d="M16 2v4"/><path d="M8 2v4"/><path d="M3 10h18"/>'
    ),
    "calendar-check": (
        '<path d="M8 2v4"/><path d="M16 2v4"/>'
        '<rect width="18" height="18" x="3" y="4" rx="2"/>'
        '<path d="M3 10h18"/><path d="m9 16 2 2 4-4"/>'
    ),
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "check-circle": (
        '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>'
        '<polyline points="22 4 12 14.01 9 11.01"/>'
    ),
    "clock": (
        '<circle cx="12" cy="12" r="10"/>'
        '<polyline points="12 6 12 12 16 14"/>'
    ),
    "file-text": (
        '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/>'
        '<path d="M14 2v4a2 2 0 0 0 2 2h4"/>'
        '<path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/>'
    ),
    "heart-pulse": (
        '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3'
        'c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5'
        'c0 2.3 1.5 4.05 3 5.5l7 7Z"/>'
        '<path d="M3.22 12H9.5l.5-1 2 4.5 2-7 1.5 3.5h5.27"/>'
    ),
    "key": (
        '<path d="m15.5 7.5 2.3 2.3a1 1 0 0 0 1.4 0l2.1-2.1a1 1 0 0 0 0-1.4'
        'L19 4"/><path d="m21 2-9.6 9.6"/>'
        '<circle cx="7.5" cy="15.5" r="5.5"/>'
    ),
    "lock": (
        '<rect width="18" height="11" x="3" y="11" rx="2" ry="2"/>'
        '<path d="M7 11V7a5 5 0 0 1 10 0v4"/>'
    ),
    "map-pin": (
        '<path d="M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1'
        '-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0"/>'
        '<circle cx="12" cy="10" r="3"/>'
    ),
    "phone": (
        '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63'
        '-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1'
        ' 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1'
        '-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11'
        '-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>'
    ),
    "plus": '<path d="M5 12h14"/><path d="M12 5v14"/>',
    "shield": (
        '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01'
        'C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72'
        'a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>'
    ),
    "stethoscope": (
        '<path d="M4.8 2.3A.3.3 0 1 0 5 2H4a2 2 0 0 0-2 2v5a6 6 0 0 0 6 6'
        ' 6 6 0 0 0 6-6V4a2 2 0 0 0-2-2h-1a.2.2 0 1 0 .3.3"/>'
        '<path d="M8 15v1a6 6 0 0 0 6 6 6 6 0 0 0 6-6v-4"/>'
        '<circle cx="20" cy="10" r="2"/>'
    ),
    "user": (
        '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/>'
        '<circle cx="12" cy="7" r="4"/>'
    ),
    "users": (
        '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>'
        '<circle cx="9" cy="7" r="4"/>'
        '<path d="M22 21v-2a4 4 0 0 0-3-3.87"/>'
        '<path d="M16 3.13a4 4 0 0 1 0 7.75"/>'
    ),
    "x-circle": (
        '<circle cx="12" cy="12" r="10"/>'
        '<path d="m15 9-6 6"/><path d="m9 9 6 6"/>'
    ),
}

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root {
  --kx-ink: #0f2e2b;
  --kx-muted: #5d7c78;
  --kx-brand-900: #0b3b3a;
  --kx-brand-700: #0f766e;
  --kx-brand-500: #14b8a6;
  --kx-mint: #ccfbf1;
  --kx-mint-soft: #eafaf6;
  --kx-canvas: #f4f9f8;
  --kx-line: #e0eeea;
  --kx-card: #ffffff;
  --kx-radius: 18px;
  --kx-shadow: 0 12px 34px rgba(15, 118, 110, .08);
}

html,
body,
.stApp,
.stApp
  *:not([data-testid="stIconMaterial"]):not([data-testid="stHeadingIcon"]) {
  font-family: 'Plus Jakarta Sans', 'Segoe UI', system-ui, -apple-system,
    sans-serif;
}

/* Ikon Material memakai font ligatur khusus; jangan ditimpa font teks. */
[data-testid="stIconMaterial"],
[data-testid="stHeadingIcon"] {
  font-family: 'Material Symbols Rounded' !important;
  font-weight: normal !important;
  font-style: normal !important;
  letter-spacing: normal !important;
  text-transform: none !important;
  white-space: nowrap !important;
  direction: ltr !important;
  -webkit-font-feature-settings: 'liga' !important;
  -webkit-font-smoothing: antialiased !important;
}

.stApp {
  background:
    radial-gradient(1100px 560px at 105% -8%, #dcf7ef 0%,
      rgba(220, 247, 239, 0) 55%),
    radial-gradient(900px 520px at -10% 0%, #e7f7f3 0%,
      rgba(231, 247, 243, 0) 50%),
    var(--kx-canvas);
}

[data-testid="stHeader"] {
  background: rgba(244, 249, 248, .8);
  backdrop-filter: blur(8px);
}

#MainMenu, footer, [data-testid="stDecoration"] {
  visibility: hidden;
  height: 0;
}

/* Toolbar jangan disembunyikan: tombol buka sidebar berada di dalamnya.
   Jangan diubah menjadi position: fixed. Toolbar Streamlit berukuran
   100% lebar dan tinggi, sehingga saat fixed ia menutupi seluruh layar
   dan semua elemen di luar sidebar tidak bisa diklik. */
[data-testid="stToolbar"] {
  padding: 0;
  background: transparent;
}

[data-testid="stExpandSidebarButton"],
[data-testid="stSidebarCollapsedControl"] button {
  display: inline-flex !important;
  align-items: center;
  gap: .35rem;
  padding: .5rem .8rem !important;
  border-radius: 999px !important;
  border: 0 !important;
  background: linear-gradient(135deg, #0f766e, #14b8a6) !important;
  color: #ffffff !important;
  line-height: 1;
  box-shadow: 0 10px 24px rgba(8, 47, 46, .3);
}

[data-testid="stExpandSidebarButton"] svg,
[data-testid="stSidebarCollapsedControl"] button svg {
  color: #ffffff !important;
}

[data-testid="stExpandSidebarButton"]::after,
[data-testid="stSidebarCollapsedControl"] button::after {
  content: "Menu";
  font-size: .8rem;
  font-weight: 800;
  letter-spacing: .02em;
}

[data-testid="stSidebarCollapseButton"] button {
  color: #d9f7f0 !important;
  background: rgba(255, 255, 255, .1) !important;
  border-radius: 10px !important;
}

[data-testid="stSidebarCollapseButton"] svg {
  color: #d9f7f0 !important;
}

.block-container, [data-testid="stMainBlockContainer"] {
  padding-top: 1.8rem;
  padding-bottom: 4rem;
  max-width: 1400px;
}

.stApp h2 {
  font-weight: 800;
  letter-spacing: -.025em;
  color: var(--kx-ink);
}

.stApp h3 {
  font-weight: 700;
  letter-spacing: -.01em;
  color: var(--kx-ink);
}

[data-testid="stCaptionContainer"], .stCaption {
  color: var(--kx-muted);
}

/* ---------- Kerangka halaman ---------- */
[class*="st-key-kxhead"] {
  position: relative;
  overflow: hidden;
  background: linear-gradient(120deg, #ffffff 0%, #f8fdfb 55%, #e9f9f4 100%);
  border: 1px solid var(--kx-line);
  border-radius: 22px;
  padding: 1.25rem 1.6rem 1.15rem 1.75rem;
  box-shadow: var(--kx-shadow);
  margin-bottom: .9rem;
}

[class*="st-key-kxhead"]::before {
  content: "";
  position: absolute;
  inset: 0 auto 0 0;
  width: 6px;
  background: linear-gradient(180deg, #2dd4bf, #0f766e);
}

[class*="st-key-kxhead"]::after {
  content: "";
  position: absolute;
  right: -80px;
  top: -110px;
  width: 240px;
  height: 240px;
  border-radius: 50%;
  background: radial-gradient(circle, #b9f4e4 0%, rgba(185, 244, 228, 0) 70%);
}

[class*="st-key-kxhead"] > div {
  position: relative;
  z-index: 1;
}

[class*="st-key-kxhead"] h2 {
  margin: .15rem 0 .2rem;
}

[class*="st-key-kxhead"] [data-testid="stCaptionContainer"] {
  margin-bottom: 0;
}

.kx-eyebrow {
  display: inline-flex;
  align-items: center;
  gap: .35rem;
  font-size: .68rem;
  font-weight: 800;
  letter-spacing: .14em;
  text-transform: uppercase;
  color: var(--kx-brand-700);
}

/* ---------- Kartu ---------- */
[class*="st-key-kxcard"] {
  background: var(--kx-card);
  border: 1px solid var(--kx-line);
  border-radius: var(--kx-radius);
  padding: 1.15rem 1.3rem 1.2rem;
  box-shadow: var(--kx-shadow);
}

[class*="st-key-kxcard"] [data-testid="stExpander"] {
  box-shadow: none;
}

.kx-section {
  display: flex;
  align-items: baseline;
  gap: .6rem;
  flex-wrap: wrap;
  margin: .1rem 0 .35rem;
}

.kx-section-title {
  font-size: 1.02rem;
  font-weight: 800;
  color: var(--kx-ink);
  letter-spacing: -.01em;
}

.kx-section-hint {
  font-size: .76rem;
  color: var(--kx-muted);
}

/* ---------- KPI ---------- */
.kx-kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
  gap: .85rem;
  margin: .2rem 0 .55rem;
}

.kx-kpi {
  position: relative;
  overflow: hidden;
  background: var(--kx-card);
  border: 1px solid var(--kx-line);
  border-radius: 16px;
  padding: .95rem 1.05rem 1rem;
  box-shadow: var(--kx-shadow);
}

.kx-kpi::after {
  content: "";
  position: absolute;
  right: -30px;
  bottom: -34px;
  width: 104px;
  height: 104px;
  border-radius: 50%;
  background: var(--kx-tone-soft);
  opacity: .65;
}

.kx-kpi > * {
  position: relative;
  z-index: 1;
}

.kx-kpi-top {
  display: flex;
  align-items: center;
  gap: .55rem;
  margin-bottom: .35rem;
}

.kx-kpi-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  border-radius: 10px;
  color: var(--kx-tone);
  background: var(--kx-tone-soft);
}

.kx-kpi-label {
  font-size: .7rem;
  font-weight: 800;
  letter-spacing: .09em;
  text-transform: uppercase;
  color: var(--kx-muted);
}

.kx-kpi-value {
  font-size: 1.85rem;
  line-height: 1.1;
  font-weight: 800;
  letter-spacing: -.03em;
  color: var(--kx-ink);
}

.kx-kpi-hint {
  margin-top: .15rem;
  font-size: .74rem;
  color: var(--kx-muted);
}

/* ---------- Pill status ---------- */
.kx-pill {
  display: inline-flex;
  align-items: center;
  gap: .3rem;
  padding: .18rem .62rem;
  border-radius: 999px;
  font-size: .7rem;
  font-weight: 700;
  line-height: 1.15;
  white-space: nowrap;
}

.kx-pill::before {
  content: "";
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: currentColor;
}

.kx-pill--scheduled { background: #e0eaff; color: #1d4ed8; }
.kx-pill--done { background: #d9f7ec; color: #047857; }
.kx-pill--cancelled { background: #fee2e2; color: #b91c1c; }
.kx-pill--neutral { background: #eef4f2; color: #47615d; }

/* ---------- Daftar janji ---------- */
.kx-stack {
  display: flex;
  flex-direction: column;
  gap: .6rem;
}

.kx-appt {
  display: flex;
  gap: .9rem;
  align-items: stretch;
  background: #ffffff;
  border: 1px solid var(--kx-line);
  border-radius: 15px;
  padding: .8rem .95rem;
  box-shadow: 0 6px 18px rgba(15, 118, 110, .05);
  transition: transform .15s ease, box-shadow .15s ease;
}

.kx-appt:hover {
  transform: translateY(-1px);
  box-shadow: 0 12px 26px rgba(15, 118, 110, .11);
}

.kx-appt-date {
  min-width: 56px;
  border-radius: 11px;
  background: linear-gradient(160deg, #0f766e, #14b8a6);
  color: #ffffff;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: .45rem .3rem;
}

.kx-appt-day {
  font-size: 1.3rem;
  font-weight: 800;
  line-height: 1.05;
}

.kx-appt-mon {
  font-size: .64rem;
  font-weight: 700;
  letter-spacing: .1em;
  text-transform: uppercase;
  opacity: .92;
}

.kx-appt-body {
  flex: 1;
  min-width: 0;
}

.kx-appt-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: .5rem;
  flex-wrap: wrap;
}

.kx-appt-title {
  font-size: .92rem;
  font-weight: 700;
  color: var(--kx-ink);
}

.kx-appt-sub {
  margin-top: .1rem;
  font-size: .79rem;
  color: var(--kx-muted);
}

.kx-appt-meta {
  margin-top: .35rem;
  display: flex;
  align-items: center;
  gap: .35rem;
  flex-wrap: wrap;
  font-size: .74rem;
  color: #47615d;
}

.kx-appt-meta svg {
  opacity: .75;
}

.kx-dot {
  opacity: .45;
}

/* ---------- Kartu dokter ---------- */
.kx-doc-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(270px, 1fr));
  gap: .8rem;
}

.kx-doc {
  background: #ffffff;
  border: 1px solid var(--kx-line);
  border-radius: 16px;
  padding: .95rem 1.05rem;
  box-shadow: 0 6px 18px rgba(15, 118, 110, .05);
}

.kx-doc-head {
  display: flex;
  align-items: center;
  gap: .7rem;
}

.kx-doc-name {
  font-size: .92rem;
  font-weight: 800;
  color: var(--kx-ink);
}

.kx-doc-spec {
  display: inline-block;
  margin-top: .15rem;
  padding: .1rem .5rem;
  border-radius: 999px;
  background: var(--kx-mint-soft);
  color: var(--kx-brand-700);
  font-size: .68rem;
  font-weight: 700;
}

.kx-doc-line {
  display: flex;
  align-items: center;
  gap: .4rem;
  margin-top: .45rem;
  font-size: .77rem;
  color: var(--kx-muted);
}

.kx-doc-line svg {
  flex-shrink: 0;
  opacity: .8;
}

/* ---------- Timeline ---------- */
.kx-timeline {
  position: relative;
  padding-left: 1.15rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.kx-timeline::before {
  content: "";
  position: absolute;
  left: 5px;
  top: 6px;
  bottom: 6px;
  width: 2px;
  background: linear-gradient(#99f6e4, #0f766e);
  border-radius: 2px;
}

.kx-tl-item {
  position: relative;
}

.kx-tl-item::before {
  content: "";
  position: absolute;
  left: -1.17rem;
  top: .4rem;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: #14b8a6;
  box-shadow: 0 0 0 3px #e6faf5;
}

.kx-tl-top {
  display: flex;
  align-items: center;
  gap: .5rem;
  flex-wrap: wrap;
}

.kx-tl-date {
  font-size: .72rem;
  font-weight: 800;
  letter-spacing: .04em;
  color: var(--kx-brand-700);
  text-transform: uppercase;
}

.kx-tl-title {
  margin-top: .15rem;
  font-size: .9rem;
  font-weight: 700;
  color: var(--kx-ink);
}

.kx-tl-sub {
  margin-top: .05rem;
  font-size: .78rem;
  color: var(--kx-muted);
}

.kx-tl-lines {
  margin-top: .35rem;
  display: flex;
  flex-direction: column;
  gap: .12rem;
  font-size: .78rem;
  color: #34524e;
}

.kx-tl-lines b {
  color: var(--kx-ink);
}

/* ---------- Profil / avatar ---------- */
.kx-profile {
  display: flex;
  gap: 1rem;
  align-items: flex-start;
  background: linear-gradient(135deg, #ffffff 0%, #f3fbf8 100%);
  border: 1px solid var(--kx-line);
  border-radius: var(--kx-radius);
  padding: 1.1rem 1.25rem;
  box-shadow: var(--kx-shadow);
}

.kx-avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  width: 42px;
  height: 42px;
  border-radius: 50%;
  background: linear-gradient(145deg, #0f766e, #2dd4bf);
  color: #ffffff;
  font-size: .82rem;
  font-weight: 800;
  letter-spacing: .03em;
  box-shadow: inset 0 0 0 2px rgba(255, 255, 255, .25);
}

.kx-avatar--lg {
  width: 62px;
  height: 62px;
  font-size: 1.15rem;
}

.kx-profile-body {
  flex: 1;
  min-width: 0;
}

.kx-profile-head {
  display: flex;
  align-items: center;
  gap: .5rem;
  flex-wrap: wrap;
}

.kx-profile-name {
  font-size: 1.08rem;
  font-weight: 800;
  letter-spacing: -.01em;
  color: var(--kx-ink);
}

.kx-profile-sub {
  margin-top: .1rem;
  font-size: .8rem;
  color: var(--kx-muted);
}

.kx-profile-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: .35rem .9rem;
  margin-top: .6rem;
}

.kx-profile-field {
  font-size: .78rem;
  color: var(--kx-muted);
}

.kx-profile-field b {
  display: block;
  font-size: .66rem;
  font-weight: 800;
  letter-spacing: .07em;
  text-transform: uppercase;
  color: #7b9691;
}

.kx-chip {
  display: inline-flex;
  align-items: center;
  padding: .15rem .55rem;
  border-radius: 999px;
  background: var(--kx-mint-soft);
  color: var(--kx-brand-700);
  font-size: .68rem;
  font-weight: 700;
}

.kx-chip--blue { background: #e0eaff; color: #1d4ed8; }
.kx-chip--amber { background: #fef3c7; color: #b45309; }
.kx-chip--rose { background: #ffe4e6; color: #be123c; }

/* ---------- Grafik batang ---------- */
.kx-bars {
  display: flex;
  align-items: stretch;
  gap: .45rem;
  height: 150px;
  padding-top: .35rem;
}

.kx-bar {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
  align-items: center;
  gap: .3rem;
  height: 100%;
}

.kx-bar-value {
  font-size: .7rem;
  font-weight: 800;
  color: var(--kx-brand-700);
}

.kx-bar-track {
  flex: 1;
  width: 100%;
  max-width: 42px;
  display: flex;
  align-items: flex-end;
  background: #eef7f4;
  border-radius: 8px;
  overflow: hidden;
}

.kx-bar-fill {
  width: 100%;
  border-radius: 8px 8px 0 0;
  background: linear-gradient(180deg, #2dd4bf, #0f766e);
  min-height: 4px;
}

.kx-bar-label {
  font-size: .65rem;
  font-weight: 700;
  letter-spacing: .03em;
  text-transform: uppercase;
  color: var(--kx-muted);
}

/* ---------- Empty state ---------- */
.kx-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: .35rem;
  text-align: center;
  border: 1.5px dashed #cfe8e2;
  background: #fbfefd;
  border-radius: 16px;
  padding: 1.6rem 1rem;
  color: var(--kx-muted);
}

.kx-empty-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 46px;
  height: 46px;
  border-radius: 50%;
  background: var(--kx-mint-soft);
  color: var(--kx-brand-700);
}

.kx-empty-title {
  font-size: .88rem;
  font-weight: 700;
  color: var(--kx-ink);
}

.kx-empty-hint {
  font-size: .78rem;
  max-width: 380px;
}

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #082f2e 0%, #0b3b3a 35%,
    #0f5f57 75%, #0f766e 100%);
  border-right: 1px solid rgba(255, 255, 255, .06);
}

[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
  padding: .7rem .95rem 1.1rem;
}

[data-testid="stSidebar"] hr {
  border-color: rgba(255, 255, 255, .14);
  margin: .8rem 0;
}

[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
[data-testid="stSidebar"] .stCaption {
  color: #a9ddd3;
}

.kx-sidebrand {
  display: flex;
  align-items: center;
  gap: .65rem;
  padding: .2rem .15rem .1rem;
}

.kx-logo {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  border-radius: 13px;
  background: linear-gradient(145deg, #2dd4bf, #0f766e);
  color: #ffffff;
  box-shadow: 0 8px 18px rgba(0, 0, 0, .25);
}

.kx-sidebrand-name {
  font-size: .95rem;
  font-weight: 800;
  letter-spacing: -.01em;
  color: #ffffff;
  line-height: 1.15;
}

.kx-sidebrand-sub {
  font-size: .66rem;
  font-weight: 600;
  letter-spacing: .09em;
  text-transform: uppercase;
  color: #8fd6ca;
}

.kx-user {
  display: flex;
  align-items: center;
  gap: .65rem;
  margin-top: .9rem;
  padding: .75rem .8rem;
  border-radius: 14px;
  background: rgba(255, 255, 255, .09);
  border: 1px solid rgba(255, 255, 255, .14);
}

.kx-user-body {
  min-width: 0;
}

.kx-user-name {
  font-size: .86rem;
  font-weight: 800;
  color: #ffffff;
  line-height: 1.2;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.kx-user-meta {
  font-size: .7rem;
  color: #a9ddd3;
  margin-bottom: .25rem;
}

.kx-role-chip {
  display: inline-flex;
  padding: .1rem .5rem;
  border-radius: 999px;
  background: rgba(255, 255, 255, .9);
  color: #0b3b3a;
  font-size: .64rem;
  font-weight: 800;
  letter-spacing: .02em;
}

[data-testid="stSidebar"] [role="radiogroup"] {
  gap: .18rem;
  width: 100%;
}

[data-testid="stSidebar"]
  [data-testid="stRadioOption"]
  > div
  > div:first-child {
  display: none !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label {
  width: 100%;
  margin: 0;
  padding: .5rem .7rem;
  border-radius: 11px;
  border: 1px solid transparent;
  transition: background .15s ease, transform .15s ease;
}

[data-testid="stSidebar"] [role="radiogroup"] label:hover {
  background: rgba(255, 255, 255, .08);
}

[data-testid="stSidebar"] [role="radiogroup"] label p {
  font-size: .85rem;
  font-weight: 600;
  color: #dcf4ee;
}

[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
  background: #ffffff;
  box-shadow: 0 8px 20px rgba(0, 0, 0, .24);
}

[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p {
  color: #0b3b3a;
  font-weight: 800;
}

[data-testid="stSidebar"] .stButton button {
  background: rgba(255, 255, 255, .12);
  color: #ffffff;
  border: 1px solid rgba(255, 255, 255, .28);
  border-radius: 11px;
}

[data-testid="stSidebar"] .stButton button:hover {
  background: rgba(255, 255, 255, .22);
  color: #ffffff;
  border-color: rgba(255, 255, 255, .5);
}

/* ---------- Login ---------- */
[class*="st-key-kxlogin_brand"] {
  position: relative;
  overflow: hidden;
  min-height: 520px;
  padding: 2rem 2rem 2.1rem;
  border-radius: 26px;
  background: linear-gradient(155deg, #082f2e 0%, #0b4f49 45%,
    #0f766e 78%, #14b8a6 130%);
  box-shadow: 0 26px 60px rgba(8, 47, 46, .28);
}

[class*="st-key-kxlogin_brand"]::before {
  content: "";
  position: absolute;
  top: -120px;
  right: -100px;
  width: 300px;
  height: 300px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(45, 212, 191, .55) 0%,
    rgba(45, 212, 191, 0) 68%);
}

[class*="st-key-kxlogin_brand"]::after {
  content: "";
  position: absolute;
  bottom: -160px;
  left: -120px;
  width: 340px;
  height: 340px;
  border-radius: 50%;
  border: 1px solid rgba(255, 255, 255, .14);
}

[class*="st-key-kxlogin_brand"] > div {
  position: relative;
  z-index: 1;
}

[class*="st-key-kxlogin_brand"] h2 {
  color: #ffffff;
  font-size: 2rem;
  line-height: 1.15;
  margin-top: .9rem;
}

[class*="st-key-kxlogin_brand"] [data-testid="stCaptionContainer"] {
  color: #c9f2ea;
  font-size: .88rem;
}

[class*="st-key-kxlogin_brand"] p {
  color: #d9f7f0;
}

.kx-brand-mark {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 52px;
  height: 52px;
  border-radius: 16px;
  background: rgba(255, 255, 255, .14);
  border: 1px solid rgba(255, 255, 255, .25);
  color: #ffffff;
  backdrop-filter: blur(6px);
}

.kx-brand-tagline {
  margin-top: .35rem;
  font-size: .9rem;
  line-height: 1.55;
  color: #c9f2ea;
}

.kx-feat {
  display: flex;
  gap: .7rem;
  align-items: flex-start;
  margin-top: .85rem;
}

.kx-feat-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  flex-shrink: 0;
  border-radius: 10px;
  background: rgba(255, 255, 255, .12);
  color: #7ef0dc;
}

.kx-feat-title {
  font-size: .84rem;
  font-weight: 700;
  color: #ffffff;
}

.kx-feat-text {
  font-size: .76rem;
  line-height: 1.45;
  color: #a9ddd3;
}

[class*="st-key-kxlogin_card"] {
  background: #ffffff;
  border: 1px solid var(--kx-line);
  border-radius: 26px;
  padding: 1.6rem 1.7rem 1.4rem;
  box-shadow: 0 22px 60px rgba(15, 118, 110, .12);
}

.kx-card-eyebrow {
  font-size: .68rem;
  font-weight: 800;
  letter-spacing: .14em;
  text-transform: uppercase;
  color: var(--kx-brand-700);
}

[class*="st-key-kxlogin_card"] h3 {
  margin: .1rem 0 .3rem;
}

/* ---------- Widget Streamlit ---------- */
.stButton > button,
[data-testid="stFormSubmitButton"] > button {
  border-radius: 11px;
  font-weight: 700;
  border: 1px solid #d7e9e4;
  background: #ffffff;
  color: var(--kx-ink);
  transition: transform .15s ease, box-shadow .15s ease,
    border-color .15s ease;
}

.stButton > button:hover,
[data-testid="stFormSubmitButton"] > button:hover {
  border-color: var(--kx-brand-500);
  color: var(--kx-brand-700);
  transform: translateY(-1px);
}

button[kind="primary"],
button[kind="primaryFormSubmit"],
[data-testid="stBaseButton-primary"],
[data-testid="stBaseButton-primaryFormSubmit"],
[data-testid="stFormSubmitButton"] button[kind="primary"],
[data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"] {
  background: linear-gradient(135deg, #0f766e, #14b8a6) !important;
  color: #ffffff !important;
  border: 0 !important;
  box-shadow: 0 10px 22px rgba(15, 118, 110, .25);
}

button[kind="primary"]:hover,
button[kind="primaryFormSubmit"]:hover,
[data-testid="stBaseButton-primary"]:hover,
[data-testid="stBaseButton-primaryFormSubmit"]:hover {
  color: #ffffff !important;
  box-shadow: 0 14px 26px rgba(15, 118, 110, .32);
}

[data-testid="stForm"] {
  background: #ffffff;
  border: 1px solid var(--kx-line);
  border-radius: 16px;
  padding: 1.1rem 1.2rem 1.15rem;
  box-shadow: 0 8px 24px rgba(15, 118, 110, .06);
}

[data-baseweb="input"],
[data-baseweb="base-input"],
[data-baseweb="textarea"],
[data-baseweb="select"] > div {
  border-radius: 10px !important;
  border-color: #d9eae5 !important;
  background: #fbfefd !important;
}

[data-baseweb="input"]:focus-within,
[data-baseweb="textarea"]:focus-within,
[data-baseweb="select"] > div:focus-within {
  border-color: var(--kx-brand-500) !important;
  box-shadow: 0 0 0 3px rgba(20, 184, 166, .14) !important;
}

[data-testid="stTabs"] [role="tablist"] {
  gap: .3rem;
  background: #e9f3f0;
  padding: .3rem;
  border-radius: 12px;
  width: fit-content;
  border-bottom: 0;
}

[data-testid="stTab"] {
  border-radius: 9px !important;
  padding: .35rem .85rem !important;
  color: var(--kx-muted) !important;
  font-weight: 700;
  transition: background .15s ease, color .15s ease, box-shadow .15s ease;
}

[data-testid="stTab"] p {
  font-size: .85rem;
  font-weight: 700;
  color: inherit;
}

[data-testid="stTab"]:hover {
  background: rgba(255, 255, 255, .6);
}

[data-testid="stTab"][data-selected="true"] {
  background: #ffffff !important;
  color: var(--kx-brand-700) !important;
  box-shadow: 0 2px 10px rgba(15, 118, 110, .12);
}

[data-testid="stTab"] .react-aria-SelectionIndicator {
  display: none;
}

[data-testid="stExpander"] details {
  border: 1px solid var(--kx-line) !important;
  border-radius: 14px !important;
  background: #ffffff;
  overflow: hidden;
}

[data-testid="stExpander"] summary {
  font-weight: 700;
  padding: .7rem .9rem;
}

[data-testid="stDataFrame"] {
  border: 1px solid var(--kx-line);
  border-radius: 14px;
  overflow: hidden;
  box-shadow: 0 8px 24px rgba(15, 118, 110, .05);
}

[data-testid="stMetric"] {
  background: #ffffff;
  border: 1px solid var(--kx-line);
  border-radius: 14px;
  padding: .8rem 1rem;
  box-shadow: var(--kx-shadow);
}

[data-testid="stAlert"] {
  border-radius: 12px;
  border: 1px solid var(--kx-line);
}

[data-testid="stAlert"] p {
  font-size: .86rem;
}

hr {
  border-color: var(--kx-line);
}

.kx-footer {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
  margin-top: 1.5rem;
  padding-top: .9rem;
  border-top: 1px dashed var(--kx-line);
  color: #8aa6a1;
  font-size: .72rem;
}

/* ---------- Penyesuaian layar kecil (mobile) ---------- */
@media (max-width: 640px) {
  [data-testid="stExpandSidebarButton"],
  [data-testid="stSidebarCollapsedControl"] button {
    padding: .55rem .9rem !important;
  }

  [data-testid="stSidebar"] {
    width: min(88vw, 340px) !important;
  }

  [data-testid="stSidebar"] [data-testid="stSidebarContent"] {
    padding: .7rem .8rem 1.2rem;
  }

  .block-container,
  [data-testid="stMainBlockContainer"] {
    padding-top: 3.6rem;
    padding-left: 1rem;
    padding-right: 1rem;
  }

  .kx-appt {
    gap: .65rem;
  }

  .kx-kpi-grid {
    grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  }
}
</style>
"""


def inject_theme() -> None:
    """Menyuntikkan CSS tema ke halaman Streamlit."""
    st.markdown(_CSS, unsafe_allow_html=True)


def _icon(nama: str, ukuran: int = 18) -> str:
    path = _ICONS.get(nama, _ICONS["activity"])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{ukuran}" '
        f'height="{ukuran}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="2" stroke-linecap="round" '
        f'stroke-linejoin="round">{path}</svg>'
    )


def _esc(value: object) -> str:
    return html.escape(str(value if value is not None else ""))


def _initials(nama: str) -> str:
    bagian = [kata for kata in (nama or "").replace(".", " ").split() if kata]
    if not bagian:
        return "?"
    if len(bagian) == 1:
        return bagian[0][:2].upper()
    return (bagian[0][0] + bagian[-1][0]).upper()


def format_tanggal(tanggal_iso: str) -> str:
    """Mengubah tanggal ISO menjadi format Indonesia."""
    try:
        tanggal = date.fromisoformat(tanggal_iso)
    except (TypeError, ValueError):
        return tanggal_iso or "-"
    return f"{tanggal.day} {_NAMA_BULAN[tanggal.month - 1]} {tanggal.year}"


def format_hari_tanggal(tanggal_iso: str) -> str:
    """Mengubah tanggal ISO menjadi format hari + tanggal Indonesia."""
    try:
        tanggal = date.fromisoformat(tanggal_iso)
    except (TypeError, ValueError):
        return tanggal_iso or "-"
    hari = _NAMA_HARI[tanggal.weekday()]
    return f"{hari}, {tanggal.day} {_NAMA_BULAN[tanggal.month - 1]} {tanggal.year}"


def status_pill(status: str) -> str:
    """Mengembalikan markup pill berwarna sesuai status janji."""
    label = _esc(status or "-")
    tone = _STATUS_TONE.get(status, "neutral")
    return f'<span class="kx-pill kx-pill--{tone}">{label}</span>'


_HEADER_ICONS = {
    "📊": ":material/dashboard:",
    "🧑": ":material/groups:",
    "🩺": ":material/medical_services:",
    "📅": ":material/calendar_month:",
    "📋": ":material/description:",
    "🔑": ":material/key:",
    "👤": ":material/person:",
    "🏠": ":material/home:",
}


def page_header(
    icon: str,
    title: str,
    subtitle: str = "",
    eyebrow: str = "",
) -> None:
    """Menampilkan hero header halaman yang konsisten."""
    with st.container(key="kxhead"):
        if eyebrow:
            st.markdown(
                f'<div class="kx-eyebrow">{_esc(eyebrow)}</div>',
                unsafe_allow_html=True,
            )
        material_icon = _HEADER_ICONS.get(icon)
        if material_icon:
            st.header(title, icon=material_icon)
        else:
            st.header(f"{icon} {title}" if icon else title)
        if subtitle:
            st.caption(subtitle)


def section_title(title: str, hint: str = "") -> None:
    """Menampilkan judul bagian dengan keterangan opsional."""
    hint_html = (
        f'<span class="kx-section-hint">{_esc(hint)}</span>' if hint else ""
    )
    st.markdown(
        f'<div class="kx-section"><span class="kx-section-title">'
        f"{_esc(title)}</span>{hint_html}</div>",
        unsafe_allow_html=True,
    )


def kpi_cards(items: list[dict]) -> None:
    """Menampilkan deretan kartu KPI berikon."""
    kartu = []
    for item in items:
        tone = _TONES.get(item.get("tone", "teal"), _TONES["teal"])
        hint = item.get("hint")
        hint_html = (
            f'<div class="kx-kpi-hint">{_esc(hint)}</div>' if hint else ""
        )
        kartu.append(
            f'<div class="kx-kpi" style="--kx-tone:{tone[0]};'
            f'--kx-tone-soft:{tone[1]}">'
            f'<div class="kx-kpi-top">'
            f'<span class="kx-kpi-icon">{_icon(item.get("icon", "activity"))}'
            f"</span>"
            f'<span class="kx-kpi-label">{_esc(item.get("label"))}</span>'
            f"</div>"
            f'<div class="kx-kpi-value">{_esc(item.get("value", "0"))}</div>'
            f"{hint_html}</div>"
        )
    st.markdown(
        f'<div class="kx-kpi-grid">{"".join(kartu)}</div>',
        unsafe_allow_html=True,
    )


def empty_state(icon: str, title: str, hint: str = "") -> None:
    """Menampilkan placeholder ketika data kosong."""
    hint_html = (
        f'<div class="kx-empty-hint">{_esc(hint)}</div>' if hint else ""
    )
    st.markdown(
        f'<div class="kx-empty">'
        f'<span class="kx-empty-icon">{_icon(icon, 20)}</span>'
        f'<div class="kx-empty-title">{_esc(title)}</div>'
        f"{hint_html}</div>",
        unsafe_allow_html=True,
    )


def appointment_cards(items: list[dict]) -> None:
    """Menampilkan daftar janji dalam bentuk kartu.

    Setiap item memiliki kunci: tanggal (ISO), waktu, judul, subjudul,
    status, catatan (opsional), dan meta (opsional, list teks).
    """
    if not items:
        return

    kartu = []
    for item in items:
        tanggal_iso = item.get("tanggal", "")
        try:
            tanggal = date.fromisoformat(tanggal_iso)
            hari = f"{tanggal.day:02d}"
            bulan = _NAMA_BULAN_PENDEK[tanggal.month - 1]
        except (TypeError, ValueError):
            hari, bulan = "--", "-"

        catatan = item.get("catatan")
        catatan_html = (
            f'<span class="kx-dot">•</span><span>{_esc(catatan)}</span>'
            if catatan
            else ""
        )
        meta_tambahan = "".join(
            f'<span class="kx-dot">•</span><span>{_esc(teks)}</span>'
            for teks in item.get("meta", [])
        )
        status = item.get("status", "")

        kartu.append(
            f'<div class="kx-appt">'
            f'<div class="kx-appt-date"><span class="kx-appt-day">{hari}'
            f'</span><span class="kx-appt-mon">{bulan}</span></div>'
            f'<div class="kx-appt-body">'
            f'<div class="kx-appt-head">'
            f'<span class="kx-appt-title">{_esc(item.get("judul"))}</span>'
            f"{status_pill(status)}</div>"
            f'<div class="kx-appt-sub">{_esc(item.get("subjudul"))}</div>'
            f'<div class="kx-appt-meta">{_icon("clock", 14)}'
            f"<span>{_esc(item.get('waktu'))}</span>"
            f"{catatan_html}{meta_tambahan}</div>"
            f"</div></div>"
        )

    st.markdown(
        f'<div class="kx-stack">{"".join(kartu)}</div>',
        unsafe_allow_html=True,
    )


def doctor_cards(items: list[dict]) -> None:
    """Menampilkan grid kartu dokter."""
    if not items:
        return

    kartu = []
    for item in items:
        telepon = item.get("telepon")
        alamat = item.get("alamat")
        kontak = ""
        if telepon:
            kontak += (
                f'<div class="kx-doc-line">{_icon("phone", 14)}'
                f"<span>{_esc(telepon)}</span></div>"
            )
        if alamat:
            kontak += (
                f'<div class="kx-doc-line">{_icon("map-pin", 14)}'
                f"<span>{_esc(alamat)}</span></div>"
            )
        kartu.append(
            f'<div class="kx-doc"><div class="kx-doc-head">'
            f'<span class="kx-avatar">{_esc(_initials(item.get("nama", "")))}'
            f"</span>"
            f'<div><div class="kx-doc-name">{_esc(item.get("nama"))}</div>'
            f'<span class="kx-doc-spec">{_esc(item.get("spesialisasi"))}'
            f"</span></div></div>"
            f'<div class="kx-doc-line">{_icon("calendar", 14)}'
            f'<span>{_esc(item.get("jadwal"))}</span></div>'
            f"{kontak}</div>"
        )

    st.markdown(
        f'<div class="kx-doc-grid">{"".join(kartu)}</div>',
        unsafe_allow_html=True,
    )


def timeline(items: list[dict]) -> None:
    """Menampilkan riwayat dalam bentuk timeline.

    Setiap item memiliki kunci: tanggal (label), judul, subjudul, status,
    dan baris (list pasangan label-nilai).
    """
    if not items:
        return

    baris = []
    for item in items:
        detail = "".join(
            f"<span><b>{_esc(label)}:</b> {_esc(nilai)}</span>"
            for label, nilai in item.get("baris", [])
        )
        baris.append(
            f'<div class="kx-tl-item">'
            f'<div class="kx-tl-top">'
            f'<span class="kx-tl-date">{_esc(item.get("tanggal"))}</span>'
            f"{status_pill(item.get('status', ''))}</div>"
            f'<div class="kx-tl-title">{_esc(item.get("judul"))}</div>'
            f'<div class="kx-tl-sub">{_esc(item.get("subjudul"))}</div>'
            f'<div class="kx-tl-lines">{detail}</div>'
            f"</div>"
        )

    st.markdown(
        f'<div class="kx-timeline">{"".join(baris)}</div>',
        unsafe_allow_html=True,
    )


def profile_card(
    nama: str,
    subtitle: str = "",
    chips: list[str] | None = None,
    fields: list[tuple[str, str]] | None = None,
    large: bool = True,
) -> None:
    """Menampilkan kartu profil dengan avatar inisial dan detail singkat."""
    chips_html = "".join(
        f'<span class="kx-chip">{_esc(chip)}</span>' for chip in chips or []
    )
    fields_html = "".join(
        f'<div class="kx-profile-field"><b>{_esc(label)}</b>'
        f"{_esc(nilai if nilai not in (None, '') else '-')}</div>"
        for label, nilai in fields or []
    )
    avatar_class = "kx-avatar kx-avatar--lg" if large else "kx-avatar"
    st.markdown(
        f'<div class="kx-profile">'
        f'<span class="{avatar_class}">{_esc(_initials(nama))}</span>'
        f'<div class="kx-profile-body">'
        f'<div class="kx-profile-head">'
        f'<span class="kx-profile-name">{_esc(nama)}</span>'
        f"{chips_html}</div>"
        f'<div class="kx-profile-sub">{_esc(subtitle)}</div>'
        f'<div class="kx-profile-grid">{fields_html}</div>'
        f"</div></div>",
        unsafe_allow_html=True,
    )


def mini_bars(labels: list[str], values: list[int]) -> None:
    """Menampilkan grafik batang sederhana berbasis CSS."""
    maksimum = max(values) if values else 0
    maksimum = maksimum if maksimum > 0 else 1

    batang = []
    for label, nilai in zip(labels, values):
        persen = max(4, round((nilai / maksimum) * 100))
        opacity = "1" if nilai else ".25"
        batang.append(
            f'<div class="kx-bar"><div class="kx-bar-value">{nilai}</div>'
            f'<div class="kx-bar-track"><div class="kx-bar-fill" '
            f'style="height:{persen}%;opacity:{opacity}"></div></div>'
            f'<div class="kx-bar-label">{_esc(label)}</div></div>'
        )

    st.markdown(
        f'<div class="kx-bars">{"".join(batang)}</div>',
        unsafe_allow_html=True,
    )


def footer() -> None:
    """Menampilkan footer aplikasi."""
    st.markdown(
        '<div class="kx-footer"><span>Sistem Manajemen Klinik</span></div>',
        unsafe_allow_html=True,
    )


def sidebar_brand(app_name: str = "Manajemen Klinik") -> None:
    """Menampilkan brand aplikasi di sidebar."""
    st.sidebar.markdown(
        f'<div class="kx-sidebrand">'
        f'<span class="kx-logo">{_icon("heart-pulse", 22)}</span>'
        f'<div><div class="kx-sidebrand-name">{_esc(app_name)}</div>'
        f'<div class="kx-sidebrand-sub">Sistem Informasi Klinik</div>'
        f"</div></div>",
        unsafe_allow_html=True,
    )


def sidebar_user(nama: str, role_label: str, username: str) -> None:
    """Menampilkan kartu identitas pengguna yang sedang login."""
    st.sidebar.markdown(
        f'<div class="kx-user">'
        f'<span class="kx-avatar">{_esc(_initials(nama))}</span>'
        f'<div class="kx-user-body">'
        f'<div class="kx-user-name">{_esc(nama)}</div>'
        f'<div class="kx-user-meta">@{_esc(username)}</div>'
        f'<span class="kx-role-chip">{_esc(role_label)}</span>'
        f"</div></div>",
        unsafe_allow_html=True,
    )
