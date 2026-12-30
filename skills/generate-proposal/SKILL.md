---
name: generate-proposal
description: >-
  Use this skill when the user wants to turn a client brief, meeting notes, or
  chat transcript into a structured freelancer project proposal, Scope of Work
  (SOW), timeline, and payment terms.
---

# Generate Proposal

Skill ini mengubah brief mentah klien (catatan meeting, chat WhatsApp, email, atau deskripsi singkat) menjadi dokumen proposal yang siap dikirim.

## Langkah Kerja

1. **Ekstrak Informasi Kunci dari Brief**
   - Identifikasi: nama klien/brand, tujuan bisnis utama, masalah yang ingin diselesaikan, *deliverables* yang diminta, tenggat waktu (*deadline*), dan kisaran anggaran (jika ada).
   - Jika ada informasi penting yang kosong, daftar bagian tersebut sebagai **Asumsi Kerja** di dalam proposal dan cantumkan maksimal 3–5 pertanyaan klarifikasi di akhir respons untuk pengguna.

2. **Baca Referensi Struktur & Template**
   - Buka [proposal-structure.md](./references/proposal-structure.md) untuk memastikan tidak ada bagian perlindungan *scope* atau klausul penting yang terlewat.
   - Gunakan kerangka dari [proposal-template.md](./resources/proposal-template.md) sebagai dasar dokumen output.

3. **Susun Proposal**
   - Fokuskan **Ringkasan Eksekutif** pada dampak bisnis bagi klien, bukan sekadar daftar aktivitas teknis.
   - Pisahkan **In-Scope** dan **Out-of-Scope** secara tegas dalam bentuk poin.
   - Buat tabel **Timeline & Milestone** dengan durasi realistis (termasuk waktu tunggu *feedback* klien).
   - Jika pengguna meminta estimasi harga/paket biaya, gunakan skill `estimate-pricing` atau tanyakan rate/jam kerja pengguna sebelum mengisi angka final. Jangan mengarang angka harga final tanpa menandainya sebagai **Estimasi Kasar / Placeholder**.

4. **Verifikasi Sebelum Selesai**
   - Pastikan ada batas revisi, skema termin pembayaran (DP & pelunasan), dan masa berlaku proposal.
   - Pastikan semua placeholder yang masih harus diisi pengguna ditandai dengan jelas seperti `[NAMA_FREELANCER]` atau `[TANGGAL_MULAI]`.
   - Jika pengguna meminta file tersimpan, simpan sebagai `proposal-<slug-klien>.md` di workspace.
   - Jika pengguna meminta versi siap cetak/PDF atau HTML yang rapi, jalankan [render_proposal_html.py](./scripts/render_proposal_html.py):
     `python3 ./scripts/render_proposal_html.py proposal-<slug-klien>.md -o proposal-<slug-klien>.html`
