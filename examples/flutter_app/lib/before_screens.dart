// taste-lint: ignore-file — the Before screens are deliberately
// generic AI output: hard-coded colors, gradients, rainbow avatars.
// They exist as the audit's "before" evidence, not as a style guide.
import 'package:flutter/material.dart';

class KasirBeforeScreen extends StatelessWidget {
  const KasirBeforeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    const items = [
      ('Nasi Ayam Geprek', '+Rp15.000'),
      ('Es Teh Manis', '+Rp5.000'),
      ('Indomie Goreng', '+Rp12.000'),
      ('Kopi Susu', '+Rp10.000'),
      ('Ayam Geprek Paket', '+Rp18.000'),
    ];
    return Scaffold(
      appBar: AppBar(
        backgroundColor: Colors.deepPurple,
        foregroundColor: Colors.white,
        title: const Text('WarungKu POS!!!'),
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Container(
            decoration: BoxDecoration(
              gradient:
                  const LinearGradient(colors: [Colors.purple, Colors.blue]),
              borderRadius: BorderRadius.circular(25),
              boxShadow: const [
                BoxShadow(blurRadius: 20, color: Colors.black26)
              ],
            ),
            padding: const EdgeInsets.all(13),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Total Penjualan Hari Ini!!!',
                    style: TextStyle(fontSize: 17, color: Colors.white)),
                const Text('Rp 1.250.000',
                    style: TextStyle(
                        fontSize: 28,
                        fontWeight: FontWeight.bold,
                        color: Colors.yellow)),
                Row(
                  children: [
                    ElevatedButton(
                        onPressed: () {}, child: const Text('Tambah')),
                    const SizedBox(width: 8),
                    ElevatedButton(
                        onPressed: () {}, child: const Text('Laporan')),
                    const SizedBox(width: 8),
                    ElevatedButton(onPressed: () {}, child: const Text('Stok')),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          const Text('Transaksi Terakhir',
              style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
          for (var i = 0; i < items.length; i++)
            Container(
              margin: const EdgeInsets.symmetric(vertical: 5),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(18),
                boxShadow: const [BoxShadow(blurRadius: 8, color: Colors.grey)],
              ),
              child: ListTile(
                leading:
                    CircleAvatar(backgroundColor: Colors.primaries[i * 3 % 18]),
                title: Text(items[i].$1, style: const TextStyle(fontSize: 14)),
                subtitle: const Text('Hari ini, 09.12',
                    style: TextStyle(fontSize: 11, color: Colors.grey)),
                trailing: Text(items[i].$2,
                    style: const TextStyle(color: Colors.red, fontSize: 14)),
              ),
            ),
        ],
      ),
      bottomNavigationBar: BottomNavigationBar(
        elevation: 0,
        currentIndex: 0,
        type: BottomNavigationBarType.fixed,
        selectedItemColor: Colors.deepPurple,
        items: const [
          BottomNavigationBarItem(
              icon: Icon(Icons.circle, size: 10), label: 'Beranda'),
          BottomNavigationBarItem(
              icon: Icon(Icons.circle, size: 10), label: 'Transaksi'),
          BottomNavigationBarItem(
              icon: Icon(Icons.circle, size: 10), label: 'Stok'),
          BottomNavigationBarItem(
              icon: Icon(Icons.circle, size: 10), label: 'Laporan'),
        ],
      ),
    );
  }
}

class FinanceBeforeScreen extends StatelessWidget {
  const FinanceBeforeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    const items = [
      ('Makan siang warteg', '16 Des 2026', '-Rp18.000'),
      ('Bensin motor', '16 Des 2026', '-Rp30.000'),
      ('Fotokopi modul', '15 Des 2026', '-Rp12.500'),
      ('Kopi susu', '15 Des 2026', '-Rp15.000'),
      ('Pulsa / kuota', '14 Des 2026', '-Rp25.000'),
      ('Print tugas', '14 Des 2026', '-Rp8.000'),
      ('Gorengan', '13 Des 2026', '-Rp5.000'),
    ];
    return Scaffold(
      appBar: AppBar(
        backgroundColor: Colors.blue,
        foregroundColor: Colors.white,
        title: const Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Keuangan Saya', style: TextStyle(fontSize: 18)),
            Text('Saldo: Rp 842.500', style: TextStyle(fontSize: 12)),
          ],
        ),
      ),
      body: ListView(
        padding: const EdgeInsets.symmetric(vertical: 8),
        children: [
          for (var i = 0; i < items.length; i++)
            Container(
              margin: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(18),
                boxShadow: const [BoxShadow(blurRadius: 8, color: Colors.grey)],
              ),
              child: ListTile(
                leading:
                    CircleAvatar(backgroundColor: Colors.primaries[i * 3 % 18]),
                title: Text(items[i].$1, style: const TextStyle(fontSize: 14)),
                subtitle: Text(items[i].$2,
                    style: const TextStyle(fontSize: 11, color: Colors.grey)),
                trailing: Text(items[i].$3,
                    style: const TextStyle(color: Colors.red, fontSize: 14)),
              ),
            ),
        ],
      ),
      bottomNavigationBar: BottomNavigationBar(
        elevation: 0,
        currentIndex: 1,
        type: BottomNavigationBarType.fixed,
        selectedItemColor: Colors.blue,
        items: const [
          BottomNavigationBarItem(icon: Icon(Icons.home), label: 'Home'),
          BottomNavigationBarItem(icon: Icon(Icons.list), label: 'Transaksi'),
          BottomNavigationBarItem(
              icon: Icon(Icons.bar_chart), label: 'Statistik'),
          BottomNavigationBarItem(icon: Icon(Icons.person), label: 'Profil'),
        ],
      ),
    );
  }
}

class LaundryBeforeScreen extends StatelessWidget {
  const LaundryBeforeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const SizedBox(height: 24),
              const Text(
                'Status Pesanan',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 20),
              const Center(
                child: Chip(
                  label: Text('SEDANG DIPROSES',
                      style: TextStyle(color: Colors.white, fontSize: 12)),
                  backgroundColor: Colors.orange,
                ),
              ),
              const SizedBox(height: 15),
              const LinearProgressIndicator(
                  value: 0.6, color: Colors.deepPurple),
              const SizedBox(height: 15),
              const Text('Estimasi selesai: Besok, 16.00',
                  textAlign: TextAlign.center, style: TextStyle(fontSize: 13)),
              const Spacer(),
              ElevatedButton(
                onPressed: () {},
                style: ElevatedButton.styleFrom(
                  backgroundColor: Colors.deepPurple,
                  foregroundColor: Colors.white,
                  minimumSize: const Size(0, 52),
                ),
                child: const Text('Hubungi Admin'),
              ),
              TextButton(
                onPressed: () {},
                child: const Text('Batalkan Pesanan'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
