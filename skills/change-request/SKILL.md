---
name: change-request
description: >-
  Use this skill when a client requests extra features, revisions, or deliverables
  outside the original proposal scope and the user needs a formal Change Request
  addendum with updated cost and timeline impact.
---

# Change Request

Skill ini melindungi freelancer dari *scope creep* di tengah proyek dengan membuat dokumen adendum singkat yang jelas, sopan, dan mengikat.

## Langkah Kerja

1. **Bandingkan dengan Scope Awal**
   - Rangkum apa yang disepakati di proposal awal dan jelaskan mengapa permintaan baru berada di luar *scope* tersebut.

2. **Hitung Dampak Biaya & Jadwal**
   - Gunakan `estimate-pricing` (`calc_estimate.py`) bila diperlukan untuk menghitung tambahan jam kerja & buffer.
   - Tentukan dampak terhadap *deadline* utama (apakah bergeser atau dikerjakan setelah *launch* sebagai Fase 2).

3. **Susun Dokumen Change Request**
   - Gunakan template [change-request-template.md](./resources/change-request-template.md).
   - Sertakan opsi keputusan yang tegas: **Setujui & Jadwalkan**, **Tunda ke Fase 2**, atau **Batalkan Permintaan**.
   - Jika diminta versi HTML siap cetak, gunakan skrip `render_proposal_html.py` dari skill `generate-proposal`.
