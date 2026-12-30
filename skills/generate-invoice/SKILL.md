---
name: generate-invoice
description: >-
  Use this skill when the user wants to generate a clean, print-ready HTML/PDF
  invoice for a freelance client (DP, milestone, or final payment) with tax,
  discount, due date, and payment instructions.
---

# Generate Invoice

Skill ini membuat invoice HTML modern yang siap dicetak atau disimpan menjadi PDF langsung dari browser (Ctrl/Cmd + P → Save as PDF).

## Langkah Kerja

1. **Kumpulkan Data Invoice**
   - Nomor invoice (mis. `INV-2026-001`), tanggal terbit, tanggal jatuh tempo, dan status (`UNPAID` / `PAID` / `PARTIAL`).
   - Data pengirim (nama/studio, email, kontak, rekening pembayaran).
   - Data klien (nama/perusahaan, alamat atau email).
   - Daftar item pekerjaan (deskripsi, qty, harga satuan).
   - Diskon atau pajak opsional (mis. PPN 11%).

2. **Susun File JSON Invoice**
   Gunakan contoh struktur dari [invoice-example.json](./resources/invoice-example.json).

3. **Render Invoice HTML**
   Jalankan [render_invoice.py](./scripts/render_invoice.py):

   ```bash
   python3 ./scripts/render_invoice.py invoice-data.json -o invoice-001.html
   ```

4. **Verifikasi Output**
   - Pastikan total, subtotal, pajak, dan tanggal jatuh tempo tampil akurat di file HTML hasil render.
   - Jangan pernah menampilkan informasi rekening fiktif seolah asli — tandai placeholder dengan jelas jika pengguna belum memberikan detail rekeningnya.
