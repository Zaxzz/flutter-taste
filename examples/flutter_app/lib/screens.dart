import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import 'theme/app_theme.dart';

final _rupiah = NumberFormat.decimalPattern('id_ID');

String rp(int amount) => 'Rp${_rupiah.format(amount)}';

class Tx {
  const Tx(this.name, this.meta, this.amount, this.icon);
  final String name;
  final String meta;
  final int amount;
  final IconData icon;
}

class EmptyState extends StatelessWidget {
  const EmptyState({
    super.key,
    required this.icon,
    required this.message,
    required this.actionLabel,
    required this.onAction,
  });

  final IconData icon;
  final String message;
  final String actionLabel;
  final VoidCallback onAction;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(AppTokens.spaceLg),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, size: 40, color: scheme.onSurfaceVariant),
            const SizedBox(height: AppTokens.spaceMd),
            Text(message, textAlign: TextAlign.center),
            const SizedBox(height: AppTokens.spaceMd),
            FilledButton(onPressed: onAction, child: Text(actionLabel)),
          ],
        ),
      ),
    );
  }
}

class OrderStepper extends StatelessWidget {
  const OrderStepper({
    super.key,
    required this.steps,
    required this.current,
    required this.meta,
    required this.icons,
  })  : assert(steps.length == meta.length),
        assert(steps.length == icons.length),
        assert(current >= 0 && current < steps.length);

  final List<String> steps;
  final int current;
  final List<String> meta;
  final List<IconData> icons;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Column(
      children: [
        for (var i = 0; i < steps.length; i++)
          Semantics(
            // Status is never color alone: screen readers get the
            // step state in words.
            label: '${steps[i]}, ${meta[i]}'
                '${i == current ? ', langkah saat ini' : ''}',
            child: ExcludeSemantics(
              child: IntrinsicHeight(
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Column(
                      children: [
                        Container(
                          width: 36,
                          height: 36,
                          decoration: BoxDecoration(
                            shape: BoxShape.circle,
                            color: i < current
                                ? scheme.primary
                                : i == current
                                    ? scheme.primaryContainer
                                    : scheme.surfaceContainerHighest,
                            border: Border.all(
                              color: i == current
                                  ? scheme.primary
                                  : scheme.outlineVariant,
                              width: i == current ? 2 : 1,
                            ),
                          ),
                          child: Icon(
                            icons[i],
                            size: 20,
                            color: i < current
                                ? scheme.onPrimary
                                : i == current
                                    ? scheme.primary
                                    : scheme.onSurfaceVariant,
                          ),
                        ),
                        if (i < steps.length - 1)
                          Expanded(
                            child: Container(
                              width: 2,
                              color: i < current
                                  ? scheme.primary
                                  : scheme.outlineVariant,
                            ),
                          ),
                      ],
                    ),
                    const SizedBox(width: AppTokens.spaceSmd),
                    Expanded(
                      child: Padding(
                        padding:
                            const EdgeInsets.only(bottom: AppTokens.spaceMd),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              steps[i],
                              style: Theme.of(context)
                                  .textTheme
                                  .titleMedium
                                  ?.copyWith(
                                    color: i > current
                                        ? scheme.onSurfaceVariant
                                        : scheme.onSurface,
                                  ),
                            ),
                            Text(
                              meta[i],
                              style: Theme.of(context)
                                  .textTheme
                                  .bodyMedium
                                  ?.copyWith(
                                    color: i == current
                                        ? scheme.primary
                                        : scheme.onSurfaceVariant,
                                  ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
      ],
    );
  }
}

Widget _eyebrow(BuildContext context, String text) => Text(
      text,
      style: Theme.of(context).textTheme.labelLarge?.copyWith(
            color: Theme.of(context).colorScheme.onSurfaceVariant,
            letterSpacing: AppTokens.letterSpacingEyebrow,
          ),
    );

Widget _txRow(BuildContext context, Tx tx, {bool income = false}) {
  final scheme = Theme.of(context).colorScheme;
  return ListTile(
    contentPadding: EdgeInsets.zero,
    minTileHeight: 52,
    leading: Container(
      width: 40,
      height: 40,
      decoration: BoxDecoration(
        color: scheme.primaryContainer,
        borderRadius: BorderRadius.circular(AppTokens.radiusSm),
      ),
      child: Icon(tx.icon, size: 20, color: scheme.onPrimaryContainer),
    ),
    title: Text(tx.name, maxLines: 1, overflow: TextOverflow.ellipsis),
    subtitle: Text(
      tx.meta,
      style: TextStyle(color: scheme.onSurfaceVariant),
    ),
    trailing: Text(
      '${income ? '+' : tx.amount < 0 ? '−' : ''}${rp(tx.amount.abs())}',
      style: Theme.of(context).textTheme.titleMedium?.copyWith(
        color: income ? scheme.primary : scheme.onSurface,
        fontFeatures: const [FontFeature.tabularFigures()],
      ),
    ),
  );
}

Widget _sectionHeader(BuildContext context, String title) => Row(
      children: [
        Expanded(
          child: Text(title, style: Theme.of(context).textTheme.titleMedium),
        ),
        TextButton(onPressed: () {}, child: const Text('Lihat semua')),
      ],
    );

// ---------------------------------------------------------------- Kasir

class KasirAfterScreen extends StatelessWidget {
  const KasirAfterScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    const txs = [
      Tx('Nasi ayam geprek', '09.12 · QRIS', 15000, Icons.restaurant_outlined),
      Tx('Es teh manis ×2', '09.05 · Tunai', 10000, Icons.local_drink_outlined),
      Tx('Indomie goreng telur', '08.47 · Tunai', 12000,
          Icons.ramen_dining_outlined),
      Tx('Kopi susu', '08.31 · QRIS', 10000, Icons.coffee_outlined),
      Tx('Paket ayam geprek + es teh', '08.15 · QRIS', 18000,
          Icons.restaurant_outlined),
    ];
    return Scaffold(
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.fromLTRB(
            AppTokens.spaceMd,
            AppTokens.spaceMd,
            AppTokens.spaceMd,
            AppTokens.spaceLg,
          ),
          children: [
            _eyebrow(context, 'SELASA, 16 DESEMBER'),
            Row(
              children: [
                Expanded(
                  child: Text('WarungKu',
                      style: Theme.of(context).textTheme.headlineLarge),
                ),
                IconButton.outlined(
                  onPressed: () {},
                  icon: const Icon(Icons.search),
                  tooltip: 'Cari transaksi',
                ),
              ],
            ),
            const SizedBox(height: AppTokens.spaceMd),
            _eyebrow(context, 'PENJUALAN HARI INI'),
            const SizedBox(height: AppTokens.spaceXs),
            Text(
              rp(1250000),
              style: Theme.of(context).textTheme.displaySmall?.copyWith(
                fontFeatures: const [FontFeature.tabularFigures()],
              ),
            ),
            const SizedBox(height: AppTokens.spaceSm),
            Wrap(
              spacing: AppTokens.spaceSm,
              runSpacing: AppTokens.spaceSm,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: AppTokens.spaceSm,
                    vertical: AppTokens.spaceXs,
                  ),
                  decoration: BoxDecoration(
                    color: scheme.primaryContainer,
                    borderRadius: BorderRadius.circular(AppTokens.radiusFull),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(Icons.trending_up, size: 20, color: scheme.primary),
                      const SizedBox(width: AppTokens.spaceXs),
                      Text('12% dari kemarin',
                          style: TextStyle(color: scheme.onPrimaryContainer)),
                    ],
                  ),
                ),
                Text('84 transaksi',
                    style: TextStyle(color: scheme.onSurfaceVariant)),
              ],
            ),
            const SizedBox(height: AppTokens.spaceMd),
            FilledButton.icon(
              onPressed: () {},
              icon: const Icon(Icons.add),
              label: const Text('Transaksi baru'),
            ),
            const SizedBox(height: AppTokens.spaceMd),
            _sectionHeader(context, 'Transaksi terakhir'),
            for (var i = 0; i < txs.length; i++) ...[
              _txRow(context, txs[i]),
              if (i < txs.length - 1)
                Divider(
                    height: 1,
                    indent: AppTokens.spaceXl + AppTokens.spaceSm + AppTokens.spaceMd,
                    color: scheme.outlineVariant),
            ],
            const SizedBox(height: AppTokens.spaceMd),
            Container(
              padding: const EdgeInsets.all(AppTokens.spaceMd),
              decoration: BoxDecoration(
                color: scheme.surface,
                border: Border.all(color: scheme.outlineVariant),
                borderRadius: BorderRadius.circular(AppTokens.radiusLg),
              ),
              child: Row(
                children: [
                  Expanded(child: _summary(context, 'TUNAI', 862500)),
                  Container(width: 1, height: 40, color: scheme.outlineVariant),
                  const SizedBox(width: AppTokens.spaceMd),
                  Expanded(child: _summary(context, 'QRIS', 387500)),
                ],
              ),
            ),
          ],
        ),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: 0,
        destinations: const [
          NavigationDestination(
              icon: Icon(Icons.home_outlined), label: 'Beranda'),
          NavigationDestination(
              icon: Icon(Icons.receipt_long_outlined), label: 'Transaksi'),
          NavigationDestination(
              icon: Icon(Icons.inventory_2_outlined), label: 'Stok'),
          NavigationDestination(
              icon: Icon(Icons.bar_chart_outlined), label: 'Laporan'),
        ],
      ),
    );
  }

  Widget _summary(BuildContext context, String label, int amount) => Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _eyebrow(context, label),
          Text(
            rp(amount),
            style: Theme.of(context).textTheme.titleMedium?.copyWith(
              fontFeatures: const [FontFeature.tabularFigures()],
            ),
          ),
        ],
      );
}

// -------------------------------------------------------------- Finance

class FinanceAfterScreen extends StatelessWidget {
  const FinanceAfterScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    const today = [
      Tx('Makan siang warteg', 'Makanan', -18000, Icons.restaurant_outlined),
      Tx('Bensin motor', 'Transportasi', -30000,
          Icons.local_gas_station_outlined),
      Tx('Fotokopi modul', 'Kuliah', -12500, Icons.print_outlined),
    ];
    return Scaffold(
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.fromLTRB(
            AppTokens.spaceMd,
            AppTokens.spaceMd,
            AppTokens.spaceMd,
            AppTokens.spaceXxl * 2,
          ),
          children: [
            _eyebrow(context, 'DESEMBER 2026'),
            Row(
              children: [
                Expanded(
                  child: Text('Keuangan',
                      style: Theme.of(context).textTheme.headlineLarge),
                ),
                CircleAvatar(
                  backgroundColor: scheme.primaryContainer,
                  child: Text('G',
                      style: TextStyle(color: scheme.onPrimaryContainer)),
                ),
              ],
            ),
            const SizedBox(height: AppTokens.spaceLg),
            _eyebrow(context, 'SISA UANG SAKU'),
            const SizedBox(height: AppTokens.spaceXs),
            Text(
              rp(842500),
              style: Theme.of(context).textTheme.displaySmall?.copyWith(
                fontFeatures: const [FontFeature.tabularFigures()],
              ),
            ),
            const SizedBox(height: AppTokens.spaceSmd),
            const ClipRRect(
              borderRadius:
                  BorderRadius.all(Radius.circular(AppTokens.radiusFull)),
              child: LinearProgressIndicator(
                value: 657500 / 1500000,
                minHeight: 6,
                semanticsLabel: 'Anggaran terpakai 44 persen',
              ),
            ),
            const SizedBox(height: AppTokens.spaceSm),
            Row(
              children: [
                Expanded(
                  child: Text('Terpakai ${rp(657500)}',
                      style: TextStyle(color: scheme.onSurfaceVariant)),
                ),
                const SizedBox(width: AppTokens.spaceSm),
                Expanded(
                  child: Text('dari ${rp(1500000)}',
                      textAlign: TextAlign.end,
                      style: TextStyle(color: scheme.onSurfaceVariant)),
                ),
              ],
            ),
            const SizedBox(height: AppTokens.spaceMd),
            Container(
              padding: const EdgeInsets.all(AppTokens.spaceMd),
              decoration: BoxDecoration(
                color: scheme.primaryContainer,
                borderRadius: BorderRadius.circular(AppTokens.radiusLg),
              ),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Icon(Icons.trending_up, size: 20, color: scheme.primary),
                  const SizedBox(width: AppTokens.spaceSmd),
                  Expanded(
                    child: Text(
                      'Rata-rata ${rp(41000)}/hari. Aman sampai akhir '
                      'bulan dengan pola ini.',
                      style: TextStyle(color: scheme.onPrimaryContainer),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: AppTokens.spaceLg),
            _sectionHeader(context, 'Transaksi'),
            _eyebrow(context, 'HARI INI'),
            for (var i = 0; i < today.length; i++) ...[
              _txRow(context, today[i]),
              if (i < today.length - 1)
                Divider(
                    height: 1,
                    indent: AppTokens.spaceXl + AppTokens.spaceSm + AppTokens.spaceMd,
                    color: scheme.outlineVariant),
            ],
            const SizedBox(height: AppTokens.spaceSm),
            _eyebrow(context, 'KEMARIN'),
            _txRow(
              context,
              const Tx(
                  'Kiriman orang tua', 'Pemasukan', 1500000, Icons.south_west),
              income: true,
            ),
          ],
        ),
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () {},
        icon: const Icon(Icons.add),
        label: const Text('Catat'),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: 1,
        destinations: const [
          NavigationDestination(
              icon: Icon(Icons.home_outlined), label: 'Beranda'),
          NavigationDestination(
              icon: Icon(Icons.receipt_long_outlined), label: 'Transaksi'),
          NavigationDestination(
              icon: Icon(Icons.pie_chart_outline), label: 'Anggaran'),
          NavigationDestination(
              icon: Icon(Icons.person_outline), label: 'Profil'),
        ],
      ),
    );
  }
}

// -------------------------------------------------------------- Laundry

class LaundryAfterScreen extends StatelessWidget {
  const LaundryAfterScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Scaffold(
      appBar: AppBar(
        leading: IconButton(
          onPressed: () {},
          icon: const Icon(Icons.arrow_back),
          tooltip: 'Kembali',
        ),
        title: const Text('Detail pesanan'),
        centerTitle: false,
        actions: [
          IconButton(
            onPressed: () {},
            icon: const Icon(Icons.more_vert),
            tooltip: 'Lainnya',
          ),
        ],
      ),
      body: SafeArea(
        child: Column(
          children: [
            Expanded(
              child: ListView(
                padding: const EdgeInsets.all(AppTokens.spaceMd),
                children: [
                  _eyebrow(context, 'LAUNDRY CAREKICKS'),
                  const SizedBox(height: AppTokens.spaceXs),
                  Text('Pesanan #A-128',
                      style: Theme.of(context).textTheme.headlineMedium),
                  Text(
                    'Diterima 08.12 · estimasi selesai besok, 16.00',
                    style: TextStyle(color: scheme.onSurfaceVariant),
                  ),
                  const SizedBox(height: AppTokens.spaceLg),
                  OrderStepper(
                    steps: ['Diterima', 'Dicuci', 'Disetrika', 'Siap diambil'],
                    current: 1,
                    meta: [
                      'Hari ini, 08.12',
                      'Sedang berjalan · mulai 09.05',
                      'Berikutnya',
                      'Estimasi besok, 16.00',
                    ],
                    icons: [
                      Icons.check,
                      Icons.local_laundry_service_outlined,
                      Icons.iron_outlined,
                      Icons.shopping_bag_outlined,
                    ],
                  ),
                  Divider(color: scheme.outlineVariant),
                  _detail(context, 'Paket', 'Cuci + setrika'),
                  _detail(context, 'Berat', '3 kg'),
                  _detail(context, 'Pembayaran', 'Lunas · QRIS'),
                  _detail(context, 'Total', rp(21000), strong: true),
                  const SizedBox(height: AppTokens.spaceMd),
                  Container(
                    padding: const EdgeInsets.all(AppTokens.spaceMd),
                    decoration: BoxDecoration(
                      color: scheme.primaryContainer,
                      borderRadius: BorderRadius.circular(AppTokens.radiusLg),
                    ),
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Icon(Icons.chat_bubble_outline,
                            size: 20, color: scheme.primary),
                        const SizedBox(width: AppTokens.spaceSmd),
                        Expanded(
                          child: Text(
                            'Kami kabari lewat WhatsApp saat siap diambil.',
                            style: TextStyle(color: scheme.onPrimaryContainer),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(
                AppTokens.spaceMd,
                AppTokens.spaceSm,
                AppTokens.spaceMd,
                AppTokens.spaceMd,
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  FilledButton.icon(
                    onPressed: () {},
                    icon: const Icon(Icons.chat_bubble_outline),
                    label: const Text('Chat admin'),
                  ),
                  const SizedBox(height: AppTokens.spaceSm),
                  OutlinedButton(
                    onPressed: () => confirmCancel(context),
                    style: OutlinedButton.styleFrom(
                      foregroundColor: scheme.error,
                      side: BorderSide(color: scheme.outlineVariant),
                    ),
                    child: const Text('Batalkan pesanan'),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _detail(BuildContext context, String label, String value,
      {bool strong = false}) {
    final scheme = Theme.of(context).colorScheme;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: AppTokens.spaceSm),
      child: Row(
        children: [
          Expanded(
            child:
                Text(label, style: TextStyle(color: scheme.onSurfaceVariant)),
          ),
          Text(
            value,
            style: strong
                ? Theme.of(context).textTheme.titleMedium?.copyWith(
                    fontFeatures: const [FontFeature.tabularFigures()],
                  )
                : null,
          ),
        ],
      ),
    );
  }
}

Future<void> confirmCancel(BuildContext context) => showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Batalkan pesanan?'),
        content: const Text(
            'Pesanan #A-128 yang sedang dicuci tidak bisa dibatalkan '
            'tanpa menghubungi admin.'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Kembali'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context),
            style: TextButton.styleFrom(
              foregroundColor: Theme.of(context).colorScheme.error,
            ),
            child: const Text('Ya, batalkan'),
          ),
        ],
      ),
    );
