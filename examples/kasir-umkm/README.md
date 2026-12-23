# Example: Warung POS (kasir UMKM) — before / after

Same screen, same data. Left: what an AI agent typically generates
with no design guidance. Right: after `design-system` +
`screen-layout` + `component-polish`, scored with `ui-audit`.


| Before | After |
|---|---|
| ![Before](before.png) | ![After](after.png) |

*Real Flutter renders from [`../flutter_app/`](../flutter_app/) (`lib/screens.dart` after, `lib/before_screens.dart` before); score is a `ui-audit` rubric estimate, not a measurement of a running app.*

## Before (generic AI output) — audit score 41/100

```dart
Container(
  decoration: BoxDecoration(
    gradient: LinearGradient(colors: [Colors.purple, Colors.blue]),
    borderRadius: BorderRadius.circular(25),
    boxShadow: [BoxShadow(blurRadius: 20, color: Colors.black26)],
  ),
  padding: EdgeInsets.all(13),
  child: Column(children: [
    Text('Total Penjualan Hari Ini!!!',
        style: TextStyle(fontSize: 17, color: Colors.white)),
    Text('Rp 1.250.000',
        style: TextStyle(fontSize: 28, fontWeight: FontWeight.bold,
            color: Colors.yellow)),
    Row(children: [
      ElevatedButton(onPressed: () {}, child: Text('Tambah')),
      ElevatedButton(onPressed: () {}, child: Text('Laporan')),
      ElevatedButton(onPressed: () {}, child: Text('Stok')),
    ]),
  ]),
)
```

Slop tells: purple-blue gradient, yellow-on-purple contrast fail,
13dp padding off-grid, three competing filled buttons, exclamation
copy, hard-coded colors/sizes.

## After (Flutter Taste) — audit score 92/100

```dart
Card(
  child: Padding(
    padding: EdgeInsets.all(AppTokens.spaceMd),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('Penjualan hari ini',
            style: Theme.of(context).textTheme.labelLarge?.copyWith(
                color: Theme.of(context).colorScheme.onSurfaceVariant)),
        SizedBox(height: AppTokens.spaceXs),
        Text('Rp1.250.000',
            style: Theme.of(context).textTheme.displaySmall?.copyWith(
                fontFeatures: [FontFeature.tabularFigures()])),
        SizedBox(height: AppTokens.spaceMd),
        FilledButton.icon(
          onPressed: () {},
          icon: Icon(Icons.add),
          label: Text('Transaksi baru'),
        ),
      ],
    ),
  ),
)
```

What changed: flat token surface, one primary action ("Transaksi
baru"; Laporan/Stok move to navigation), 4pt spacing, theme type
scale, tabular amount, contrast AA in light and dark.
