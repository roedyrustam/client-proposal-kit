---
name: retainer-proposal
description: >-
  Use this skill when a freelancer or small studio needs to propose a monthly
  retainer / maintenance agreement with fixed monthly hours, response SLA,
  rollover policy, minimum commitment, and renewal terms.
---

# Retainer Proposal (Maintenance Bulanan)

Skill ini mengubah proyek sekali jalan yang selesai menjadi pendapatan berulang (*recurring revenue*) melalui kontrak *maintenance* / dukungan bulanan yang jelas batasannya.

## Langkah Kerja

1. **Tentukan Ruang Lingkup & Kuota**
   - Tetapkan jumlah jam kerja per bulan (mis. 5 jam, 10 jam, atau 20 jam).
   - Pisahkan layanan yang termasuk (update konten, perbaikan bug, monitoring, optimasi minor) dari layanan di luar paket (fitur besar baru, desain ulang penuh).

2. **Kunci SLA & Aturan Rollover**
   - Tentukan waktu respons (*response time*, mis. maks. 1 hari kerja pada jam operasional).
   - Nyatakan tegas apakah sisa jam hangus tiap akhir bulan (disarankan) atau boleh *rollover* terbatas (mis. maks. 20% untuk 1 bulan berikutnya).

3. **Susun Dokumen**
   - Gunakan kerangka [retainer-template.md](./resources/retainer-template.md).
   - Untuk ekspor HTML/PDF siap kirim:
     `python3 ../generate-proposal/scripts/render_proposal_html.py retainer-<slug-klien>.md -o retainer-<slug-klien>.html --subtitle "Proposal Retainer Bulanan" --pdf`
