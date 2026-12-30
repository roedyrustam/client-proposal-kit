![Client Proposal Kit Logo](assets/logo.png)

![Client Proposal Kit Thumbnail](assets/thumbnail.png)

# Client Proposal Kit (Antigravity Plugin)

Plugin Antigravity **zero-dependency** (Python 3 stdlib saja) untuk membantu freelancer, kreator, dan studio kecil mengelola seluruh alur pra-proyek hingga penagihan: mulai dari brief mentah → estimasi biaya & paket 3-tier → proposal siap cetak → *Change Request* → *follow-up* → invoice HTML/PDF lengkap dengan PPN, PPh 23, dan terbilang IDR otomatis.

## Struktur Plugin

```text
client-proposal-kit/
├── plugin.json
├── profile.example.json
├── mcp_config.example.json
├── README.md
├── assets/
│   ├── icon.svg
│   ├── icon.png
│   ├── logo.png
│   ├── thumbnail.png
│   ├── icon.html
│   ├── logo.html
│   └── thumbnail.html
├── scripts/
│   └── tracker.py
├── rules/
│   └── AGENTS.md
├── skills/
│   ├── generate-proposal/
│   │   ├── SKILL.md
│   │   ├── references/proposal-structure.md
│   │   ├── resources/proposal-template.md
│   │   └── scripts/render_proposal_html.py
│   ├── estimate-pricing/
│   │   ├── SKILL.md
│   │   └── scripts/calc_estimate.py
│   ├── client-followup/
│   │   ├── SKILL.md
│   │   └── references/message-templates.md
│   ├── change-request/
│   │   ├── SKILL.md
│   │   └── resources/change-request-template.md
│   ├── project-handover/
│   │   ├── SKILL.md
│   │   └── resources/bast-template.md
│   ├── retainer-proposal/
│   │   ├── SKILL.md
│   │   └── resources/retainer-template.md
│   └── generate-invoice/
│       ├── SKILL.md
│       ├── resources/invoice-example.json
│       └── scripts/render_invoice.py
└── tests/
    └── test_scripts.py
```

## Fitur & Skills

| Komponen | Fungsi |
| :--- | :--- |
| **`rules/AGENTS.md`** | Standar anti-*scope creep* (In-Scope vs Out-of-Scope), batas revisi, termin DP aman, dan nada komunikasi profesional. |
| **`generate-proposal`** | Mengubah brief mentah klien menjadi proposal terstruktur + ekspor HTML/PDF (`render_proposal_html.py`) dengan dukungan checklist (`- [ ]`/`- [x]`), `--profile`, `--accent`, `--subtitle`, dan `--pdf`. |
| **`estimate-pricing`** | Kalkulator RAB proyek (`calc_estimate.py`) dengan *buffer* risiko, *rush fee*, diskon, PPN, potongan PPh 23 (`--pph23`), pembulatan harga, termin pembayaran, opsi paket 3-tier kustom (`--tier-multipliers`), dan ekspor langsung ke draft JSON invoice (`--save-invoice`). |
| **`client-followup`** | Template email pengantar proposal, *follow-up* H+3/H+7, negosiasi keberatan harga, *Change Request*, dan konfirmasi DP. |
| **`change-request`** | Dokumen adendum formal saat klien meminta fitur di luar *scope* di tengah proyek. |
| **`project-handover`** | Dokumen **BAST (Berita Acara Serah Terima)** lengkap dengan checklist aset/akses, masa garansi bug, dan penutupan proyek. |
| **`retainer-proposal`** | Proposal **maintenance / retainer bulanan** dengan paket 3-tier, kuota jam, SLA waktu respons, dan aturan *rollover* jam. |
| **`generate-invoice`** | Renderer invoice HTML/PDF (`render_invoice.py`) dengan `--lang id|en`, `--profile profile.json`, `--pdf`, status (`UNPAID`/`PARTIAL`/`PAID`/`OVERDUE`), diskon, PPN, PPh 23, **terbilang IDR otomatis**, QRIS, dan link pembayaran aman. |
| **`scripts/tracker.py`** | Dashboard HTML lokal untuk merangkum seluruh file invoice JSON: total `PAID`, menunggu pembayaran, dan `OVERDUE`. |

## Instalasi

### 1. Instal Global (Aktif di Semua Proyek)
Salin folder `client-proposal-kit` ke direktori plugin global Antigravity:

**Windows (PowerShell):**
```powershell
$target = "$env:USERPROFILE\.gemini\config\plugins\client-proposal-kit"
New-Item -ItemType Directory -Force -Path (Split-Path $target) | Out-Null
Copy-Item -Recurse -Force ".\client-proposal-kit" $target
```

**macOS / Linux (Bash):**
```bash
mkdir -p ~/.gemini/config/plugins
cp -r client-proposal-kit ~/.gemini/config/plugins/client-proposal-kit
```

### 2. Instal per Proyek (Workspace)
Salin ke dalam folder `.agents/plugins/` pada root proyek Anda:

**Windows (PowerShell):**
```powershell
$target = ".\.agents\plugins\client-proposal-kit"
New-Item -ItemType Directory -Force -Path ".\.agents\plugins" | Out-Null
Copy-Item -Recurse -Force "path\ke\client-proposal-kit" $target
```

**macOS / Linux (Bash):**
```bash
mkdir -p .agents/plugins
cp -r /path/ke/client-proposal-kit .agents/plugins/client-proposal-kit
```

> **Catatan:** Setelah instalasi selesai, mulai ulang (*reload/restart*) Antigravity atau buka sesi percakapan baru agar `rules/AGENTS.md` dan seluruh skill terbaca.

## Update / Reinstall

Hapus versi lama lalu salin versi terbaru agar tidak ada file sisa yang tertinggal:

**Windows (PowerShell — Global):**
```powershell
$target = "$env:USERPROFILE\.gemini\config\plugins\client-proposal-kit"
if (Test-Path $target) { Remove-Item -Recurse -Force $target }
Copy-Item -Recurse -Force ".\client-proposal-kit" $target
```

**macOS / Linux (Bash — Global):**
```bash
rm -rf ~/.gemini/config/plugins/client-proposal-kit
cp -r client-proposal-kit ~/.gemini/config/plugins/client-proposal-kit
```

## Uninstall (Menghapus Plugin)

### 1. Hapus Instalasi Global
**Windows (PowerShell):**
```powershell
Remove-Item -Recurse -Force "$env:USERPROFILE\.gemini\config\plugins\client-proposal-kit"
```

**macOS / Linux (Bash):**
```bash
rm -rf ~/.gemini/config/plugins/client-proposal-kit
```

### 2. Hapus Instalasi per Proyek (Workspace)
**Windows (PowerShell):**
```powershell
Remove-Item -Recurse -Force ".\.agents\plugins\client-proposal-kit"
```

**macOS / Linux (Bash):**
```bash
rm -rf .agents/plugins/client-proposal-kit
```

> **Catatan:** Anda juga dapat menonaktifkan sementara plugin tanpa menghapus file melalui **Plugins Manager** di Antigravity. Mulai ulang sesi setelah uninstall agar aturan & skill tidak lagi dimuat.

## Pengujian Otomatis

Pastikan seluruh skrip stabil dengan menjalankan unit test:
```bash
# macOS / Linux
python3 -m unittest discover -s tests -v

# Windows
python -m unittest discover -s tests -v
```

## Contoh Prompt

- *"Buatkan proposal website company profile 5 halaman dari catatan brief klien ini, lalu ekspor ke HTML siap PDF."*
- *"Hitung estimasi biaya rate Rp150.000/jam: riset 8 jam, desain 20 jam, dev 24 jam, buffer 20%, tampilkan 3 opsi paket."*
- *"Klien minta tambah fitur blog di tengah proyek, buatkan dokumen Change Request-nya."*
- *"Buatkan invoice HTML DP 50% untuk PT Contoh Klien sebesar Rp4.680.000."*
- *"Buatkan pesan WhatsApp sopan karena klien minta diskon 30%."*

## Lisensi
MIT
