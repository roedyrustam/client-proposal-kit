---
name: estimate-pricing
description: >-
  Use this skill when the user wants to calculate a freelance project budget,
  RAB, hourly or fixed-fee estimate, risk buffer, rush fee, or 3-tier pricing
  options (Starter / Pro / Premium) for a client proposal.
---

# Estimate Pricing

Skill ini membantu freelancer menghitung harga proyek yang masuk akal, menguntungkan, dan tahan terhadap risiko *scope creep*.

## Langkah Kerja

1. **Kumpulkan Parameter Utama**
   - Daftar tugas/deliverables dan perkiraan jam kerja masing-masing.
   - Tarif per jam (*hourly rate*) atau harga dasar freelancer.
   - Faktor risiko:
     - **Rendah (10%)**: brief sangat jelas, klien lama, ruang lingkup familiar.
     - **Sedang (20%)**: default untuk klien baru atau brief masih berkembang.
     - **Tinggi (30%)**: integrasi kompleks, banyak stakeholder, atau brief belum matang.
   - *Rush fee* (opsional, biasanya **20–35%**) jika deadline sangat mendesak.
   - Pajak (opsional, misalnya PPN 11% atau penyesuaian pajak potong).

2. **Jalankan Skrip Kalkulator**
   Gunakan skrip [calc_estimate.py](./scripts/calc_estimate.py) agar semua perhitungan dan skema termin akurat:

   ```bash
   python3 ./scripts/calc_estimate.py \
     --rate 150000 \
     --item "Riset & Wireframe:8" \
     --item "Desain UI 5 Halaman:20" \
     --item "Implementasi & QA:24" \
     --buffer 20 \
     --rush 0 \
     --discount 0 \
     --tax 0 \
     --split 50,50 \
     --round-to 50000 \
     --tiers
   ```

   *(Gunakan path lengkap skrip saat menjalankan dari workspace lain.)*

3. **Sajikan Opsi Paket (Disarankan)**
   Jika cocok dengan konteks klien, tampilkan **3 opsi paket** agar klien memilih *bagaimana* bekerja sama dengan Anda, bukan sekadar *ya atau tidak*:
   - **Starter / Essential**: versi paling ramping yang menyelesaikan masalah inti.
   - **Recommended / Pro**: solusi lengkap sesuai kebutuhan utama (tandai sebagai rekomendasi).
   - **Premium / Growth**: solusi lengkap ditambah optimasi, aset tambahan, atau dukungan pasca-launch.

4. **Catatan Transparansi**
   - Pisahkan biaya jasa freelancer dari biaya pihak ketiga (domain, hosting, iklan, lisensi).
   - Tunjukkan total jam kerja internal hanya jika pengguna memintanya; pada proposal klien akhir, biasanya lebih baik menampilkan **harga berbasis nilai/paket** dibanding membuka tarif per jam mentah.
