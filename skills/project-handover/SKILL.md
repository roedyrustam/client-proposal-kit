---
name: project-handover
description: >-
  Use this skill when a freelance project is completed and paid, and the user
  needs a formal Berita Acara Serah Terima (BAST) / project handover document
  covering delivered assets, credentials, warranty window, and sign-off.
---

# Project Handover (BAST)

Skill ini membantu freelancer menutup proyek secara rapi, profesional, dan terlindungi dari permintaan revisi gratis berkepanjangan setelah serah terima.

## Langkah Kerja

1. **Verifikasi Prasyarat Penutupan**
   - Pastikan seluruh *deliverable* utama sesuai proposal awal (dan *Change Request* yang disetujui, bila ada) telah selesai.
   - Pastikan status pembayaran sudah **lunas 100%** sebelum menyerahkan kredensial produksi penuh atau file sumber akhir.

2. **Susun Dokumen BAST**
   - Gunakan kerangka [bast-template.md](./resources/bast-template.md).
   - Cantumkan daftar *deliverable* & akses yang diserahkan dalam bentuk checklist (`- [x]` / `- [ ]`).
   - Tetapkan durasi **garansi bug** secara tegas (default: **14 hari kalender** sejak tanggal BAST) dan jelaskan bahwa perbaikan minor bug akibat kode/file asli termasuk garansi, sedangkan fitur baru atau kesalahan edit pihak ketiga masuk skema baru / *retainer*.

3. **Tawarkan Kelanjutan (Opsional)**
   - Jika relevan, sertakan satu baris tawaran paket **maintenance / retainer bulanan** agar hubungan baik dengan klien tetap berlanjut secara sehat.

4. **Ekspor Siap Cetak / PDF (Opsional)**
   - Gunakan skrip `render_proposal_html.py` dari skill `generate-proposal`:
     `python3 ../generate-proposal/scripts/render_proposal_html.py bast-<slug-klien>.md -o bast-<slug-klien>.html --subtitle "Berita Acara Serah Terima" --pdf`
